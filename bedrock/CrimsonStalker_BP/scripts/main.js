// scripts_src/main.js
// Entry point for Hollow Stalker Bedrock Edition (@minecraft/server 1.15.0)
import { system, world } from "@minecraft/server";
import { removeAudio, resetAudio, startBookSound, tickAudio, tickAudioFast } from "./audio.js";
import { handleScriptEvent } from "./commands.js";
import { clearAllLeftoverStalkers, pauseForStrangeEvent, tickDirector } from "./director.js";
import { isBookEventDone, isHouseSpawned, markBookEventDone, startHouseBuildNear, tickHouseBuilder } from "./house.js";
import { clearAllHiding, removeBedHide, tickBedHide, tryToggleBedHide } from "./bedhide.js";
import { cancelKillForPlayer, clearAllCameras, clearCameraSafe, clearScreamerOverlay, tickKills } from "./kills.js";
import { getStalkerInfo, tickAllStalkers } from "./stalker.js";
import { runCmd, spawnParticleSafe, vecDist } from "./util.js";
import { getHouseOrigin } from "./house.js";

const activeHands = new Map();

function applyHorrorFog(player) {
  runCmd(player, "fog @s remove hs_fog");
  runCmd(player, "fog @s push hollowstalker:horror_fog hs_fog");
}

function spawnChestHand(dim, chestPos, player) {
  try {
    const loc = { x: Math.floor(chestPos.x) + 0.5, y: Math.floor(chestPos.y) + 0.6, z: Math.floor(chestPos.z) + 0.5 };
    const ent = dim.spawnEntity("hollowstalker:chest_hand", loc);
    if (player && player.isValid()) {
      try { ent.teleport(loc, { facingLocation: player.location, checkForBlocks: false }); } catch {}
    }
    spawnParticleSafe(dim, "minecraft:campfire_smoke_particle", { x: loc.x, y: loc.y + 0.6, z: loc.z });
    activeHands.set(ent.id, { ent, ticks: 0 });
  } catch {
    // ignore
  }
}

function chestContainsBook(block) {
  try {
    const inv = block.getComponent("minecraft:inventory");
    const c = inv && inv.container;
    if (!c) return false;
    for (let i = 0; i < c.size; i++) {
      const item = c.getItem(i);
      if (item && item.typeId === "hollowstalker:iseeyou_book") return true;
    }
  } catch {
    // ignore
  }
  return false;
}

// Startup cleanup: clear leftover cameras & orphaned stalkers (script state resets on reload)
system.run(() => {
  clearAllCameras();
  clearAllHiding();
  clearAllLeftoverStalkers();
  for (const p of world.getAllPlayers()) {
    try {
      clearScreamerOverlay(p);
      applyHorrorFog(p);
      resetAudio(p);
    } catch {}
  }
});

world.afterEvents.playerSpawn.subscribe((ev) => {
  try {
    const p = ev.player;
    cancelKillForPlayer(p);
    removeBedHide(p.id);
    clearCameraSafe(p);
    clearScreamerOverlay(p);
    try { p.removeEffect("darkness"); } catch {}
    try { p.removeEffect("slowness"); } catch {}
    // Backup clears after respawn HUD finishes initializing on mobile clients!
    system.runTimeout(() => { try { if (p.isValid()) clearScreamerOverlay(p); } catch {} }, 6);
    system.runTimeout(() => { try { if (p.isValid()) clearScreamerOverlay(p); } catch {} }, 22);
    applyHorrorFog(p);
    resetAudio(p);
    if (ev.initialSpawn) {
      clearAllLeftoverStalkers();
      if (!isHouseSpawned() && p.dimension.id === "minecraft:overworld") {
        startHouseBuildNear(p.dimension, p.location, false);
      }
    }
  } catch {
    // ignore
  }
});

world.afterEvents.playerLeave.subscribe((ev) => {
  try {
    removeAudio(ev.playerId);
    removeBedHide(ev.playerId);
  } catch {}
});

// Reading the cursed red "I SEE YOU" book:
// - STRICTLY ONCE ONLY per world: title + Folder 12 sound + short pause!
// - Repeat clicks after activation do nothing (no repeat text, no repeat sound!)
world.afterEvents.itemUse.subscribe((ev) => {
  try {
    if (!ev.itemStack || ev.itemStack.typeId !== "hollowstalker:iseeyou_book") return;
    if (isBookEventDone()) return;
    markBookEventDone();
    const p = ev.source;
    const titleTicks = 51;
    try {
      p.onScreenDisplay.setTitle("§4§lI SEE YOU", {
        fadeInDuration: 2,
        stayDuration: 42,
        fadeOutDuration: 7,
      });
    } catch {}
    pauseForStrangeEvent(p.id, 14);
    try {
      for (const s of p.dimension.getEntities({ type: "hollowstalker:hollow_stalker" })) {
        if (vecDist(s.location, p.location) <= 85) {
          try { s.remove(); } catch {}
        }
      }
    } catch {}
    startBookSound(p, titleTicks);
  } catch {
    // ignore
  }
});

// Bed hiding (sneak + tap/click ANY bed!) AND chest-hand trap (skips chest containing "I SEE YOU" book!)
world.afterEvents.playerInteractWithBlock.subscribe((ev) => {
  try {
    const b = ev.block;
    if (!b) return;
    const p = ev.player;
    if (b.typeId === "minecraft:bed" || b.typeId.endsWith("_bed")) {
      if (p && p.isSneaking) {
        tryToggleBedHide(p, b, cachedStalkers);
      }
      return;
    }
    if (b.typeId !== "minecraft:chest") return;
    if (chestContainsBook(b)) return;
    const dim = b.dimension;

    // Don't double-spawn if a hand is already emerging nearby
    for (const h of activeHands.values()) {
      if (h.ent.isValid() && vecDist(h.ent.location, b.location) < 1.8) return;
    }

    const hp = getHouseOrigin();
    const nearHouse = hp ? vecDist(b.location, hp) < 26 : false;
    const chance = nearHouse ? 0.25 : 0.08;
    if (Math.random() < chance) {
      spawnChestHand(dim, b.location, p);
    }
  } catch {
    // ignore
  }
});

// ScriptEvent test commands
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  try {
    handleScriptEvent(ev, spawnChestHand);
  } catch {
    // ignore
  }
});

let cachedStalkers = [];

// 1-tick fast loop: house progressive build queue, stalker AI, kill camera/screamer, bed hiding, book audio cutoff, chest-hand cleanup
system.runInterval(() => {
  try { tickHouseBuilder(); } catch {}
  try { cachedStalkers = tickAllStalkers(); } catch {}
  try { tickKills(); } catch {}
  try { tickBedHide(); } catch {}
  try { tickAudioFast(); } catch {}
  try {
    for (const [id, h] of activeHands.entries()) {
      if (!h.ent.isValid()) {
        activeHands.delete(id);
        continue;
      }
      h.ticks++;
      if (h.ticks >= 36) {
        spawnParticleSafe(h.ent.dimension, "minecraft:campfire_smoke_particle", h.ent.location);
        try { h.ent.remove(); } catch {}
        activeHands.delete(id);
      }
    }
  } catch {}
}, 1);

// 20-tick (1s) director & mutually exclusive horror music controller
system.runInterval(() => {
  try { tickDirector(cachedStalkers); } catch {}
  try {
    for (const p of world.getAllPlayers()) {
      try {
        if (!p.isValid()) continue;
        tickAudio(p, cachedStalkers, getStalkerInfo);
      } catch {}
    }
  } catch {}
}, 20);
