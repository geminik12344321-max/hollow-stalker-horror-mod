// scripts_src/kills.js
// 50/50 random lethal kills:
// - Screamer: fullscreen face UI via title trigger '§h§s§c§r' (no added animation sound) + kill at tick 12
// - Decapitation (48 ticks): free camera slash shock (ticks 0..7) -> severed head drops,
//   bounces, slides ~2.2 blocks & tumbles on floor for 2s (ticks 8..48) -> black fade -> kill.
// Always clears camera on kill, spawn, leave, error, and script startup!
import { EasingType, EntityDamageCause, world } from "@minecraft/server";
import { faceYaw, isKillablePlayer, playSoundSafe, runCmd, vecHorizDist, vecNorm } from "./util.js";

const activeKills = new Map();

export function clearCameraSafe(player) {
  try {
    player.camera.clear();
  } catch {
    // ignore
  }
}

// Forcefully clears cached #hud_title_text_string='§h§s§c§r' across mobile & Windows clients!
export function clearScreamerOverlay(player) {
  if (!player) return;
  try { runCmd(player, "title @s title §r"); } catch {}
  try { runCmd(player, "title @s clear"); } catch {}
  try { runCmd(player, "stopsound @s hollowstalker.screamer_jump"); } catch {}
  try {
    player.onScreenDisplay.setTitle(" ", {
      fadeInDuration: 0,
      stayDuration: 0,
      fadeOutDuration: 0,
    });
  } catch {}
}

export function clearAllCameras() {
  try {
    for (const p of world.getAllPlayers()) {
      clearCameraSafe(p);
      clearScreamerOverlay(p);
    }
  } catch {
    // ignore
  }
}

export function isPlayerBeingKilled(playerId) {
  return activeKills.has(playerId);
}

export function cancelKillForPlayer(player) {
  if (!player) return;
  activeKills.delete(player.id);
  clearCameraSafe(player);
  clearScreamerOverlay(player);
}

function executeLethalDamage(player, stalker) {
  try {
    if (stalker && stalker.isValid()) {
      player.applyDamage(1000, {
        cause: EntityDamageCause.entityAttack,
        damagingEntity: stalker,
      });
      return;
    }
  } catch {
    // fallback below
  }
  try {
    player.kill();
  } catch {
    try {
      player.applyDamage(1000, { cause: EntityDamageCause.void });
    } catch {
      // ignore
    }
  }
}

export function startScreamerKill(player, stalker, onComplete) {
  if (!isKillablePlayer(player) || activeKills.has(player.id)) return false;

  // 1) Fire fullscreen 2D screamer overlay + Folder 13 screamer sound (half-life-skrimer.mp3)!
  try {
    player.onScreenDisplay.setTitle("§h§s§c§r", {
      fadeInDuration: 0,
      stayDuration: 22,
      fadeOutDuration: 0,
    });
  } catch {
    // ignore
  }
  playSoundSafe(player, "hollowstalker.screamer_jump", { volume: 1.5, pitch: 1.0 });
  // 2) Guaranteed 3D in-your-face Screamer camera locking right onto monster's eyes & fanged jaw!
  let camLoc;
  let camYaw = 0;
  let camPitch = -4;
  try {
    const pLoc = player.getHeadLocation();
    if (stalker && stalker.isValid()) {
      const sl = stalker.location;
      const toP = vecNorm({ x: pLoc.x - sl.x, y: 0, z: pLoc.z - sl.z });
      const dir = Math.hypot(toP.x, toP.z) > 0.01 ? toP : { x: 0, z: 1 };
      const eyeY = sl.y + 4.95; // Exact eye level of the ~5.4m Crimson Stalker!
      camLoc = { x: sl.x + dir.x * 1.12, y: eyeY - 0.12, z: sl.z + dir.z * 1.12 };
      camYaw = faceYaw(camLoc, { x: sl.x, y: eyeY, z: sl.z });
      camPitch = -4;
      player.camera.setCamera("minecraft:free", {
        location: camLoc,
        rotation: { x: camPitch, y: camYaw },
        easeOptions: { easeTime: 0.05, easeType: EasingType.Linear },
      });
    }
    player.camera.fade({
      fadeColor: { red: 0.45, green: 0.0, blue: 0.0 },
      fadeTime: { fadeInTime: 0.04, holdTime: 0.08, fadeOutTime: 0.25 },
    });
  } catch {
    // ignore
  }

  try {
    player.addEffect("darkness", 45, { amplifier: 0, showParticles: false });
    player.addEffect("slowness", 28, { amplifier: 255, showParticles: false });
  } catch {
    // ignore
  }

  activeKills.set(player.id, {
    mode: "screamer",
    player,
    stalker,
    onComplete,
    ticks: 0,
    totalTicks: 22,
    camLoc,
    camYaw,
    camPitch,
  });
  return true;
}

export function startDecapitationKill(player, stalker, onComplete) {
  if (!isKillablePlayer(player) || activeKills.has(player.id)) return false;

  let eye;
  let stalkerLoc;
  try {
    eye = player.getHeadLocation();
    stalkerLoc = stalker && stalker.isValid() ? stalker.location : { x: eye.x, y: eye.y - 1.6, z: eye.z + 2 };
  } catch {
    return startScreamerKill(player, stalker, onComplete);
  }

  try {
    player.addEffect("slowness", 60, { amplifier: 255, showParticles: false });
  } catch {
    // ignore
  }

  // Sharp crimson slash flash
  try {
    player.camera.fade({
      fadeColor: { red: 0.72, green: 0.02, blue: 0.02 },
      fadeTime: { fadeInTime: 0.05, holdTime: 0.14, fadeOutTime: 0.42 },
    });
  } catch {
    // ignore
  }

  // Launch direction: flung backward & slightly sideways away from stalker (~2.2 blocks slide)
  const awayRaw = { x: eye.x - stalkerLoc.x, y: 0, z: eye.z - stalkerLoc.z };
  const away = Math.hypot(awayRaw.x, awayRaw.z) > 1e-3 ? vecNorm(awayRaw) : { x: 0, y: 0, z: 1 };
  const sign = Math.random() < 0.5 ? 1 : -1;
  const side = { x: -away.z * sign, y: 0, z: away.x * sign };
  const dir = vecNorm({ x: away.x * 0.72 + side.x * 0.48, y: 0, z: away.z * 0.72 + side.z * 0.48 });

  const lookTarget = { x: stalkerLoc.x, y: stalkerLoc.y + 1.95, z: stalkerLoc.z };
  const initialYaw = faceYaw(eye, lookTarget);
  const hd = Math.max(0.2, vecHorizDist(eye, lookTarget));
  const initialPitch = Math.max(-45, Math.min(35, -(Math.atan2(lookTarget.y - eye.y, hd) * 180) / Math.PI));

  activeKills.set(player.id, {
    mode: "decapitate",
    player,
    stalker,
    onComplete,
    ticks: 0,
    totalTicks: 48,
    pos: { x: eye.x, y: eye.y, z: eye.z },
    vel: { x: dir.x * 0.165, y: 0.085, z: dir.z * 0.165 },
    floorY: player.location.y + 0.2,
    yaw: initialYaw,
    pitch: initialPitch,
    yawSpeed: sign * (12.0 + Math.random() * 6.0),
    sign,
    bounced: false,
  });
  return true;
}

export function startRandomKill(player, stalker, onComplete) {
  // 70% Screamer Jumpscare, 30% Decapitation Head-Roll!
  if (Math.random() < 0.30) {
    return { mode: "decapitate", ok: startDecapitationKill(player, stalker, onComplete) };
  }
  return { mode: "screamer", ok: startScreamerKill(player, stalker, onComplete) };
}

function findFloorY(dim, pos, fallbackY) {
  const bx = Math.floor(pos.x);
  const bz = Math.floor(pos.z);
  const startY = Math.floor(pos.y);
  for (let y = startY; y >= startY - 4; y--) {
    try {
      const b = dim.getBlock({ x: bx, y, z: bz });
      if (b && !b.isAir && !b.isLiquid) {
        return y + 1.2;
      }
    } catch {
      break;
    }
  }
  return fallbackY;
}

function isBlocked(dim, x, y, z) {
  try {
    const b = dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
    return Boolean(b && !b.isAir && !b.isLiquid);
  } catch {
    return false;
  }
}

export function tickKills() {
  for (const [playerId, k] of activeKills.entries()) {
    try {
      const p = k.player;
      if (!p || !p.isValid()) {
        activeKills.delete(playerId);
        continue;
      }
      k.ticks++;

      if (k.mode === "screamer") {
        // Violent horror shake staring right into the Crimson Stalker's glowing eyes & gaping jaw!
        if (k.camLoc && k.ticks < k.totalTicks) {
          const sx = (Math.random() - 0.5) * 0.08;
          const sy = (Math.random() - 0.5) * 0.08;
          try {
            p.camera.setCamera("minecraft:free", {
              location: { x: k.camLoc.x + sx, y: k.camLoc.y + sy, z: k.camLoc.z + sx * 0.5 },
              rotation: { x: k.camPitch + (Math.random() - 0.5) * 4.0, y: k.camYaw + (Math.random() - 0.5) * 4.5 },
              easeOptions: { easeTime: 0.04, easeType: EasingType.Linear },
            });
          } catch {}
        }
        if (k.ticks >= k.totalTicks) {
          activeKills.delete(playerId);
          // Clear screamer overlay BEFORE & AFTER lethal damage so it never sticks after respawn!
          try { runCmd(p, "title @s title §r"); } catch {}
          try { runCmd(p, "title @s clear"); } catch {}
          try { p.onScreenDisplay.setTitle(" ", { fadeInDuration: 0, stayDuration: 0, fadeOutDuration: 0 }); } catch {}
          clearCameraSafe(p);
          executeLethalDamage(p, k.stalker);
          try { runCmd(p, "title @s title §r"); } catch {}
          try { runCmd(p, "title @s clear"); } catch {}
          if (k.onComplete) k.onComplete();
        }
        continue;
      }

      // Decapitation sequence (ticks 0..7 slash shock, ticks 8..48 severed head tumbling on floor)
      if (k.ticks <= 7) {
        k.yaw += k.sign * 5.0 + (Math.random() - 0.5) * 6.0;
        k.pitch = Math.max(-55, Math.min(45, k.pitch - 2.0 + (Math.random() - 0.5) * 4.0));
        try {
          p.camera.setCamera("minecraft:free", {
            location: k.pos,
            rotation: { x: k.pitch, y: k.yaw },
            easeOptions: { easeTime: 0.06, easeType: EasingType.Linear },
          });
        } catch {
          // ignore
        }
        if (k.ticks === 7) {
          // silent slash shock (no added animation sound)
        }
      } else {
        // Physics tumble on the ground for 2 full seconds (40 ticks)
        const dim = p.dimension;
        k.vel.y -= 0.085;
        let nx = k.pos.x + k.vel.x;
        let ny = k.pos.y + k.vel.y;
        let nz = k.pos.z + k.vel.z;

        const minY = findFloorY(dim, { x: k.pos.x, y: k.pos.y, z: k.pos.z }, k.floorY);
        let onFloor = false;
        if (ny <= minY) {
          ny = minY;
          if (!k.bounced && k.vel.y < -0.14) {
            k.bounced = true;
            k.vel.y = -k.vel.y * 0.30;
          } else {
            k.vel.y = 0;
            onFloor = true;
          }
        }
        if (isBlocked(dim, nx, ny + 0.08, k.pos.z)) {
          nx = k.pos.x;
          k.vel.x = -k.vel.x * 0.3;
        }
        if (isBlocked(dim, k.pos.x, ny + 0.08, nz)) {
          nz = k.pos.z;
          k.vel.z = -k.vel.z * 0.3;
        }

        const fric = onFloor ? 0.905 : 0.98;
        k.vel.x *= fric;
        k.vel.z *= fric;
        k.pos = { x: nx, y: ny, z: nz };

        // Yaw spin decay + pitch tumble wobble (Bedrock camera has pitch + yaw, no Z-roll)
        const rollFrac = Math.min(1, (k.ticks - 8) / 40);
        k.yawSpeed *= onFloor ? 0.925 : 0.98;
        k.yaw += k.yawSpeed;
        k.pitch = Math.max(-75, Math.min(75, -12 + Math.sin(rollFrac * Math.PI * 3.5) * 44 * (1 - rollFrac * 0.45)));

        try {
          p.camera.setCamera("minecraft:free", {
            location: k.pos,
            rotation: { x: k.pitch, y: k.yaw },
            easeOptions: { easeTime: 0.06, easeType: EasingType.Linear },
          });
        } catch {
          // ignore
        }

        if (k.ticks === 40) {
          try {
            p.camera.fade({
              fadeColor: { red: 0.02, green: 0.0, blue: 0.0 },
              fadeTime: { fadeInTime: 0.35, holdTime: 0.4, fadeOutTime: 0.25 },
            });
          } catch {
            // ignore
          }
        }
      }

      if (k.ticks >= k.totalTicks) {
        activeKills.delete(playerId);
        clearCameraSafe(p);
        executeLethalDamage(p, k.stalker);
        if (k.onComplete) k.onComplete();
      }
    } catch {
      // Guarantee camera & screamer overlay are never stranded on error
      activeKills.delete(playerId);
      try {
        clearCameraSafe(k.player);
        clearScreamerOverlay(k.player);
      } catch {}
    }
  }
}
