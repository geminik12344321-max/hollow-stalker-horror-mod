// scripts_src/director.js
// Unpredictable all-hours horror encounter director matching StalkerDirector.java:
// - Active morning, day & night with erratic timing
// - Moderate-frequency 5s STARE encounter ahead (perched on blocks) -> feral quadruped sprint
// - Sleeping-in-bed encounters (50/50 window watch OR bedroom door opener)
// - Unexpected spots (cliffs, dark caves, blind-spot rear flanks), tree peek/wave, corner peek, distant wave
// - Respects the 17-second empty-visibility freeze during the one-time "I SEE YOU" book event
// - Max 1 stalker within 95 blocks of each player
import { world } from "@minecraft/server";
import {
  findSafeStand,
  getSurfaceY,
  isAnyWindowOrBars,
  isDoorBlock,
  isDoorOpen,
  isLogBlock,
  isMorningTime,
  isNightTime,
  isSolid,
  isStandable,
  nearestCardinal,
  randFloat,
  randInt,
  safeBlock,
  vecDist,
  vecNorm,
} from "./util.js";
import { getHouseOrigin } from "./house.js";
import {
  STATE_BECKON,
  STATE_BED_DOOR_WATCH,
  STATE_CHASING,
  STATE_CHEST_SCREAM,
  STATE_DRAG_CRAWL,
  STATE_FRENZY_LUNGE,
  STATE_HEAD_TWITCH,
  STATE_JERKY_WALK,
  STATE_PEEK_LEFT,
  STATE_PEEK_RIGHT,
  STATE_SLUMP,
  STATE_SPIDER_CROUCH,
  STATE_STALKING,
  STATE_STARE_TRIGGER,
  STATE_TREE_PEEK_WAVE_LEFT,
  STATE_TREE_PEEK_WAVE_RIGHT,
  STATE_WAVING_FAR,
  STATE_WINDOW_WATCH,
  clearStalkerMap,
  getStalkerInfo,
  initStalker,
} from "./stalker.js";

const cooldowns = new Map();
const seenCounts = new Map();
const emptyPause = new Map();

export function pauseForStrangeEvent(playerId, seconds) {
  emptyPause.set(playerId, seconds);
  cooldowns.set(playerId, seconds + 12);
}

export function clearAllLeftoverStalkers() {
  clearStalkerMap();
  for (const dimId of ["minecraft:overworld", "minecraft:nether", "minecraft:the_end"]) {
    try {
      const dim = world.getDimension(dimId);
      for (const e of dim.getEntities({ type: "hollowstalker:hollow_stalker" })) {
        try { e.remove(); } catch {}
      }
    } catch {
      // ignore unloaded dimension
    }
  }
}

export function spawnStalkerAt(dim, pos, player, state, extra = {}) {
  try {
    const loc = { x: Math.floor(pos.x) + 0.5, y: Math.floor(pos.y), z: Math.floor(pos.z) + 0.5 };
    const ent = dim.spawnEntity("hollowstalker:hollow_stalker", loc);
    initStalker(ent, state, player, extra);
    try { ent.teleport(loc, { facingLocation: player.location, checkForBlocks: false }); } catch {}
    return ent;
  } catch {
    return undefined;
  }
}

export function trySpawnStareTrigger(dim, player) {
  const look = player.getViewDirection();
  const baseAng = Math.atan2(look.z, look.x);
  for (let i = 0; i < 20; i++) {
    const ang = baseAng + (Math.random() - 0.5) * 1.05;
    const dist = randFloat(10.5, 20.0);
    const bx = Math.floor(player.location.x + Math.cos(ang) * dist);
    const bz = Math.floor(player.location.z + Math.sin(ang) * dist);
    const topY = getSurfaceY(dim, bx, bz, player.location.y);
    let stand = undefined;
    if (topY !== undefined && Math.abs(topY - player.location.y) <= 8 && isStandable(dim, { x: bx, y: topY, z: bz })) {
      stand = { x: bx, y: topY, z: bz };
    } else {
      stand = findSafeStand(dim, bx, player.location.y, bz);
    }
    if (stand) return spawnStalkerAt(dim, stand, player, STATE_STARE_TRIGGER) !== undefined;
  }
  return false;
}

export function trySpawnBedDoorWatcher(dim, player) {
  const bp = player.location;
  let bestDoor = undefined;
  let bestStand = undefined;
  let bestScore = Infinity;

  for (let dx = -12; dx <= 12; dx++) {
    for (let dz = -12; dz <= 12; dz++) {
      const d2 = dx * dx + dz * dz;
      if (d2 < 4 || d2 > 144) continue;
      for (let dy = -2; dy <= 2; dy++) {
        const p = { x: Math.floor(bp.x) + dx, y: Math.floor(bp.y) + dy, z: Math.floor(bp.z) + dz };
        const b = safeBlock(dim, p);
        if (!b || !isDoorBlock(b)) continue;
        let isUpper = false;
        try { isUpper = Boolean(b.permutation.getState("upper_block_bit")); } catch {}
        const lower = isUpper ? { x: p.x, y: p.y - 1, z: p.z } : p;
        const outDir = nearestCardinal(lower.x + 0.5 - bp.x, lower.z + 0.5 - bp.z);
        const outside = { x: lower.x + outDir.x, y: lower.y, z: lower.z + outDir.z };
        const stand = isStandable(dim, outside)
          ? outside
          : isStandable(dim, { x: outside.x, y: outside.y - 1, z: outside.z })
            ? { x: outside.x, y: outside.y - 1, z: outside.z }
            : undefined;
        if (!stand) continue;
        const score = d2 + (!isDoorOpen(b) ? 0 : 25);
        if (score < bestScore) {
          bestScore = score;
          bestDoor = lower;
          bestStand = stand;
        }
      }
    }
  }
  if (bestDoor && bestStand) {
    return spawnStalkerAt(dim, bestStand, player, STATE_BED_DOOR_WATCH, { bedDoor: bestDoor }) !== undefined;
  }
  return false;
}

export function trySpawnWindowWatcher(dim, player) {
  const bp = player.location;
  let bestOutside = undefined;
  let bestD2 = Infinity;

  for (let dx = -12; dx <= 12; dx++) {
    for (let dz = -12; dz <= 12; dz++) {
      const d2 = dx * dx + dz * dz;
      if (d2 < 4 || d2 > 144) continue;
      for (let dy = 0; dy <= 3; dy++) {
        const wp = { x: Math.floor(bp.x) + dx, y: Math.floor(bp.y) + dy, z: Math.floor(bp.z) + dz };
        const b = safeBlock(dim, wp);
        if (!b || !isAnyWindowOrBars(b)) continue;
        const outDir = nearestCardinal(wp.x + 0.5 - bp.x, wp.z + 0.5 - bp.z);
        for (let drop = 0; drop <= 3; drop++) {
          const cand = { x: wp.x + outDir.x, y: wp.y - drop, z: wp.z + outDir.z };
          if (isStandable(dim, cand) && d2 < bestD2) {
            bestD2 = d2;
            bestOutside = cand;
            break;
          }
        }
      }
    }
  }
  if (bestOutside) return spawnStalkerAt(dim, bestOutside, player, STATE_WINDOW_WATCH) !== undefined;
  return false;
}

export function trySpawnUnexpectedSpot(dim, player, allowAggressive) {
  const strat = randInt(0, 2);
  if (strat === 0) {
    // Elevated cliff/roof above player
    for (let i = 0; i < 20; i++) {
      const ang = Math.random() * Math.PI * 2;
      const dist = randFloat(12, 30);
      const bx = Math.floor(player.location.x + Math.cos(ang) * dist);
      const bz = Math.floor(player.location.z + Math.sin(ang) * dist);
      const sy = getSurfaceY(dim, bx, bz, player.location.y);
      if (sy !== undefined && sy >= player.location.y + 3 && sy <= player.location.y + 13) {
        const p = { x: bx, y: sy, z: bz };
        if (isStandable(dim, p)) {
          return spawnStalkerAt(dim, p, player, Math.random() < 0.55 ? STATE_WAVING_FAR : STATE_STALKING) !== undefined;
        }
      }
    }
  }
  // Blind-spot rear diagonal flank (106..166 deg behind player!)
  const look = player.getViewDirection();
  const fwdAng = Math.atan2(look.z, look.x);
  for (let i = 0; i < 18; i++) {
    const side = Math.random() < 0.5 ? 1 : -1;
    const off = side * randFloat(1.85, 2.9);
    const dist = randFloat(10.5, 18.0);
    const bx = Math.floor(player.location.x + Math.cos(fwdAng + off) * dist);
    const bz = Math.floor(player.location.z + Math.sin(fwdAng + off) * dist);
    const stand = findSafeStand(dim, bx, player.location.y, bz);
    if (stand) {
      const r = Math.random();
      const st = allowAggressive && r < 0.35 ? STATE_CHASING : r < 0.65 ? STATE_STALKING : side > 0 ? STATE_PEEK_LEFT : STATE_PEEK_RIGHT;
      return spawnStalkerAt(dim, stand, player, st) !== undefined;
    }
  }
  return false;
}

export function trySpawnTreeEncounter(dim, player) {
  const look = player.getViewDirection();
  const baseAng = Math.atan2(look.z, look.x);
  for (let i = 0; i < 24; i++) {
    const ang = baseAng + (Math.random() - 0.5) * 2.5;
    const dist = randFloat(11, 30);
    const sx = Math.floor(player.location.x + Math.cos(ang) * dist);
    const sz = Math.floor(player.location.z + Math.sin(ang) * dist);
    const sy = getSurfaceY(dim, sx, sz, player.location.y);
    if (sy === undefined) continue;

    let treeBase = undefined;
    for (let ox = -2; ox <= 2 && !treeBase; ox++) {
      for (let oz = -2; oz <= 2 && !treeBase; oz++) {
        for (let oy = -2; oy <= 2; oy++) {
          const cand = { x: sx + ox, y: sy + oy, z: sz + oz };
          if (isLogBlock(safeBlock(dim, cand)) && isLogBlock(safeBlock(dim, { x: cand.x, y: cand.y + 1, z: cand.z }))) {
            treeBase = cand;
            break;
          }
        }
      }
    }
    if (!treeBase) continue;

    const away = vecNorm({ x: treeBase.x + 0.5 - player.location.x, y: 0, z: treeBase.z + 0.5 - player.location.z });
    const right = { x: -away.z, z: away.x };
    const sideSign = Math.random() < 0.5 ? 1 : -1;
    const mx = Math.floor(treeBase.x + 0.5 + away.x + right.x * sideSign * 0.85);
    const mz = Math.floor(treeBase.z + 0.5 + away.z + right.z * sideSign * 0.85);
    const stand = findSafeStand(dim, mx, treeBase.y, mz);
    if (!stand) continue;
    const wave = Math.random() < 0.55;
    const st = wave
      ? sideSign < 0 ? STATE_TREE_PEEK_WAVE_LEFT : STATE_TREE_PEEK_WAVE_RIGHT
      : sideSign < 0 ? STATE_PEEK_LEFT : STATE_PEEK_RIGHT;
    return spawnStalkerAt(dim, stand, player, st, { anchorTree: treeBase, peekSide: sideSign }) !== undefined;
  }
  return false;
}

export function trySpawnCornerPeek(dim, player) {
  const look = player.getViewDirection();
  const baseAng = Math.atan2(look.z, look.x);
  for (let i = 0; i < 20; i++) {
    const ang = baseAng + (Math.random() - 0.5) * 1.8;
    const dist = randFloat(12, 26);
    const bx = Math.floor(player.location.x + Math.cos(ang) * dist);
    const bz = Math.floor(player.location.z + Math.sin(ang) * dist);
    const ground = findSafeStand(dim, bx, player.location.y, bz);
    if (!ground) continue;
    const toP = vecNorm({ x: player.location.x - (ground.x + 0.5), y: 0, z: player.location.z - (ground.z + 0.5) });
    const rd = nearestCardinal(-toP.z, toP.x);
    const ld = { x: -rd.x, z: -rd.z };
    const rWall = isSolid(safeBlock(dim, { x: ground.x + rd.x, y: ground.y, z: ground.z + rd.z })) &&
                  isSolid(safeBlock(dim, { x: ground.x + rd.x, y: ground.y + 1, z: ground.z + rd.z }));
    const lWall = isSolid(safeBlock(dim, { x: ground.x + ld.x, y: ground.y, z: ground.z + ld.z })) &&
                  isSolid(safeBlock(dim, { x: ground.x + ld.x, y: ground.y + 1, z: ground.z + ld.z }));
    if (rWall !== lWall) {
      return spawnStalkerAt(dim, ground, player, rWall ? STATE_PEEK_LEFT : STATE_PEEK_RIGHT) !== undefined;
    }
  }
  return false;
}

export function trySpawnDistantWave(dim, player) {
  const look = player.getViewDirection();
  const baseAng = Math.atan2(look.z, look.x);
  for (let i = 0; i < 16; i++) {
    const ang = baseAng + (Math.random() - 0.5) * 1.4;
    const dist = randFloat(24, 42);
    const bx = Math.floor(player.location.x + Math.cos(ang) * dist);
    const bz = Math.floor(player.location.z + Math.sin(ang) * dist);
    const stand = findSafeStand(dim, bx, player.location.y, bz);
    if (stand) return spawnStalkerAt(dim, stand, player, STATE_WAVING_FAR) !== undefined;
  }
  return false;
}

export function trySpawnAggressiveHunt(dim, player) {
  for (let i = 0; i < 16; i++) {
    const ang = Math.random() * Math.PI * 2;
    const dist = randFloat(15, 31);
    const bx = Math.floor(player.location.x + Math.cos(ang) * dist);
    const bz = Math.floor(player.location.z + Math.sin(ang) * dist);
    const stand = findSafeStand(dim, bx, player.location.y, bz);
    if (stand) {
      const r = Math.random();
      const st = r < 0.30 ? STATE_CHASING : r < 0.52 ? STATE_FRENZY_LUNGE : r < 0.70 ? STATE_SPIDER_CROUCH : r < 0.85 ? STATE_JERKY_WALK : STATE_DRAG_CRAWL;
      return spawnStalkerAt(dim, stand, player, st) !== undefined;
    }
  }
  return false;
}

export function trySpawnHorrorVariant(dim, player, isNight) {
  const look = player.getViewDirection();
  const baseAng = Math.atan2(look.z, look.x);
  for (let i = 0; i < 16; i++) {
    const ang = baseAng + (Math.random() - 0.5) * 1.9;
    const dist = randFloat(13, 28);
    const bx = Math.floor(player.location.x + Math.cos(ang) * dist);
    const bz = Math.floor(player.location.z + Math.sin(ang) * dist);
    const stand = findSafeStand(dim, bx, player.location.y, bz);
    if (stand) {
      const pool = isNight
        ? [STATE_HEAD_TWITCH, STATE_DRAG_CRAWL, STATE_SPIDER_CROUCH, STATE_BECKON, STATE_SLUMP, STATE_CHEST_SCREAM, STATE_JERKY_WALK]
        : [STATE_HEAD_TWITCH, STATE_BECKON, STATE_SLUMP, STATE_JERKY_WALK, STATE_SPIDER_CROUCH];
      const st = pool[randInt(0, pool.length - 1)];
      return spawnStalkerAt(dim, stand, player, st) !== undefined;
    }
  }
  return false;
}

export function trySpawnStalkBehind(dim, player) {
  const look = player.getViewDirection();
  const backAng = Math.atan2(-look.z, -look.x);
  for (let i = 0; i < 14; i++) {
    const ang = backAng + (Math.random() - 0.5) * 1.8;
    const dist = randFloat(14, 28);
    const bx = Math.floor(player.location.x + Math.cos(ang) * dist);
    const bz = Math.floor(player.location.z + Math.sin(ang) * dist);
    const stand = findSafeStand(dim, bx, player.location.y, bz);
    if (stand) return spawnStalkerAt(dim, stand, player, STATE_STALKING) !== undefined;
  }
  return false;
}

// Called every 20 ticks (1s)
export function tickDirector(stalkerList) {
  try {
    const isNight = isNightTime(world);
    const isMorning = isMorningTime(world);
    const houseOrigin = getHouseOrigin();

    for (const player of world.getAllPlayers()) {
      try {
        if (!player.isValid()) continue;
        const dim = player.dimension;
        if (dim.id !== "minecraft:overworld") continue;
        const pid = player.id;

        // 17-second empty freeze during "I SEE YOU" book event
        const pause = emptyPause.get(pid) || 0;
        if (pause > 0) {
          emptyPause.set(pid, pause - 1);
          for (const s of stalkerList) {
            if (s.isValid() && vecDist(s.location, player.location) <= 85) {
              try { s.remove(); } catch {}
            }
          }
          continue;
        }

        const nearby = stalkerList.filter(
          (s) => s.isValid() && s.dimension.id === dim.id && vecDist(s.location, player.location) <= 95
        );

        // Priority: sleeping in bed -> 50/50 bedroom door opener OR bedroom window watcher
        if (player.isSleeping) {
          const alreadyWatch = nearby.some((s) => {
            const info = getStalkerInfo(s);
            return info && (info.state === STATE_WINDOW_WATCH || info.state === STATE_BED_DOOR_WATCH);
          });
          if (!alreadyWatch) {
            for (const s of nearby) {
              if (vecDist(s.location, player.location) > 18) {
                try { s.remove(); } catch {}
              }
            }
            const doorFirst = Math.random() < 0.5;
            const ok = doorFirst
              ? trySpawnBedDoorWatcher(dim, player) || trySpawnWindowWatcher(dim, player)
              : trySpawnWindowWatcher(dim, player) || trySpawnBedDoorWatcher(dim, player);
            if (ok) {
              cooldowns.set(pid, 20);
              continue;
            }
          }
        }

        let cd = cooldowns.get(pid);
        if (cd === undefined) {
          // Generous initial suspenseful calm before the very first unexpected appearance!
          cd = randInt(75, 125);
          cooldowns.set(pid, cd);
          continue;
        }
        if (cd > 0) {
          cooldowns.set(pid, cd - 1);
          continue;
        }
        if (nearby.length > 0) {
          cooldowns.set(pid, isNight ? 24 : 34);
          continue;
        }

        const seen = seenCounts.get(pid) || 0;
        const nearHouse = houseOrigin
          ? vecDist(player.location, houseOrigin) < 45
          : false;

        let spawned = false;
        if (isNight || nearHouse) {
          const roll = Math.random();
          // Rare, eerie, mostly unexpected appearances instead of constant chase spam!
          if (roll < 0.24) spawned = trySpawnUnexpectedSpot(dim, player, true);
          else if (roll < 0.44) spawned = trySpawnTreeEncounter(dim, player) || trySpawnCornerPeek(dim, player);
          else if (roll < 0.62) spawned = trySpawnCornerPeek(dim, player) || trySpawnUnexpectedSpot(dim, player, false);
          else if (roll < 0.76) spawned = trySpawnHorrorVariant(dim, player, true);
          else if (roll < 0.87) spawned = trySpawnStareTrigger(dim, player);
          else if (roll < 0.94) spawned = trySpawnAggressiveHunt(dim, player);
          else spawned = trySpawnDistantWave(dim, player);
          if (spawned) seenCounts.set(pid, seen + 1);
          cooldowns.set(pid, spawned ? (Math.random() < 0.15 ? randInt(28, 45) : randInt(62, 130)) : 18);
        } else {
          const roll = Math.random();
          if (roll < 0.28) spawned = trySpawnUnexpectedSpot(dim, player, isMorning && seen >= 2);
          else if (roll < 0.50) spawned = trySpawnTreeEncounter(dim, player) || trySpawnCornerPeek(dim, player);
          else if (roll < 0.66) spawned = trySpawnCornerPeek(dim, player);
          else if (roll < 0.79) spawned = trySpawnHorrorVariant(dim, player, false);
          else if (roll < 0.88) spawned = trySpawnDistantWave(dim, player);
          else if (roll < 0.95) spawned = trySpawnStareTrigger(dim, player);
          else spawned = trySpawnStalkBehind(dim, player);
          if (spawned) seenCounts.set(pid, seen + 1);
          const nextCd = isMorning
            ? Math.random() < 0.12 ? randInt(38, 60) : randInt(75, 155)
            : Math.random() < 0.12 ? randInt(50, 78) : randInt(105, 215);
          cooldowns.set(pid, spawned ? nextCd : 24);
        }
      } catch {
        // isolate per-player error
      }
    }
  } catch {
    // ignore
  }
}
