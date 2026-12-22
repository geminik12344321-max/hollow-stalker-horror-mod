// scripts_src/commands.js
// Test & utility commands invoked via: /scriptevent hs:<cmd> <arg>
import { world } from "@minecraft/server";
import { createISeeYouBookStack, getHouseOrigin, startHouseBuildNear } from "./house.js";
import { startDecapitationKill, startScreamerKill } from "./kills.js";
import {
  STATE_BED_DOOR_WATCH,
  STATE_CHASING,
  STATE_CRAWLING,
  STATE_PEEK_LEFT,
  STATE_QUADRUPED_CHASE,
  STATE_STALKING,
  STATE_STARE_TRIGGER,
  STATE_TREE_PEEK_WAVE_RIGHT,
  STATE_WAVING_FAR,
} from "./stalker.js";
import {
  spawnStalkerAt,
  trySpawnBedDoorWatcher,
  trySpawnCornerPeek,
  trySpawnDistantWave,
  trySpawnStareTrigger,
  trySpawnTreeEncounter,
  trySpawnWindowWatcher,
} from "./director.js";

function findSourcePlayer(ev) {
  if (ev.sourceEntity && ev.sourceEntity.typeId === "minecraft:player") return ev.sourceEntity;
  const all = world.getAllPlayers();
  return all.length > 0 ? all[0] : undefined;
}

function frontPos(player, dist) {
  const v = player.getViewDirection();
  return {
    x: Math.floor(player.location.x + v.x * dist),
    y: Math.floor(player.location.y),
    z: Math.floor(player.location.z + v.z * dist),
  };
}

export function handleScriptEvent(ev, spawnChestHandFn) {
  const player = findSourcePlayer(ev);
  if (!player) return;
  const dim = player.dimension;
  const msg = (ev.message || "").trim().toLowerCase();

  switch (ev.id) {
    case "hs:spawn": {
      if (msg === "peek") {
        if (!trySpawnCornerPeek(dim, player)) spawnStalkerAt(dim, frontPos(player, 10), player, STATE_PEEK_LEFT);
        player.sendMessage("§4[Hollow Stalker] §7Spawned peeking monster.");
      } else if (msg === "wave") {
        if (!trySpawnDistantWave(dim, player)) spawnStalkerAt(dim, frontPos(player, 24), player, STATE_WAVING_FAR);
        player.sendMessage("§4[Hollow Stalker] §7Spawned waving monster.");
      } else if (msg === "chase") {
        spawnStalkerAt(dim, frontPos(player, 12), player, STATE_CHASING);
        player.sendMessage("§4[Hollow Stalker] §7Spawned chasing monster.");
      } else if (msg === "crawl") {
        spawnStalkerAt(dim, frontPos(player, 6), player, STATE_CRAWLING);
        player.sendMessage("§4[Hollow Stalker] §7Spawned crawling monster.");
      } else if (msg === "window") {
        trySpawnWindowWatcher(dim, player);
        player.sendMessage("§4[Hollow Stalker] §7Spawned window watcher.");
      } else if (msg === "beddoor") {
        if (!trySpawnBedDoorWatcher(dim, player)) spawnStalkerAt(dim, frontPos(player, 6), player, STATE_BED_DOOR_WATCH);
        player.sendMessage("§4[Hollow Stalker] §7Spawned bedroom-door opener.");
      } else if (msg === "stare") {
        if (!trySpawnStareTrigger(dim, player)) spawnStalkerAt(dim, frontPos(player, 12), player, STATE_STARE_TRIGGER);
        player.sendMessage("§4[Hollow Stalker] §7Spawned 5-second stare encounter.");
      } else if (msg === "quadruped") {
        spawnStalkerAt(dim, frontPos(player, 14), player, STATE_QUADRUPED_CHASE);
        player.sendMessage("§4[Hollow Stalker] §7Spawned feral quadruped runner.");
      } else if (msg === "tree") {
        if (!trySpawnTreeEncounter(dim, player)) spawnStalkerAt(dim, frontPos(player, 14), player, STATE_TREE_PEEK_WAVE_RIGHT);
        player.sendMessage("§4[Hollow Stalker] §7Spawned tree-peeking monster.");
      } else {
        spawnStalkerAt(dim, frontPos(player, 14), player, STATE_STALKING);
        player.sendMessage("§4[Hollow Stalker] §7Spawned stalking monster.");
      }
      break;
    }

    case "hs:house": {
      if (msg === "tp") {
        const hp = getHouseOrigin();
        if (hp) {
          try { player.teleport({ x: hp.x + 6.5, y: hp.y + 1, z: hp.z - 4.0 }); } catch {}
          player.sendMessage("§4[Hollow Stalker] §7Teleported to ruined bloody house.");
        } else {
          player.sendMessage("§4[Hollow Stalker] §7House not built yet.");
        }
      } else if (msg === "respawn") {
        const hp = startHouseBuildNear(dim, player.location, true);
        player.sendMessage(`§4[Hollow Stalker] §7Building ruined house at ${hp.x} ${hp.y} ${hp.z}`);
      } else {
        const hp = getHouseOrigin();
        if (hp) player.sendMessage(`§4[Hollow Stalker] §7Ruined house at: ${hp.x} ${hp.y} ${hp.z}`);
        else player.sendMessage("§4[Hollow Stalker] §7Ruined house is generating...");
      }
      break;
    }

    case "hs:screamer": {
      startScreamerKill(player, undefined, undefined);
      break;
    }

    case "hs:decapitate": {
      startDecapitationKill(player, undefined, undefined);
      break;
    }

    case "hs:book": {
      try {
        const inv = player.getComponent("minecraft:inventory");
        if (inv && inv.container) inv.container.addItem(createISeeYouBookStack());
        player.sendMessage("§4[Hollow Stalker] §7Given cursed 'I SEE YOU' book.");
      } catch {}
      break;
    }

    case "hs:chesthand": {
      spawnChestHandFn(dim, frontPos(player, 2), player);
      player.sendMessage("§4[Hollow Stalker] §7Spawned chest hand.");
      break;
    }
  }
}
