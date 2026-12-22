// scripts_src/bedhide.js
// Allows hiding inside/under ANY bed (day or night) by sneaking + tapping/clicking the bed.
// - If stalker did NOT see you enter (dist > 9.5 or line-of-sight blocked): he searches,
//   twitches near the bed, and silently vanishes without killing you!
// - If stalker SAW you hide right in front of him: he pulls you out and kills you!
import { EasingType, world } from "@minecraft/server";
import { faceYaw, gazeAt, isBedBlock, isKillablePlayer, safeBlock, vecDist } from "./util.js";

const hiddenPlayers = new Map();

export function isPlayerHidden(playerId) {
  return hiddenPlayers.has(playerId);
}

export function wasHideSpotted(playerId) {
  const st = hiddenPlayers.get(playerId);
  return st ? st.spotted : false;
}

export function exitBedHide(player, clearMsg = true) {
  if (!player) return;
  const st = hiddenPlayers.get(player.id);
  hiddenPlayers.delete(player.id);
  if (!st) return;
  try { player.camera.clear(); } catch {}
  try { player.removeEffect("invisibility"); } catch {}
  try { player.removeEffect("slowness"); } catch {}
  try { player.removeEffect("darkness"); } catch {}
  if (clearMsg) {
    try { player.onScreenDisplay.setActionBar(""); } catch {}
  }
}

export function removeBedHide(playerId) {
  hiddenPlayers.delete(playerId);
}

export function clearAllHiding() {
  try {
    for (const p of world.getAllPlayers()) {
      exitBedHide(p, false);
    }
  } catch {}
  hiddenPlayers.clear();
}

export function tryToggleBedHide(player, bedBlock, stalkerList) {
  if (!player || !bedBlock || !isBedBlock(bedBlock)) return false;
  if (hiddenPlayers.has(player.id)) {
    exitBedHide(player);
    return true;
  }
  if (!isKillablePlayer(player)) return false;

  const bl = bedBlock.location;
  const dim = bedBlock.dimension;

  // Did a nearby stalker directly witness the player diving into the bed?
  let spotted = false;
  for (const s of stalkerList || []) {
    try {
      if (!s.isValid() || s.dimension.id !== dim.id) continue;
      const d = vecDist(s.location, player.location);
      if (d <= 9.5) {
        const sHead = { x: s.location.x, y: s.location.y + 3.0, z: s.location.z };
        if (d <= 4.5 || gazeAt(player, sHead, 0.25)) {
          spotted = true;
          break;
        }
      }
    } catch {}
  }

  // Tuck camera low right beside/under the bed frame looking outward into the bedroom!
  const pLoc = player.location;
  const camYaw = faceYaw({ x: bl.x + 0.5, y: bl.y + 0.4, z: bl.z + 0.5 }, pLoc);
  const camLoc = {
    x: bl.x + 0.5,
    y: bl.y + 0.38,
    z: bl.z + 0.5,
  };

  try {
    player.addEffect("invisibility", 20000, { amplifier: 0, showParticles: false });
    player.addEffect("slowness", 20000, { amplifier: 255, showParticles: false });
    player.addEffect("darkness", 20000, { amplifier: 0, showParticles: false });
  } catch {}

  try {
    player.camera.setCamera("minecraft:free", {
      location: camLoc,
      rotation: { x: -4, y: camYaw },
      easeOptions: { easeTime: 0.2, easeType: EasingType.InOutSine },
    });
  } catch {}

  hiddenPlayers.set(player.id, {
    player,
    dimId: dim.id,
    bedPos: { x: Math.floor(bl.x), y: Math.floor(bl.y), z: Math.floor(bl.z) },
    camLoc,
    camYaw,
    ticks: 0,
    spotted,
  });

  try {
    player.onScreenDisplay.setActionBar(
      spotted
        ? "§4Он видел, как ты спрятался..."
        : "§8Ты спрятался в кровати. Прыгни или нажми на кровать, чтобы выйти."
    );
  } catch {}
  return true;
}

export function tickBedHide() {
  for (const [pid, st] of hiddenPlayers.entries()) {
    try {
      const p = st.player;
      if (!p || !p.isValid() || p.dimension.id !== st.dimId) {
        hiddenPlayers.delete(pid);
        continue;
      }
      st.ticks++;
      // Allow clean exit after initial 10 ticks by pressing Jump!
      if (st.ticks > 12 && p.isJumping) {
        exitBedHide(p);
        continue;
      }
      const b = safeBlock(p.dimension, st.bedPos);
      if (!b || !isBedBlock(b)) {
        exitBedHide(p);
        continue;
      }
      // Subtle slow peeking sway while hidden
      if (st.ticks % 4 === 0) {
        const swayYaw = st.camYaw + Math.sin(st.ticks * 0.05) * 14.0;
        try {
          p.camera.setCamera("minecraft:free", {
            location: st.camLoc,
            rotation: { x: -4, y: swayYaw },
            easeOptions: { easeTime: 0.22, easeType: EasingType.Linear },
          });
        } catch {}
      }
      if (st.ticks % 30 === 0) {
        try {
          p.onScreenDisplay.setActionBar(
            st.spotted
              ? "§4Он видел, как ты спрятался..."
              : "§8Ты спрятался в кровати. Прыгни или нажми на кровать, чтобы выйти."
          );
        } catch {}
      }
    } catch {
      hiddenPlayers.delete(pid);
    }
  }
}
