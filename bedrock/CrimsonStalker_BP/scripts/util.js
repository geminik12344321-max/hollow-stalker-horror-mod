// scripts_src/util.js
// Safe Bedrock Script API helpers (@minecraft/server 1.15.0)
import { BlockPermutation, GameMode } from "@minecraft/server";

export const PASSABLE_IDS = new Set([
  "minecraft:air",
  "minecraft:short_grass",
  "minecraft:tall_grass",
  "minecraft:tallgrass",
  "minecraft:fern",
  "minecraft:large_fern",
  "minecraft:double_plant",
  "minecraft:deadbush",
  "minecraft:dandelion",
  "minecraft:poppy",
  "minecraft:blue_orchid",
  "minecraft:allium",
  "minecraft:azure_bluet",
  "minecraft:red_tulip",
  "minecraft:orange_tulip",
  "minecraft:white_tulip",
  "minecraft:pink_tulip",
  "minecraft:oxeye_daisy",
  "minecraft:cornflower",
  "minecraft:lily_of_the_valley",
  "minecraft:sunflower",
  "minecraft:lilac",
  "minecraft:rose_bush",
  "minecraft:peony",
  "minecraft:web",
  "minecraft:cobweb",
  "minecraft:torch",
  "minecraft:soul_torch",
  "minecraft:redstone_torch",
  "minecraft:lantern",
  "minecraft:soul_lantern",
  "minecraft:chain",
  "minecraft:ladder",
  "minecraft:vine",
  "minecraft:snow_layer",
  "minecraft:carpet",
  "minecraft:wooden_pressure_plate",
  "minecraft:stone_pressure_plate",
  "minecraft:fire",
  "minecraft:soul_fire",
  "minecraft:sweet_berry_bush",
  "minecraft:wither_rose",
  "hollowstalker:blood_splatter",
  "hollowstalker:blood_trail",
  "hollowstalker:blood_pool",
]);

export function vecLenSq(a) {
  return a.x * a.x + a.y * a.y + a.z * a.z;
}

export function vecHorizDist(a, b) {
  return Math.hypot(a.x - b.x, a.z - b.z);
}

export function vecDist(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
}

export function vecNorm(v) {
  const l = Math.hypot(v.x, v.y, v.z);
  if (l < 1e-5) return { x: 0, y: 0, z: 0 };
  return { x: v.x / l, y: v.y / l, z: v.z / l };
}

export function vecSub(a, b) {
  return { x: a.x - b.x, y: a.y - b.y, z: a.z - b.z };
}

export function vecAdd(a, b) {
  return { x: a.x + b.x, y: a.y + b.y, z: a.z + b.z };
}

export function vecScale(v, s) {
  return { x: v.x * s, y: v.y * s, z: v.z * s };
}

export function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

export function randInt(lo, hi) {
  return lo + Math.floor(Math.random() * (hi - lo + 1));
}

export function randFloat(lo, hi) {
  return lo + Math.random() * (hi - lo);
}

export function faceYaw(from, to) {
  const dx = to.x - from.x;
  const dz = to.z - from.z;
  return (Math.atan2(dz, dx) * 180) / Math.PI - 90;
}

export function safeBlock(dim, loc) {
  try {
    return dim.getBlock({
      x: Math.floor(loc.x),
      y: Math.floor(loc.y),
      z: Math.floor(loc.z),
    });
  } catch {
    return undefined;
  }
}

export function safeTypeId(block) {
  if (!block) return "";
  try {
    return block.typeId || "";
  } catch {
    return "";
  }
}

export function isWaterBlock(block) {
  if (!block) return false;
  try {
    if (block.isLiquid && (block.typeId === "minecraft:water" || block.typeId === "minecraft:flowing_water")) {
      return true;
    }
    return block.typeId === "minecraft:water" || block.typeId === "minecraft:flowing_water";
  } catch {
    return false;
  }
}

export function isLogBlock(block) {
  const id = safeTypeId(block);
  if (!id) return false;
  return (
    id.endsWith("_log") ||
    id === "minecraft:log" ||
    id === "minecraft:log2" ||
    id.endsWith("_wood") ||
    id.endsWith("_stem")
  );
}

export function isDoorBlock(block) {
  const id = safeTypeId(block);
  if (!id) return false;
  return id.includes("_door") && !id.includes("trapdoor");
}

export function isWoodenDoor(block) {
  const id = safeTypeId(block);
  return isDoorBlock(block) && id !== "minecraft:iron_door";
}

export function isTrapdoorBlock(block) {
  return safeTypeId(block).includes("trapdoor");
}

export function isWoodenTrapdoor(block) {
  const id = safeTypeId(block);
  return isTrapdoorBlock(block) && id !== "minecraft:iron_trapdoor";
}

export function isBedBlock(block) {
  const id = safeTypeId(block);
  return id === "minecraft:bed" || id.endsWith("_bed");
}

export function isFenceGateBlock(block) {
  return safeTypeId(block).includes("fence_gate");
}

export function isStairOrSlab(block) {
  const id = safeTypeId(block);
  return id.includes("_stairs") || id.includes("_slab");
}

export function isLadderBlock(block) {
  const id = safeTypeId(block);
  return id === "minecraft:ladder" || id === "minecraft:vine" || id === "minecraft:scaffolding";
}

export function isWindowBlock(block) {
  const id = safeTypeId(block);
  if (!id) return false;
  return (
    id === "minecraft:glass" ||
    id === "minecraft:glass_pane" ||
    id === "minecraft:tinted_glass" ||
    id.includes("stained_glass")
  );
}

export function isAnyWindowOrBars(block) {
  return isWindowBlock(block) || safeTypeId(block) === "minecraft:iron_bars";
}

export function isDoorOpen(block) {
  if (!block) return false;
  try {
    return Boolean(block.permutation.getState("open_bit"));
  } catch {
    return false;
  }
}

export function isDoorUpper(block) {
  if (!block) return false;
  try {
    return Boolean(block.permutation.getState("upper_block_bit"));
  } catch {
    return false;
  }
}

export function getDoorLowerPos(dim, pos) {
  const b = safeBlock(dim, pos);
  if (!b || !isDoorBlock(b)) return undefined;
  if (isDoorUpper(b)) {
    return { x: Math.floor(pos.x), y: Math.floor(pos.y) - 1, z: Math.floor(pos.z) };
  }
  return { x: Math.floor(pos.x), y: Math.floor(pos.y), z: Math.floor(pos.z) };
}

export function isSolid(block) {
  if (!block) return false;
  try {
    if (block.isAir || block.isLiquid) return false;
    const id = block.typeId;
    if (PASSABLE_IDS.has(id)) return false;
    if (id.includes("door") || id.includes("glass_pane") || id.includes("trapdoor")) return false;
    if (id.includes("fence_gate") && isDoorOpen(block)) return false;
    if (id.includes("carpet") || id.includes("pressure_plate") || id.includes("banner") || id.includes("sign") || id.includes("button") || id.includes("lever")) return false;
    if (id.includes("sapling") || id.includes("flower") || id.includes("mushroom") || id.includes("rail")) return false;
    return true;
  } catch {
    return false;
  }
}

export function isSolidOrClosedPane(block) {
  if (!block) return false;
  if (isSolid(block)) return true;
  const id = safeTypeId(block);
  if (id.includes("glass_pane")) return true;
  return false;
}

export function isHazard(typeId, perm) {
  if (!typeId) return false;
  if (
    typeId === "minecraft:cactus" ||
    typeId === "minecraft:magma" ||
    typeId === "minecraft:magma_block" ||
    typeId === "minecraft:fire" ||
    typeId === "minecraft:soul_fire" ||
    typeId === "minecraft:lava" ||
    typeId === "minecraft:flowing_lava" ||
    typeId === "minecraft:sweet_berry_bush" ||
    typeId === "minecraft:wither_rose"
  ) {
    return true;
  }
  if (typeId === "minecraft:campfire" || typeId === "minecraft:soul_campfire") {
    try {
      const ext = perm ? perm.getState("extinguished") : false;
      return !ext;
    } catch {
      return true;
    }
  }
  return false;
}

export function isHazardBlock(block) {
  if (!block) return false;
  try {
    return isHazard(block.typeId, block.permutation);
  } catch {
    return false;
  }
}

export function isHazardAt(dim, pos) {
  const b0 = safeBlock(dim, pos);
  const bDown = safeBlock(dim, { x: pos.x, y: pos.y - 1, z: pos.z });
  const bUp = safeBlock(dim, { x: pos.x, y: pos.y + 1, z: pos.z });
  return isHazardBlock(b0) || isHazardBlock(bDown) || isHazardBlock(bUp);
}

export function isStandable(dim, pos) {
  const bx = Math.floor(pos.x);
  const by = Math.floor(pos.y);
  const bz = Math.floor(pos.z);
  const below = safeBlock(dim, { x: bx, y: by - 1, z: bz });
  const feet = safeBlock(dim, { x: bx, y: by, z: bz });
  const head = safeBlock(dim, { x: bx, y: by + 1, z: bz });
  if (!below || !feet || !head) return false;
  if (!isSolid(below)) return false;
  if (below.isLiquid || feet.isLiquid || head.isLiquid) return false;
  if (isHazardBlock(below) || isHazardBlock(feet) || isHazardBlock(head)) return false;
  return !isSolid(feet) && !isSolid(head);
}

export function getSurfaceY(dim, x, z, hintY = 120) {
  const bx = Math.floor(x);
  const bz = Math.floor(z);
  try {
    const top = dim.getTopmostBlock({ x: bx, z: bz }, Math.min(319, Math.floor(hintY) + 40));
    if (top) return top.location.y + 1;
  } catch {
    // fallback downward scan
  }
  const startY = clamp(Math.floor(hintY) + 32, -55, 310);
  const endY = Math.max(-60, startY - 96);
  for (let y = startY; y >= endY; y--) {
    const b = safeBlock(dim, { x: bx, y, z: bz });
    if (!b) return undefined;
    const id = safeTypeId(b);
    if (!b.isAir && !id.includes("leaves") && !PASSABLE_IDS.has(id)) {
      return y + 1;
    }
  }
  return undefined;
}

export function findSafeStand(dim, x, approxY, z) {
  const bx = Math.floor(x);
  const bz = Math.floor(z);
  const ay = Math.floor(approxY);
  if (!safeBlock(dim, { x: bx, y: ay, z: bz })) return undefined;
  for (let dy = -6; dy <= 8; dy++) {
    const p = { x: bx, y: ay + dy, z: bz };
    if (isStandable(dim, p)) return p;
  }
  const sy = getSurfaceY(dim, bx, bz, ay);
  if (sy !== undefined) {
    const sp = { x: bx, y: sy, z: bz };
    if (isStandable(dim, sp)) return sp;
  }
  return undefined;
}

export function place(dim, loc, id, states = undefined, fallbackId = undefined) {
  const b = safeBlock(dim, loc);
  if (!b) return false;
  try {
    const perm = states ? BlockPermutation.resolve(id, states) : BlockPermutation.resolve(id);
    b.setPermutation(perm);
    return true;
  } catch {
    try {
      const perm = BlockPermutation.resolve(id);
      b.setPermutation(perm);
      return true;
    } catch {
      if (fallbackId) {
        try {
          b.setPermutation(BlockPermutation.resolve(fallbackId));
          return true;
        } catch {
          try {
            b.setType(fallbackId);
            return true;
          } catch {
            return false;
          }
        }
      }
      try {
        b.setType(id);
        return true;
      } catch {
        return false;
      }
    }
  }
}

export function runCmd(target, cmd) {
  try {
    target.runCommand(cmd);
    return true;
  } catch {
    try {
      target.runCommandAsync(cmd);
      return true;
    } catch {
      return false;
    }
  }
}

export function spawnParticleSafe(dim, id, loc) {
  try {
    dim.spawnParticle(id, loc);
  } catch {
    // ignore missing particle / unloaded chunk
  }
}

export function playSoundSafe(target, id, opts = undefined) {
  try {
    target.playSound(id, opts);
  } catch {
    // ignore
  }
}

export function playWorldSound(dim, id, loc, opts = undefined) {
  try {
    dim.playSound(id, loc, opts);
  } catch {
    // ignore
  }
}

export function isCreativeOrSpectator(player) {
  try {
    const gm = player.getGameMode();
    return gm === GameMode.creative || gm === GameMode.spectator;
  } catch {
    try {
      return player.matches({ gameMode: GameMode.creative }) || player.matches({ gameMode: GameMode.spectator });
    } catch {
      return false;
    }
  }
}

export function isKillablePlayer(player) {
  if (!player) return false;
  try {
    if (!player.isValid()) return false;
    return !isCreativeOrSpectator(player);
  } catch {
    return false;
  }
}

export function gazeAt(player, targetPos, maxDotCos) {
  try {
    const head = player.getHeadLocation();
    const look = vecNorm(player.getViewDirection());
    const toT = vecSub(targetPos, head);
    const dist = Math.hypot(toT.x, toT.y, toT.z);
    if (dist < 0.05) return true;
    const dir = { x: toT.x / dist, y: toT.y / dist, z: toT.z / dist };
    const dot = look.x * dir.x + look.y * dir.y + look.z * dir.z;
    if (dot <= maxDotCos) return false;

    const hit = player.dimension.getBlockFromRay(head, dir, {
      maxDistance: Math.max(1, dist - 0.8),
      includeLiquidBlocks: false,
      includePassableBlocks: false,
    });
    if (!hit || !hit.block) return true;
    const id = safeTypeId(hit.block);
    // Allow gaze through glass panes/windows/doors
    if (id.includes("glass") || id.includes("leaves") || id.includes("web")) return true;
    const hLoc = hit.block.location;
    const hd = vecDist(head, { x: hLoc.x + 0.5, y: hLoc.y + 0.5, z: hLoc.z + 0.5 });
    return hd >= dist - 1.1;
  } catch {
    return false;
  }
}

export function isNightTime(worldObj) {
  try {
    const t = worldObj.getTimeOfDay() % 24000;
    return t >= 13000 && t <= 23000;
  } catch {
    return false;
  }
}

export function isMorningTime(worldObj) {
  try {
    const t = worldObj.getTimeOfDay() % 24000;
    return t < 6000 || t >= 23000;
  } catch {
    return false;
  }
}

export function nearestCardinal(dx, dz) {
  if (Math.abs(dx) >= Math.abs(dz)) {
    return dx >= 0 ? { x: 1, z: 0 } : { x: -1, z: 0 };
  }
  return dz >= 0 ? { x: 0, z: 1 } : { x: 0, z: -1 };
}
