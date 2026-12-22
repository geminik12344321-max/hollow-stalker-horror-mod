// scripts_src/stalker.js
// Full 28-state (0..27) Hollow Stalker behavior & physics engine for Bedrock Script API 1.15.0.
// Mirrors HollowStalkerEntity.java closely:
// - Peek / tree peek-wave / tree hide / distant wave / 5s stare -> feral quadruped sprint
// - Silent dark-smoke corner vanish (no synthetic vanish audio!)
// - Fast water surface sprint -> water reach -> rapid 3D underwater swim chase
// - Reliable closed-door breaking in 5x5x2 box synced to Folder 11 door_bang.ogg
// - House window scan (every 10 ticks), glass smashing & wall-braced vault entry
// - 1-block crawl + emerge, tight-passage squeeze, ladder climb & spider wall walking
// - Sleeping-in-bed bedroom door opening & silent vanish on wake
// - Hazard avoidance (cacti, campfires, magma, fire, lava)
import { world } from "@minecraft/server";
import {
  clamp,
  gazeAt,
  getDoorLowerPos,
  isDoorBlock,
  isDoorOpen,
  isHazardAt,
  isHazardBlock,
  isKillablePlayer,
  isLadderBlock,
  isLogBlock,
  isNightTime,
  isSolid,
  isTrapdoorBlock,
  isWaterBlock,
  isWindowBlock,
  isWoodenDoor,
  isWoodenTrapdoor,
  nearestCardinal,
  playWorldSound,
  randInt,
  runCmd,
  safeBlock,
  spawnParticleSafe,
  vecDist,
  vecHorizDist,
  vecNorm,
  vecSub,
} from "./util.js";
import { isPlayerBeingKilled, startRandomKill } from "./kills.js";

export const STATE_IDLE = 0;
export const STATE_STALKING = 1;
export const STATE_PEEK_LEFT = 2;
export const STATE_PEEK_RIGHT = 3;
export const STATE_RETREAT_VANISH = 4;
export const STATE_WAVING_FAR = 5;
export const STATE_CHASING = 6;
export const STATE_BREAKING_DOOR = 7;
export const STATE_OPENING_TRAPDOOR = 8;
export const STATE_CLIMBING_LADDER = 9;
export const STATE_CLIMBING_BLOCKS = 10;
export const STATE_ATTACKING = 11;
export const STATE_CRAWLING = 12;
export const STATE_CRAWL_EMERGE = 13;
export const STATE_WINDOW_WATCH = 14;
export const STATE_TREE_PEEK_WAVE_LEFT = 15;
export const STATE_TREE_PEEK_WAVE_RIGHT = 16;
export const STATE_TREE_HIDE = 17;
export const STATE_STARE_TRIGGER = 18;
export const STATE_QUADRUPED_CHASE = 19;
export const STATE_SQUEEZE = 20;
export const STATE_WINDOW_BREAK_ENTER = 21;
export const STATE_WATER_SPRINT = 22;
export const STATE_WATER_REACH = 23;
export const STATE_SWIM_CHASE = 24;
export const STATE_BED_DOOR_WATCH = 25;
export const STATE_WALL_WALK = 26;
export const STATE_DECAPITATE_KILL = 27;

const stalkerData = new Map();

export function getStalkerInfo(entity) {
  return stalkerData.get(entity.id);
}

export function clearStalkerMap() {
  stalkerData.clear();
}

function aiEventForState(st) {
  if (st === STATE_STALKING) return "hs:to_stalk";
  if (st === STATE_CHASING || st === STATE_SQUEEZE) return "hs:to_chase";
  if (st === STATE_QUADRUPED_CHASE) return "hs:to_quad";
  return "hs:to_frozen";
}

function dimsEventForState(st) {
  if (st === STATE_CRAWLING || st === STATE_SWIM_CHASE) return "hollowstalker:set_crawl";
  if (st === STATE_QUADRUPED_CHASE) return "hollowstalker:set_quad";
  if (st === STATE_SQUEEZE || st === STATE_WINDOW_BREAK_ENTER) return "hollowstalker:set_squeeze";
  return "hollowstalker:set_standing";
}

function applyState(entity, data, newState) {
  data.state = newState;
  data.ticks = 0;
  data.watched = 0;
  data.awakeTicks = 0;
  data.reactionThreshold = 12 + randInt(0, 44);
  if (newState !== STATE_RETREAT_VANISH) {
    data.vanish = 0;
    try { entity.setProperty("hollowstalker:vanish", 0); } catch {}
  }
  try { entity.setProperty("hollowstalker:state", newState); } catch {}
  try { entity.triggerEvent(aiEventForState(newState)); } catch {}
  try { entity.triggerEvent(dimsEventForState(newState)); } catch {}
}

export function initStalker(entity, initialState, targetPlayer = undefined, extra = {}) {
  const data = {
    id: entity.id,
    state: -1,
    ticks: 0,
    watched: 0,
    awakeTicks: 0,
    vanish: 0,
    ambientTimer: 110,
    reactionThreshold: 14 + randInt(0, 38),
    anchorTree: extra.anchorTree || undefined,
    peekSide: extra.peekSide !== undefined ? extra.peekSide : 1,
    hideDuration: 55,
    hideRepeek: 0,
    activeDoor: extra.bedDoor || undefined,
    doorProgress: 0,
    doorDuration: 82,
    fakeDoorKnock: false,
    bedDoorOpened: false,
    activeTrapdoor: undefined,
    activeWindow: undefined,
    windowDest: undefined,
    windowCooldown: 0,
    windowScanTick: 0,
    climbDir: { x: 0, z: -1 },
    crawlDir: { x: 0, z: -1 },
    crawlInside: 0,
    crawlOpen: 0,
    returnToQuad: initialState === STATE_QUADRUPED_CHASE,
    stuckTicks: 0,
    lastPos: undefined,
    retreatDir: { x: 0, z: -1 },
    killPending: false,
    targetId: targetPlayer ? targetPlayer.id : undefined,
  };
  stalkerData.set(entity.id, data);
  applyState(entity, data, initialState);
  return data;
}

export function triggerVanish(entity, data, fromLoc = undefined) {
  if (data.state === STATE_RETREAT_VANISH) return;
  if (fromLoc) {
    const away = { x: entity.location.x - fromLoc.x, y: 0, z: entity.location.z - fromLoc.z };
    const n = vecNorm(away);
    data.retreatDir = Math.hypot(n.x, n.z) > 1e-3 ? { x: n.x, z: n.z } : { x: 0, z: -1 };
  }
  applyState(entity, data, STATE_RETREAT_VANISH);
  // Silent eerie disappearance (no synthetic sound!)
}

function aimPointForState(entity, st) {
  const l = entity.location;
  if (st === STATE_CRAWLING || st === STATE_SWIM_CHASE) return { x: l.x, y: l.y + 0.5, z: l.z };
  if (st === STATE_QUADRUPED_CHASE) return { x: l.x, y: l.y + 1.1, z: l.z };
  if (st === STATE_WINDOW_WATCH || st === STATE_BED_DOOR_WATCH) return { x: l.x, y: l.y + 2.0, z: l.z };
  return { x: l.x, y: l.y + 3.2, z: l.z };
}

function stepToward(entity, targetLoc, speed, dim, allowDirectY = false) {
  const cur = entity.location;
  const dx = targetLoc.x - cur.x;
  const dz = targetLoc.z - cur.z;
  const hd = Math.hypot(dx, dz);
  if (hd < 0.05 && !allowDirectY) {
    try {
      entity.teleport(cur, { facingLocation: { x: targetLoc.x, y: targetLoc.y, z: targetLoc.z } });
    } catch {}
    return;
  }

  let dir = hd > 1e-4 ? { x: dx / hd, z: dz / hd } : { x: 0, z: 0 };
  const ahead = { x: cur.x + dir.x * 0.9, y: cur.y, z: cur.z + dir.z * 0.9 };
  const aheadHead = { x: ahead.x, y: cur.y + 1, z: ahead.z };

  if (!allowDirectY && (isHazardAt(dim, ahead) || isSolid(safeBlock(dim, ahead)) || isSolid(safeBlock(dim, aheadHead)))) {
    const left = { x: -dir.z, z: dir.x };
    const right = { x: dir.z, z: -dir.x };
    const lp = { x: cur.x + left.x * 1.1, y: cur.y, z: cur.z + left.z * 1.1 };
    const rp = { x: cur.x + right.x * 1.1, y: cur.y, z: cur.z + right.z * 1.1 };
    const leftOk = !isHazardAt(dim, lp) && !isSolid(safeBlock(dim, lp));
    const rightOk = !isHazardAt(dim, rp) && !isSolid(safeBlock(dim, rp));

    if (leftOk && !rightOk) {
      dir = left;
    } else if (rightOk && !leftOk) {
      dir = right;
    } else if (leftOk && rightOk) {
      dir = (entity.id.charCodeAt(entity.id.length - 1) & 1) === 0 ? left : right;
    }
  }

  const nx = cur.x + dir.x * speed;
  let ny = cur.y;
  const nz = cur.z + dir.z * speed;

  if (allowDirectY) {
    const dy = targetLoc.y - cur.y;
    const total = Math.hypot(dx, dy, dz);
    if (total > 1e-4) {
      const k = Math.min(1, speed / total);
      try {
        entity.teleport(
          { x: cur.x + dx * k, y: cur.y + dy * k, z: cur.z + dz * k },
          { facingLocation: targetLoc, checkForBlocks: false }
        );
      } catch {}
    }
    return;
  }

  // Hop cleanly over 1-block solid step or hazard step
  const nextFeet = safeBlock(dim, { x: nx, y: cur.y, z: nz });
  const nextUp = safeBlock(dim, { x: nx, y: cur.y + 1, z: nz });
  const nextUp2 = safeBlock(dim, { x: nx, y: cur.y + 2, z: nz });
  if (isSolid(nextFeet) && !isSolid(nextUp) && !isSolid(nextUp2)) {
    ny = Math.floor(cur.y) + 1.0;
  }

  try {
    entity.teleport({ x: nx, y: ny, z: nz }, { facingLocation: targetLoc, checkForBlocks: false });
  } catch {}
}

function faceTarget(entity, loc) {
  try {
    entity.teleport(entity.location, { facingLocation: loc, checkForBlocks: false });
  } catch {}
}

function findNearestPlayer(dim, entity, preferredId) {
  const players = world.getAllPlayers().filter((p) => {
    try {
      return p.isValid() && p.dimension.id === dim.id;
    } catch {
      return false;
    }
  });
  if (players.length === 0) return undefined;
  if (preferredId) {
    const pref = players.find((p) => p.id === preferredId);
    if (pref) return pref;
  }
  let best = undefined;
  let bestD = 92.0;
  for (const p of players) {
    const d = vecDist(entity.location, p.location);
    if (d < bestD) {
      bestD = d;
      best = p;
    }
  }
  return best;
}

function findNearestTreeLog(dim, pos, radius) {
  let best = undefined;
  let bestD = Infinity;
  const ox = Math.floor(pos.x);
  const oy = Math.floor(pos.y);
  const oz = Math.floor(pos.z);
  for (let dx = -radius; dx <= radius; dx++) {
    for (let dz = -radius; dz <= radius; dz++) {
      const p = { x: ox + dx, y: oy, z: oz + dz };
      const b0 = safeBlock(dim, p);
      const b1 = safeBlock(dim, { x: p.x, y: p.y + 1, z: p.z });
      if (isLogBlock(b0) && isLogBlock(b1)) {
        const d = dx * dx + dz * dz;
        if (d < bestD) {
          bestD = d;
          best = p;
        }
      }
    }
  }
  return best;
}

function findWaterSurfaceY(dim, loc) {
  let cx = Math.floor(loc.x);
  let cy = Math.floor(loc.y);
  let cz = Math.floor(loc.z);
  if (!isWaterBlock(safeBlock(dim, { x: cx, y: cy, z: cz })) && isWaterBlock(safeBlock(dim, { x: cx, y: cy - 1, z: cz }))) {
    cy -= 1;
  }
  for (let i = 0; i < 16; i++) {
    if (isWaterBlock(safeBlock(dim, { x: cx, y: cy + 1, z: cz }))) {
      cy += 1;
    } else {
      break;
    }
  }
  return cy + 1.0;
}

function touchingOrOverWater(entity, dim) {
  if (entity.isInWater) return true;
  const l = entity.location;
  return isWaterBlock(safeBlock(dim, l)) || isWaterBlock(safeBlock(dim, { x: l.x, y: l.y - 0.8, z: l.z }));
}

function startHidingBehindTree(entity, data, treePos, player, dim) {
  data.anchorTree = treePos;
  data.hideDuration = 34 + randInt(0, 64);
  applyState(entity, data, STATE_TREE_HIDE);
  playWorldSound(dim, "hollowstalker.peek_whisper", entity.location, { volume: 0.9, pitch: 0.82 });
  moveBehindTree(entity, data, player, dim);
}

function moveBehindTree(entity, data, player, dim) {
  if (!data.anchorTree || !player) return;
  const away = vecNorm({
    x: data.anchorTree.x + 0.5 - player.location.x,
    y: 0,
    z: data.anchorTree.z + 0.5 - player.location.z,
  });
  if (Math.hypot(away.x, away.z) < 1e-3) return;
  const tx = data.anchorTree.x + 0.5 + away.x * 1.15;
  const tz = data.anchorTree.z + 0.5 + away.z * 1.15;
  if (vecHorizDist(entity.location, { x: tx, y: entity.location.y, z: tz }) > 0.14) {
    stepToward(entity, { x: tx, y: entity.location.y, z: tz }, 0.30, dim);
  }
  faceTarget(entity, player.location);
}

function beginLethalKill(entity, data, player) {
  if (data.killPending || !isKillablePlayer(player) || isPlayerBeingKilled(player.id)) return;
  data.killPending = true;
  const res = startRandomKill(player, entity, () => {
    data.killPending = false;
    if (entity.isValid()) {
      triggerVanish(entity, data, player.location);
    }
  });
  if (res.ok) {
    applyState(entity, data, res.mode === "decapitate" ? STATE_DECAPITATE_KILL : STATE_ATTACKING);
  } else {
    data.killPending = false;
  }
}

function tryFindDoorOrTrapdoor(entity, data, player, dim, aggressive) {
  const bx = Math.floor(entity.location.x);
  const by = Math.floor(entity.location.y);
  const bz = Math.floor(entity.location.z);

  // Full 5x5x2 box scan for closed wooden doors within <= 2.5 blocks
  let bestDoor = undefined;
  let bestDSq = Infinity;
  for (let dx = -2; dx <= 2; dx++) {
    for (let dz = -2; dz <= 2; dz++) {
      for (let dy = 0; dy <= 1; dy++) {
        const p = { x: bx + dx, y: by + dy, z: bz + dz };
        const b = safeBlock(dim, p);
        if (b && isWoodenDoor(b) && !isDoorOpen(b)) {
          const lower = getDoorLowerPos(dim, p);
          if (!lower) continue;
          const dSq = Math.pow(lower.x + 0.5 - entity.location.x, 2) + Math.pow(lower.z + 0.5 - entity.location.z, 2);
          if (dSq <= 6.25 && dSq < bestDSq) {
            bestDSq = dSq;
            bestDoor = lower;
          }
        }
      }
    }
  }
  if (bestDoor) {
    data.activeDoor = bestDoor;
    data.doorProgress = 0;
    data.fakeDoorKnock = !aggressive && Math.random() < 0.25;
    data.doorDuration = data.fakeDoorKnock ? 56 : 82;
    applyState(entity, data, STATE_BREAKING_DOOR);
    return true;
  }

  // Trapdoor scan
  const card = nearestCardinal(player.location.x - entity.location.x, player.location.z - entity.location.z);
  const dy = player.location.y - entity.location.y;
  const trapChecks = [
    { x: bx, y: by - 1, z: bz },
    { x: bx + card.x, y: by - 1, z: bz + card.z },
    { x: bx + card.x, y: by, z: bz + card.z },
    { x: bx, y: by + 1, z: bz },
    { x: bx, y: by + 2, z: bz },
    { x: bx + card.x, y: by + 1, z: bz + card.z },
  ];
  for (const tp of trapChecks) {
    const b = safeBlock(dim, tp);
    if (b && isWoodenTrapdoor(b) && !isDoorOpen(b)) {
      const relevant = (tp.y < by && dy < -1.0) || (tp.y > by && dy > 1.0) || tp.y === by;
      if (relevant) {
        data.activeTrapdoor = tp;
        applyState(entity, data, STATE_OPENING_TRAPDOOR);
        return true;
      }
    }
  }
  return false;
}

function tryCheckWindowBreak(entity, data, player, dim) {
  const bx = Math.floor(entity.location.x);
  const by = Math.floor(entity.location.y);
  const bz = Math.floor(entity.location.z);
  let bestWin = undefined;
  let bestD = Infinity;
  const pDist = vecDist(entity.location, player.location);
  const scanR = 6;

  for (let dx = -scanR; dx <= scanR; dx++) {
    for (let dz = -scanR; dz <= scanR; dz++) {
      for (let dy = 0; dy <= 2; dy++) {
        const p = { x: bx + dx, y: by + dy, z: bz + dz };
        const b = safeBlock(dim, p);
        if (!b || !isWindowBlock(b)) continue;
        const dm = Math.hypot(p.x + 0.5 - entity.location.x, p.y - entity.location.y, p.z + 0.5 - entity.location.z);
        const dp = Math.hypot(p.x + 0.5 - player.location.x, p.z + 0.5 - player.location.z);
        if (dm <= 2.6 || dp < pDist + 2.0) {
          if (dm < bestD) {
            bestD = dm;
            bestWin = p;
          }
        }
      }
    }
  }
  if (!bestWin || bestD > 2.65) return false;

  const dir = nearestCardinal(bestWin.x + 0.5 - entity.location.x, bestWin.z + 0.5 - entity.location.z);
  const inside = { x: bestWin.x + dir.x, y: bestWin.y, z: bestWin.z + dir.z };
  let floorY = inside.y;
  for (let drop = 0; drop <= 3; drop++) {
    if (isSolid(safeBlock(dim, { x: inside.x, y: inside.y - drop - 1, z: inside.z }))) {
      floorY = inside.y - drop;
      break;
    }
  }
  data.activeWindow = bestWin;
  data.windowDest = { x: inside.x + 0.5, y: floorY, z: inside.z + 0.5 };
  applyState(entity, data, STATE_WINDOW_BREAK_ENTER);
  return true;
}

function tryStartCrawl(entity, data, player, dim) {
  const bx = Math.floor(entity.location.x);
  const by = Math.floor(entity.location.y);
  const bz = Math.floor(entity.location.z);
  const hereOpen = !isSolid(safeBlock(dim, { x: bx, y: by, z: bz }));
  const hereCeil = isSolid(safeBlock(dim, { x: bx, y: by + 1, z: bz }));
  if (hereOpen && hereCeil) {
    data.crawlDir = nearestCardinal(player.location.x - entity.location.x, player.location.z - entity.location.z);
    data.crawlInside = 0;
    data.crawlOpen = 0;
    applyState(entity, data, STATE_CRAWLING);
    return true;
  }

  const p = nearestCardinal(player.location.x - entity.location.x, player.location.z - entity.location.z);
  const dirs = [p, { x: -p.z, z: p.x }, { x: p.z, z: -p.x }];
  for (const d of dirs) {
    const f = { x: bx + d.x, y: by, z: bz + d.z };
    const fb = safeBlock(dim, f);
    if (isDoorBlock(fb) || isTrapdoorBlock(fb)) continue;
    if (!isSolid(fb) && isSolid(safeBlock(dim, { x: f.x, y: f.y + 1, z: f.z }))) {
      data.crawlDir = d;
      data.crawlInside = 0;
      data.crawlOpen = 0;
      applyState(entity, data, STATE_CRAWLING);
      return true;
    }
  }
  return false;
}

function tryStartSqueeze(entity, data, player, dim) {
  const bx = Math.floor(entity.location.x);
  const by = Math.floor(entity.location.y);
  const bz = Math.floor(entity.location.z);
  const d = nearestCardinal(player.location.x - entity.location.x, player.location.z - entity.location.z);
  const left = { x: -d.z, z: d.x };
  const right = { x: d.z, z: -d.x };
  for (const t of [
    { x: bx, y: by, z: bz },
    { x: bx + d.x, y: by, z: bz + d.z },
  ]) {
    const f0 = safeBlock(dim, t);
    const f1 = safeBlock(dim, { x: t.x, y: t.y + 1, z: t.z });
    if (isSolid(f0) || isSolid(f1)) continue;
    if (isDoorBlock(f0) && !isDoorOpen(f0)) continue;
    const lw = isSolid(safeBlock(dim, { x: t.x + left.x, y: t.y, z: t.z + left.z })) ||
               isSolid(safeBlock(dim, { x: t.x + left.x, y: t.y + 1, z: t.z + left.z }));
    const rw = isSolid(safeBlock(dim, { x: t.x + right.x, y: t.y, z: t.z + right.z })) ||
               isSolid(safeBlock(dim, { x: t.x + right.x, y: t.y + 1, z: t.z + right.z }));
    const lowCeil = isSolid(safeBlock(dim, { x: t.x, y: t.y + 2, z: t.z })) ||
                    isSolid(safeBlock(dim, { x: t.x, y: t.y + 3, z: t.z }));
    if ((lw && rw) || (lowCeil && (lw || rw))) {
      data.crawlDir = d;
      applyState(entity, data, STATE_SQUEEZE);
      return true;
    }
  }
  return false;
}

function tryStartLadderClimb(entity, data, dim) {
  const bx = Math.floor(entity.location.x);
  const by = Math.floor(entity.location.y);
  const bz = Math.floor(entity.location.z);
  for (let dx = -1; dx <= 1; dx++) {
    for (let dz = -1; dz <= 1; dz++) {
      if (isLadderBlock(safeBlock(dim, { x: bx + dx, y: by, z: bz + dz })) ||
          isLadderBlock(safeBlock(dim, { x: bx + dx, y: by + 1, z: bz + dz }))) {
        data.climbDir = nearestCardinal(dx, dz);
        applyState(entity, data, STATE_CLIMBING_LADDER);
        return true;
      }
    }
  }
  return false;
}

function tryStartWallClimb(entity, data, player, dim, dy, horizDist) {
  const bx = Math.floor(entity.location.x);
  const by = Math.floor(entity.location.y);
  const bz = Math.floor(entity.location.z);
  const dir = nearestCardinal(player.location.x - entity.location.x, player.location.z - entity.location.z);

  if (dy > 1.3 && horizDist < 13.0) {
    const f0 = { x: bx + dir.x, y: by, z: bz + dir.z };
    const f1 = { x: f0.x, y: by + 1, z: f0.z };
    if (!isHazardAt(dim, f0) && (isSolid(safeBlock(dim, f0)) || isSolid(safeBlock(dim, f1)))) {
      data.climbDir = dir;
      applyState(entity, data, STATE_CLIMBING_BLOCKS);
      return true;
    }
  }

  if (data.stuckTicks >= 30) {
    for (const d of [
      { x: 1, z: 0 },
      { x: -1, z: 0 },
      { x: 0, z: 1 },
      { x: 0, z: -1 },
    ]) {
      const w0 = safeBlock(dim, { x: bx + d.x, y: by, z: bz + d.z });
      const w1 = safeBlock(dim, { x: bx + d.x, y: by + 1, z: bz + d.z });
      if (isSolid(w0) && isSolid(w1) && !isHazardBlock(w0) && !isDoorBlock(w0) && !isWindowBlock(w0)) {
        data.climbDir = d;
        data.stuckTicks = 0;
        applyState(entity, data, STATE_WALL_WALK);
        return true;
      }
    }
  }
  return false;
}

function resumeChase(entity, data) {
  applyState(entity, data, data.returnToQuad ? STATE_QUADRUPED_CHASE : STATE_CHASING);
}

function tickSingleStalker(entity) {
  if (!entity.isValid()) {
    stalkerData.delete(entity.id);
    return;
  }
  let data = stalkerData.get(entity.id);
  if (!data) {
    let initSt = STATE_STALKING;
    try {
      const p = entity.getProperty("hollowstalker:state");
      if (typeof p === "number") initSt = p;
    } catch {}
    data = initStalker(entity, initSt);
  }

  if (data.killPending) {
    const dim = entity.dimension;
    const p = findNearestPlayer(dim, entity, data.targetId);
    if (p) faceTarget(entity, p.location);
    return;
  }

  const dim = entity.dimension;
  const player = findNearestPlayer(dim, entity, data.targetId);
  const isNight = isNightTime(world);

  data.ticks++;
  if (data.ambientTimer > 0) data.ambientTimer--;
  if (data.windowCooldown > 0) data.windowCooldown--;
  data.windowScanTick++;

  // Track stuck ticks for wall-walk trigger
  if (data.lastPos) {
    const moved = vecHorizDist(entity.location, data.lastPos);
    if (moved < 0.04) data.stuckTicks++;
    else data.stuckTicks = 0;
  }
  data.lastPos = { x: entity.location.x, y: entity.location.y, z: entity.location.z };

  // Emergency hazard avoidance step
  if (data.state !== STATE_RETREAT_VANISH && data.state !== STATE_SWIM_CHASE && isHazardAt(dim, entity.location)) {
    for (const d of [{ x: 1, z: 0 }, { x: -1, z: 0 }, { x: 0, z: 1 }, { x: 0, z: -1 }]) {
      const esc = { x: entity.location.x + d.x, y: entity.location.y, z: entity.location.z + d.z };
      if (!isHazardAt(dim, esc) && !isSolid(safeBlock(dim, esc))) {
        try { entity.teleport({ x: entity.location.x + d.x * 0.45, y: entity.location.y + 0.1, z: entity.location.z + d.z * 0.45 }); } catch {}
        break;
      }
    }
  }

  // Periodic subtle ambient sound
  if (
    player &&
    data.ambientTimer <= 0 &&
    data.state !== STATE_RETREAT_VANISH &&
    data.state !== STATE_WAVING_FAR &&
    data.state !== STATE_WINDOW_WATCH &&
    data.state !== STATE_BED_DOOR_WATCH &&
    data.state !== STATE_TREE_HIDE &&
    data.state !== STATE_STARE_TRIGGER
  ) {
    if (vecDist(entity.location, player.location) < 22.0) {
      playWorldSound(dim, "hollowstalker.stalker_ambient", entity.location, { volume: 0.75, pitch: 0.9 });
    }
    data.ambientTimer = 140 + randInt(0, 140);
  }

  const st = data.state;

  if (st === STATE_RETREAT_VANISH) {
    const prog = Math.min(1.0, data.ticks / 24.0);
    data.vanish = prog;
    try { entity.setProperty("hollowstalker:vanish", prog); } catch {}
    const l = entity.location;
    try {
      entity.teleport({ x: l.x + data.retreatDir.x * 0.14, y: l.y, z: l.z + data.retreatDir.z * 0.14 }, { checkForBlocks: false });
    } catch {}
    if (data.ticks % 2 === 0) {
      spawnParticleSafe(dim, "minecraft:campfire_smoke_particle", { x: l.x, y: l.y + 2.2, z: l.z });
      spawnParticleSafe(dim, "minecraft:basic_smoke_particle", { x: l.x, y: l.y + 1.2, z: l.z });
    }
    if (data.ticks >= 24) {
      stalkerData.delete(entity.id);
      try { entity.remove(); } catch {}
    }
    return;
  }

  if (!player) {
    if (data.ticks > 360) triggerVanish(entity, data);
    return;
  }

  const dist = vecDist(entity.location, player.location);
  const horizDist = vecHorizDist(entity.location, player.location);
  const dy = player.location.y - entity.location.y;

  switch (st) {
    case STATE_IDLE: {
      faceTarget(entity, player.location);
      if (isNight && dist < 28) applyState(entity, data, STATE_CHASING);
      else if (dist < 11) {
        if (isNight) applyState(entity, data, STATE_CHASING);
        else triggerVanish(entity, data, player.location);
      } else if (data.ticks > 70) {
        applyState(entity, data, STATE_STALKING);
      }
      break;
    }

    case STATE_STALKING: {
      const looked = gazeAt(player, aimPointForState(entity, st), 0.76);
      if (looked) {
        data.watched++;
        // Freeze while watched
        if (data.state !== STATE_IDLE) {
          try { entity.triggerEvent("hs:to_frozen"); } catch {}
        }
        faceTarget(entity, player.location);
        if (data.watched >= data.reactionThreshold) {
          const tree = findNearestTreeLog(dim, entity.location, 4);
          const roll = Math.random();
          if (tree && roll < 0.4) {
            startHidingBehindTree(entity, data, tree, player, dim);
          } else if ((isNight && dist < 30 && roll < 0.78) || (!isNight && dist < 16 && roll < 0.35)) {
            playWorldSound(dim, "hollowstalker.stalker_chase", entity.location, { volume: 1.4, pitch: 0.95 });
            applyState(entity, data, STATE_CHASING);
          } else if (!isNight && roll < 0.3 && dist > 16) {
            applyState(entity, data, STATE_WAVING_FAR);
          } else {
            triggerVanish(entity, data, player.location);
          }
          return;
        }
      } else {
        data.watched = Math.max(0, data.watched - 1);
        if (dist <= 14.0) {
          try { entity.triggerEvent("hs:to_frozen"); } catch {}
          faceTarget(entity, player.location);
        } else {
          try { entity.triggerEvent("hs:to_stalk"); } catch {}
        }
        if (isNight && dist < 22 && Math.random() < 0.04) {
          playWorldSound(dim, "hollowstalker.stalker_chase", entity.location, { volume: 1.4, pitch: 0.95 });
          applyState(entity, data, STATE_CHASING);
          return;
        }
      }
      if (tryFindDoorOrTrapdoor(entity, data, player, dim, false)) return;
      if (data.ticks > 400) {
        if (isNight && dist < 44) applyState(entity, data, STATE_CHASING);
        else triggerVanish(entity, data, player.location);
      }
      break;
    }

    case STATE_PEEK_LEFT:
    case STATE_PEEK_RIGHT: {
      faceTarget(entity, player.location);
      if (data.ticks === 2) playWorldSound(dim, "hollowstalker.peek_whisper", entity.location, { volume: 1.1, pitch: 0.9 });
      const looked = gazeAt(player, aimPointForState(entity, st), 0.72);
      if (looked) data.watched++;
      if (dist < 10.5 || (looked && data.watched >= data.reactionThreshold) || data.ticks > 250) {
        const tree = data.anchorTree || findNearestTreeLog(dim, entity.location, 2);
        const roll = Math.random();
        if (tree && looked && data.hideRepeek < 2 && roll < 0.55) {
          startHidingBehindTree(entity, data, tree, player, dim);
        } else if ((isNight || roll < 0.22) && dist < 13 && roll < 0.38) {
          playWorldSound(dim, "hollowstalker.stalker_chase", entity.location, { volume: 1.4, pitch: 0.95 });
          applyState(entity, data, STATE_CHASING);
        } else {
          triggerVanish(entity, data, player.location);
        }
      }
      break;
    }

    case STATE_TREE_PEEK_WAVE_LEFT:
    case STATE_TREE_PEEK_WAVE_RIGHT: {
      faceTarget(entity, player.location);
      if (data.ticks === 4) playWorldSound(dim, "hollowstalker.wave_eerie", entity.location, { volume: 1.2, pitch: 0.95 });
      const looked = gazeAt(player, aimPointForState(entity, st), 0.76);
      if (looked) data.watched++;
      if (dist < 10.5 || data.watched >= data.reactionThreshold || data.ticks > 240) {
        const tree = data.anchorTree || findNearestTreeLog(dim, entity.location, 3);
        const roll = Math.random();
        if (dist < 8.5 && (isNight || roll < 0.25) && roll < 0.48) {
          playWorldSound(dim, "hollowstalker.stalker_chase", entity.location, { volume: 1.4, pitch: 0.95 });
          applyState(entity, data, STATE_CHASING);
        } else if (tree && data.hideRepeek < 2 && roll < 0.68) {
          startHidingBehindTree(entity, data, tree, player, dim);
        } else {
          triggerVanish(entity, data, player.location);
        }
      }
      break;
    }

    case STATE_TREE_HIDE: {
      if (!data.anchorTree) {
        triggerVanish(entity, data, player.location);
        return;
      }
      moveBehindTree(entity, data, player, dim);
      if (dist < 6.0) {
        if (isNight && Math.random() < 0.55) {
          playWorldSound(dim, "hollowstalker.stalker_chase", entity.location, { volume: 1.4, pitch: 0.95 });
          applyState(entity, data, STATE_CHASING);
        } else {
          triggerVanish(entity, data, player.location);
        }
        return;
      }
      if (data.ticks >= data.hideDuration) {
        data.hideRepeek++;
        const roll = Math.random();
        if (roll < 0.48 && data.hideRepeek <= 2) {
          data.peekSide = -data.peekSide;
          const wave = Math.random() < 0.6;
          applyState(
            entity,
            data,
            wave
              ? data.peekSide < 0 ? STATE_TREE_PEEK_WAVE_LEFT : STATE_TREE_PEEK_WAVE_RIGHT
              : data.peekSide < 0 ? STATE_PEEK_LEFT : STATE_PEEK_RIGHT
          );
        } else if (isNight && dist < 24 && roll < 0.74) {
          playWorldSound(dim, "hollowstalker.stalker_chase", entity.location, { volume: 1.4, pitch: 0.95 });
          applyState(entity, data, STATE_CHASING);
        } else {
          triggerVanish(entity, data, player.location);
        }
      }
      break;
    }

    case STATE_WAVING_FAR: {
      faceTarget(entity, player.location);
      if (data.ticks === 5) playWorldSound(dim, "hollowstalker.wave_eerie", entity.location, { volume: 1.5, pitch: 0.95 });
      if (gazeAt(player, aimPointForState(entity, st), 0.78)) data.watched++;
      if (dist < 20.0 || data.watched > 38 + randInt(0, 40) || data.ticks > 260) {
        const tree = findNearestTreeLog(dim, entity.location, 3);
        if (tree && Math.random() < 0.45) {
          startHidingBehindTree(entity, data, tree, player, dim);
        } else if (isNight && dist < 24 && Math.random() < 0.35) {
          applyState(entity, data, STATE_CHASING);
        } else {
          triggerVanish(entity, data, player.location);
        }
      }
      break;
    }

    case STATE_WINDOW_WATCH: {
      faceTarget(entity, player.location);
      if (data.ticks === 3) playWorldSound(dim, "hollowstalker.peek_whisper", entity.location, { volume: 1.2, pitch: 0.82 });
      if (player.isSleeping) {
        data.awakeTicks = 0;
        return;
      }
      data.awakeTicks++;
      if (data.awakeTicks >= 24 || dist < 3.4) {
        if (isNight && Math.random() < 0.45) applyState(entity, data, STATE_CHASING);
        else triggerVanish(entity, data, player.location);
      }
      break;
    }

    case STATE_BED_DOOR_WATCH: {
      faceTarget(entity, player.location);
      if (!data.bedDoorOpened && data.ticks >= 8) {
        data.bedDoorOpened = true;
        if (data.activeDoor) {
          for (const dyOff of [0, 1]) {
            const dp = { x: data.activeDoor.x, y: data.activeDoor.y + dyOff, z: data.activeDoor.z };
            const db = safeBlock(dim, dp);
            if (db && isDoorBlock(db)) {
              try {
                db.setPermutation(db.permutation.withState("open_bit", true));
              } catch {}
            }
          }
          playWorldSound(dim, "random.door_open", data.activeDoor, { volume: 1.3, pitch: 0.72 });
        }
        playWorldSound(dim, "hollowstalker.peek_whisper", entity.location, { volume: 1.2, pitch: 0.8 });
      }
      if (player.isSleeping) {
        data.awakeTicks = 0;
        return;
      }
      data.awakeTicks++;
      if (data.awakeTicks >= 7) {
        triggerVanish(entity, data, player.location);
      }
      break;
    }

    case STATE_STARE_TRIGGER: {
      faceTarget(entity, player.location);
      if (dist < 4.8 && isKillablePlayer(player)) {
        data.returnToQuad = true;
        playWorldSound(dim, "hollowstalker.stalker_chase", entity.location, { volume: 1.6, pitch: 0.72 });
        applyState(entity, data, STATE_QUADRUPED_CHASE);
        return;
      }
      if (gazeAt(player, aimPointForState(entity, st), 0.72)) {
        data.watched++;
        if (data.watched === 40 || data.watched === 75) {
          playWorldSound(dim, "hollowstalker.peek_whisper", entity.location, { volume: 1.1, pitch: 0.68 });
        }
        // EXACTLY 5 seconds (100 ticks) continuous staring -> FERAL ALL-FOURS QUADRUPED SPRINT!
        if (data.watched >= 100) {
          data.returnToQuad = true;
          playWorldSound(dim, "hollowstalker.stalker_chase", entity.location, { volume: 1.6, pitch: 0.72 });
          applyState(entity, data, STATE_QUADRUPED_CHASE);
          return;
        }
      } else {
        data.watched = Math.max(0, data.watched - 1);
      }
      if (data.ticks > 360) triggerVanish(entity, data, player.location);
      break;
    }

    case STATE_CHASING:
    case STATE_QUADRUPED_CHASE: {
      const isQuad = st === STATE_QUADRUPED_CHASE;
      if (dist <= 2.85 && Math.abs(dy) <= 3.5 && isKillablePlayer(player)) {
        beginLethalKill(entity, data, player);
        return;
      }
      if (touchingOrOverWater(entity, dim)) {
        applyState(entity, data, STATE_WATER_SPRINT);
        return;
      }
      if (tryFindDoorOrTrapdoor(entity, data, player, dim, true)) return;
      if (data.windowCooldown <= 0 && data.windowScanTick % 10 === 0) {
        if (tryCheckWindowBreak(entity, data, player, dim)) return;
      }
      if (tryStartCrawl(entity, data, player, dim)) return;
      if (!isQuad && tryStartSqueeze(entity, data, player, dim)) return;
      if (Math.abs(dy) > 1.2 && tryStartLadderClimb(entity, data, dim)) return;
      if (tryStartWallClimb(entity, data, player, dim, dy, horizDist)) return;

      // Boost quadruped sprint slightly faster than native AI if needed
      if (isQuad && dist > 2.85) {
        if (data.stuckTicks > 6) stepToward(entity, player.location, 0.45, dim);
      } else if (data.stuckTicks > 18 && horizDist > 2.0) {
        stepToward(entity, player.location, isNight ? 0.34 : 0.30, dim);
      }

      if (dist > 82 || (!isNight && !isQuad && data.ticks > 480 && dist > 28)) {
        triggerVanish(entity, data, player.location);
      }
      break;
    }

    case STATE_BREAKING_DOOR: {
      if (!data.activeDoor) {
        resumeChase(entity, data);
        return;
      }
      const db = safeBlock(dim, data.activeDoor);
      if (!db || !isDoorBlock(db) || isDoorOpen(db)) {
        data.activeDoor = undefined;
        resumeChase(entity, data);
        return;
      }
      faceTarget(entity, data.activeDoor);
      data.doorProgress++;
      if (data.doorProgress === 1 || data.doorProgress % 84 === 1) {
        playWorldSound(dim, "hollowstalker.door_bang", data.activeDoor, { volume: 2.6, pitch: 1.0 });
      }
      if (data.doorProgress % 12 === 6) {
        spawnParticleSafe(dim, "minecraft:basic_smoke_particle", {
          x: data.activeDoor.x + 0.5,
          y: data.activeDoor.y + 1.0,
          z: data.activeDoor.z + 0.5,
        });
      }
      if (data.doorProgress >= data.doorDuration) {
        if (data.fakeDoorKnock) {
          data.activeDoor = undefined;
          triggerVanish(entity, data, player.location);
          return;
        }
        runCmd(dim, `setblock ${data.activeDoor.x} ${data.activeDoor.y} ${data.activeDoor.z} air destroy`);
        playWorldSound(dim, "hollowstalker.door_break", data.activeDoor, { volume: 2.0, pitch: 0.9 });
        data.activeDoor = undefined;
        resumeChase(entity, data);
      }
      break;
    }

    case STATE_OPENING_TRAPDOOR: {
      if (!data.activeTrapdoor) {
        resumeChase(entity, data);
        return;
      }
      const tb = safeBlock(dim, data.activeTrapdoor);
      if (!tb || !isTrapdoorBlock(tb)) {
        data.activeTrapdoor = undefined;
        resumeChase(entity, data);
        return;
      }
      faceTarget(entity, data.activeTrapdoor);
      if (data.ticks === 12) {
        try { tb.setPermutation(tb.permutation.withState("open_bit", true)); } catch {}
        playWorldSound(dim, "hollowstalker.trapdoor_creak", data.activeTrapdoor, { volume: 1.4, pitch: 0.85 });
      }
      if (data.ticks >= 24) {
        data.activeTrapdoor = undefined;
        resumeChase(entity, data);
      }
      break;
    }

    case STATE_WINDOW_BREAK_ENTER: {
      if (!data.activeWindow || !data.windowDest) {
        resumeChase(entity, data);
        return;
      }
      faceTarget(entity, data.windowDest);
      if (data.ticks === 6) {
        let shattered = false;
        for (const dyOff of [0, 1, -1]) {
          const wp = { x: data.activeWindow.x, y: data.activeWindow.y + dyOff, z: data.activeWindow.z };
          const wb = safeBlock(dim, wp);
          if (wb && isWindowBlock(wb)) {
            runCmd(dim, `setblock ${wp.x} ${wp.y} ${wp.z} air destroy`);
            shattered = true;
          }
        }
        if (shattered) {
          playWorldSound(dim, "random.glass", data.activeWindow, { volume: 2.0, pitch: 0.85 });
        }
      }
      if (data.ticks >= 8 && data.ticks <= 24) {
        const sillY = Math.max(entity.location.y, data.activeWindow.y - 0.15);
        const midTarget =
          data.ticks < 16
            ? { x: data.activeWindow.x + 0.5, y: sillY, z: data.activeWindow.z + 0.5 }
            : data.windowDest;
        stepToward(entity, midTarget, 0.28, dim, true);
        if (data.ticks === 14) {
          playWorldSound(dim, "hollowstalker.climb_scrape", data.activeWindow, { volume: 1.2, pitch: 0.85 });
        }
      }
      if (data.ticks >= 28) {
        data.activeWindow = undefined;
        data.windowDest = undefined;
        data.windowCooldown = 36;
        resumeChase(entity, data);
      }
      break;
    }

    case STATE_CRAWLING: {
      if (dist <= 2.5 && isKillablePlayer(player)) {
        beginLethalKill(entity, data, player);
        return;
      }
      const bx = Math.floor(entity.location.x);
      const by = Math.floor(entity.location.y);
      const bz = Math.floor(entity.location.z);
      const underCeil = isSolid(safeBlock(dim, { x: bx, y: by + 1, z: bz }));
      const frontCeil = isSolid(safeBlock(dim, { x: bx + data.crawlDir.x, y: by + 1, z: bz + data.crawlDir.z }));
      if (underCeil || frontCeil) {
        data.crawlInside++;
        data.crawlOpen = 0;
      } else {
        data.crawlOpen++;
      }
      if (!underCeil && !frontCeil && (data.crawlInside >= 4 || data.crawlOpen >= 10 || dist < 2.3)) {
        applyState(entity, data, STATE_CRAWL_EMERGE);
        playWorldSound(dim, "hollowstalker.climb_scrape", entity.location, { volume: 1.3, pitch: 0.85 });
        return;
      }
      const nextTile = { x: bx + data.crawlDir.x + 0.5, y: entity.location.y, z: bz + data.crawlDir.z + 0.5 };
      stepToward(entity, nextTile, 0.24, dim);
      if (data.ticks % 12 === 0) {
        playWorldSound(dim, "hollowstalker.climb_scrape", entity.location, { volume: 1.0, pitch: 0.9 });
      }
      if (data.ticks > 240) applyState(entity, data, STATE_CRAWL_EMERGE);
      break;
    }

    case STATE_CRAWL_EMERGE: {
      faceTarget(entity, player.location);
      if (data.ticks <= 14) {
        stepToward(
          entity,
          { x: entity.location.x + data.crawlDir.x, y: entity.location.y, z: entity.location.z + data.crawlDir.z },
          0.08,
          dim
        );
      }
      if (data.ticks === 6 || data.ticks === 14 || data.ticks === 22) {
        playWorldSound(dim, "hollowstalker.climb_scrape", entity.location, { volume: 1.25, pitch: 0.85 });
      }
      if (data.ticks >= 28) resumeChase(entity, data);
      break;
    }

    case STATE_SQUEEZE: {
      if (dist <= 2.65 && isKillablePlayer(player)) {
        beginLethalKill(entity, data, player);
        return;
      }
      if (tryFindDoorOrTrapdoor(entity, data, player, dim, true)) return;
      if (tryStartCrawl(entity, data, player, dim)) return;
      const bx = Math.floor(entity.location.x);
      const by = Math.floor(entity.location.y);
      const bz = Math.floor(entity.location.z);
      const d = nearestCardinal(player.location.x - entity.location.x, player.location.z - entity.location.z);
      const left = { x: -d.z, z: d.x };
      const right = { x: d.z, z: -d.x };
      const lw = isSolid(safeBlock(dim, { x: bx + left.x, y: by, z: bz + left.z })) ||
                 isSolid(safeBlock(dim, { x: bx + left.x, y: by + 1, z: bz + left.z }));
      const rw = isSolid(safeBlock(dim, { x: bx + right.x, y: by, z: bz + right.z })) ||
                 isSolid(safeBlock(dim, { x: bx + right.x, y: by + 1, z: bz + right.z }));
      const lowCeil = isSolid(safeBlock(dim, { x: bx, y: by + 2, z: bz })) ||
                      isSolid(safeBlock(dim, { x: bx, y: by + 3, z: bz }));
      if (!(lw && rw) && !lowCeil && data.ticks >= 12) {
        resumeChase(entity, data);
        return;
      }
      if (data.ticks % 10 === 0) {
        playWorldSound(dim, "hollowstalker.climb_scrape", entity.location, { volume: 0.9, pitch: 0.92 });
      }
      if (data.ticks > 180) resumeChase(entity, data);
      break;
    }

    case STATE_CLIMBING_LADDER: {
      const bx = Math.floor(entity.location.x);
      const by = Math.floor(entity.location.y);
      const bz = Math.floor(entity.location.z);
      let near = false;
      for (let dx = -1; dx <= 1; dx++) {
        for (let dz = -1; dz <= 1; dz++) {
          if (isLadderBlock(safeBlock(dim, { x: bx + dx, y: by, z: bz + dz })) ||
              isLadderBlock(safeBlock(dim, { x: bx + dx, y: by + 1, z: bz + dz }))) {
            near = true;
            break;
          }
        }
      }
      if (!near || Math.abs(dy) < 0.7 || data.ticks > 120) {
        resumeChase(entity, data);
        return;
      }
      try {
        entity.teleport(
          { x: entity.location.x, y: entity.location.y + (dy > 0 ? 0.24 : -0.22), z: entity.location.z },
          { facingLocation: player.location, checkForBlocks: false }
        );
      } catch {}
      break;
    }

    case STATE_CLIMBING_BLOCKS:
    case STATE_WALL_WALK: {
      if (dist <= 2.85 && isKillablePlayer(player)) {
        beginLethalKill(entity, data, player);
        return;
      }
      const bx = Math.floor(entity.location.x);
      const by = Math.floor(entity.location.y);
      const bz = Math.floor(entity.location.z);
      const w0 = { x: bx + data.climbDir.x, y: by, z: bz + data.climbDir.z };
      const w1 = { x: w0.x, y: by + 1, z: w0.z };
      const hasWall = isSolid(safeBlock(dim, w0)) || isSolid(safeBlock(dim, w1));
      if (!hasWall || (st === STATE_CLIMBING_BLOCKS && dy <= 0.35) || data.ticks > 120) {
        // Step cleanly onto top ledge!
        try {
          entity.teleport(
            { x: entity.location.x + data.climbDir.x * 0.85, y: entity.location.y + 0.5, z: entity.location.z + data.climbDir.z * 0.85 },
            { facingLocation: player.location, checkForBlocks: false }
          );
        } catch {}
        resumeChase(entity, data);
        return;
      }
      let sideX = 0;
      let sideZ = 0;
      if (st === STATE_WALL_WALK) {
        const tx = -data.climbDir.z;
        const tz = data.climbDir.x;
        const toP = vecSub(player.location, entity.location);
        const dot = toP.x * tx + toP.z * tz;
        if (Math.abs(dot) > 0.6) {
          const sgn = dot >= 0 ? 1 : -1;
          sideX = tx * sgn * 0.2;
          sideZ = tz * sgn * 0.2;
        }
      }
      const vy = dy > -0.2 ? 0.24 : 0.0;
      try {
        entity.teleport(
          { x: entity.location.x + sideX, y: entity.location.y + vy, z: entity.location.z + sideZ },
          { facingLocation: { x: w0.x + 0.5, y: by + 1, z: w0.z + 0.5 }, checkForBlocks: false }
        );
      } catch {}
      if (data.ticks % 8 === 0) {
        playWorldSound(dim, "hollowstalker.climb_scrape", entity.location, { volume: 1.2, pitch: 0.85 });
      }
      break;
    }

    case STATE_WATER_SPRINT: {
      if (dist <= 2.9 && isKillablePlayer(player)) {
        beginLethalKill(entity, data, player);
        return;
      }
      if (!touchingOrOverWater(entity, dim)) {
        resumeChase(entity, data);
        return;
      }
      const surfY = findWaterSurfaceY(dim, entity.location);
      const playerBelow = player.isInWater && player.location.y < surfY - 1.15;
      if (playerBelow && horizDist < 8.0) {
        applyState(entity, data, STATE_WATER_REACH);
        playWorldSound(dim, "random.splash", entity.location, { volume: 1.6, pitch: 0.7 });
        return;
      }
      const cur = entity.location;
      const toP = vecNorm({ x: player.location.x - cur.x, y: 0, z: player.location.z - cur.z });
      let ny = surfY;
      const shore = safeBlock(dim, { x: cur.x + toP.x * 1.1, y: surfY + 0.1, z: cur.z + toP.z * 1.1 });
      const shoreUp = safeBlock(dim, { x: cur.x + toP.x * 1.1, y: surfY + 1.1, z: cur.z + toP.z * 1.1 });
      if (isSolid(shore) && !isSolid(shoreUp)) ny = surfY + 1.0;
      try {
        entity.teleport(
          { x: cur.x + toP.x * 0.43, y: ny, z: cur.z + toP.z * 0.43 },
          { facingLocation: player.location, checkForBlocks: false }
        );
      } catch {}
      if (data.ticks % 4 === 0) {
        spawnParticleSafe(dim, "minecraft:water_splash_particle", { x: cur.x, y: surfY + 0.1, z: cur.z });
      }
      break;
    }

    case STATE_WATER_REACH: {
      if (dist <= 3.1 && isKillablePlayer(player)) {
        beginLethalKill(entity, data, player);
        return;
      }
      const surfY = findWaterSurfaceY(dim, entity.location);
      try {
        entity.teleport(
          { x: entity.location.x, y: surfY, z: entity.location.z },
          { facingLocation: player.location, checkForBlocks: false }
        );
      } catch {}
      if (data.ticks === 7) {
        playWorldSound(dim, "random.splash", entity.location, { volume: 1.8, pitch: 0.65 });
      }
      if (data.ticks >= 16) {
        applyState(entity, data, STATE_SWIM_CHASE);
      }
      break;
    }

    case STATE_SWIM_CHASE: {
      if (dist <= 2.95 && isKillablePlayer(player)) {
        beginLethalKill(entity, data, player);
        return;
      }
      if (!player.isInWater && !entity.isInWater) {
        resumeChase(entity, data);
        return;
      }
      stepToward(entity, { x: player.location.x, y: player.location.y + 0.35, z: player.location.z }, 0.42, dim, true);
      if (data.ticks % 3 === 0) {
        spawnParticleSafe(dim, "minecraft:bubble_particle", { x: entity.location.x, y: entity.location.y + 0.6, z: entity.location.z });
      }
      break;
    }

    case STATE_ATTACKING:
    case STATE_DECAPITATE_KILL: {
      faceTarget(entity, player.location);
      if (data.ticks >= 48) resumeChase(entity, data);
      break;
    }
  }
}

export function tickAllStalkers() {
  try {
    const overworld = world.getDimension("minecraft:overworld");
    const list = overworld.getEntities({ type: "hollowstalker:hollow_stalker" });
    for (const s of list) {
      try {
        tickSingleStalker(s);
      } catch {
        // isolate per-entity errors so server loop never dies
      }
    }
    return list;
  } catch {
    return [];
  }
}
