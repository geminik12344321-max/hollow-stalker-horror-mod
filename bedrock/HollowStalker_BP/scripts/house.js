// scripts_src/house.js
// Generates ONE unique abandoned, ransacked 2-story bloody house (~35 blocks from spawn)
// with shattered glass windows, floor blood trails, trapdoor-closed cellar packed with cobwebs
// and holes, and EXACTLY ONE chest on the 2nd floor holding hollowstalker:iseeyou_book.
import { ItemStack, world } from "@minecraft/server";
import { getSurfaceY, place, safeBlock, isSolid, randInt } from "./util.js";

const PROP_HOUSE = "hs_house";
export const PROP_BOOK_DONE = "hs_book_done";

const OPS_PER_TICK = 250;
let buildQueue = [];
let pendingOrigin = undefined;
let buildDimId = "minecraft:overworld";
let chestToFill = undefined;
let pausedTicks = 0;

function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function getHouseOrigin() {
  try {
    const raw = world.getDynamicProperty(PROP_HOUSE);
    if (typeof raw === "string" && raw.length > 2) {
      return JSON.parse(raw);
    }
  } catch {
    // ignore
  }
  return undefined;
}

export function isHouseSpawned() {
  return getHouseOrigin() !== undefined;
}

export function isBookEventDone() {
  try {
    return world.getDynamicProperty(PROP_BOOK_DONE) === true;
  } catch {
    return false;
  }
}

export function markBookEventDone() {
  try {
    world.setDynamicProperty(PROP_BOOK_DONE, true);
  } catch {
    // ignore
  }
}

function randStone(rng) {
  const r = rng();
  if (r < 0.38) return { id: "minecraft:mossy_cobblestone", fb: "minecraft:cobblestone" };
  if (r < 0.72) return { id: "minecraft:cobblestone", fb: "minecraft:cobblestone" };
  if (r < 0.88) return { id: "minecraft:cracked_stone_bricks", fb: "minecraft:cobblestone" };
  return { id: "minecraft:mossy_stone_bricks", fb: "minecraft:cobblestone" };
}

function randPlank(rng) {
  const r = rng();
  if (r < 0.55) return { id: "minecraft:spruce_planks", fb: "minecraft:planks" };
  if (r < 0.85) return { id: "minecraft:dark_oak_planks", fb: "minecraft:planks" };
  return { id: "minecraft:oak_planks", fb: "minecraft:planks" };
}

function pickBloodBlock(rng, heavy) {
  if (heavy) return "hollowstalker:blood_pool";
  const r = rng();
  if (r < 0.4) return "hollowstalker:blood_trail";
  if (r < 0.78) return "hollowstalker:blood_splatter";
  return "hollowstalker:blood_pool";
}

function queueHouseOps(origin, seed) {
  const rng = mulberry32(seed);
  const ops = [];
  const ox = origin.x;
  const oy = origin.y;
  const oz = origin.z;
  const W = 12;
  const D = 10;

  const q = (dx, dy, dz, id, states = undefined, fb = undefined) => {
    ops.push({ x: ox + dx, y: oy + dy, z: oz + dz, id, states, fb });
  };

  // Bedrock stair weirdo_direction: 0=east, 1=west, 2=south, 3=north
  const DIR_SOUTH = 2;
  const DIR_NORTH = 3;

  // 0. Clear interior/above footprint & lay weathered yard + foundation pillars
  for (let x = -3; x <= W + 3; x++) {
    for (let z = -3; z <= D + 3; z++) {
      if (!(x >= 0 && x <= W && z >= 0 && z <= D)) {
        for (let y = -1; y >= -7; y--) {
          ops.push({
            x: ox + x,
            y: oy + y,
            z: oz + z,
            id: rng() < 0.5 ? "minecraft:dirt" : "minecraft:cobblestone",
            onlyIfNotSolid: true,
          });
        }
        // Creepy dead yard ground
        if (rng() < 0.72) {
          const r = rng();
          const yardId = r < 0.45 ? "minecraft:coarse_dirt" : r < 0.75 ? "minecraft:podzol" : "minecraft:mossy_cobblestone";
          ops.push({ x: ox + x, y: oy - 1, z: oz + z, id: yardId, fb: "minecraft:dirt", onlyIfSolid: true });
        }
      }
      for (let y = 0; y <= 16; y++) {
        q(x, y, z, "minecraft:air");
      }
    }
  }

  // 1. CELLAR (y = -5 .. -1) — dense cobwebs, holes in floor & walls, chains, bones, blood pools (NO CHEST!)
  for (let x = 0; x <= W; x++) {
    for (let z = 0; z <= D; z++) {
      const isWall = x === 0 || x === W || z === 0 || z === D;
      q(x, -7, z, "minecraft:deepslate", undefined, "minecraft:cobblestone");
      const subSt = randStone(rng);
      q(x, -6, z, subSt.id, undefined, subSt.fb);

      if (isWall) {
        const ws = randStone(rng);
        q(x, -5, z, ws.id, undefined, ws.fb);
      } else {
        const isFloorHole = !(x >= 2 && x <= 4 && z >= 2 && z <= 4) && rng() < 0.22;
        if (isFloorHole) {
          q(x, -5, z, "minecraft:air");
          if (rng() < 0.55) q(x, -6, z, "minecraft:air");
        } else {
          const fs = randStone(rng);
          q(x, -5, z, fs.id, undefined, fs.fb);
        }
      }

      for (let y = -4; y <= -1; y++) {
        if (isWall) {
          const wallHole =
            y >= -3 && y <= -2 && !((x === 0 || x === W) && (z === 0 || z === D)) && rng() < 0.19;
          if (wallHole) {
            q(x, y, z, "minecraft:air");
            const dx = x === 0 ? -1 : x === W ? 1 : 0;
            const dz = z === 0 ? -1 : z === D ? 1 : 0;
            q(x + dx, y, z + dz, "minecraft:air");
            q(x + dx * 2, y, z + dz * 2, "minecraft:coarse_dirt", undefined, "minecraft:dirt");
          } else {
            const ws = randStone(rng);
            q(x, y, z, ws.id, undefined, ws.fb);
          }
        } else {
          q(x, y, z, "minecraft:air");
        }
      }
    }
  }

  // Dense cobwebs throughout cellar
  for (let x = 1; x <= W - 1; x++) {
    for (let z = 1; z <= D - 1; z++) {
      if (x >= 2 && x <= 3 && z >= 2 && z <= 3) continue; // ladder shaft clear
      for (let y = -4; y <= -1; y++) {
        const nearEdge = x === 1 || x === W - 1 || z === 1 || z === D - 1 || y === -1;
        if (rng() < (nearEdge ? 0.44 : 0.14)) {
          q(x, y, z, "minecraft:web", undefined, "minecraft:cobweb");
        }
      }
    }
  }

  // Chains, bone piles, skull & blood pools in cellar
  for (const [cx, cz] of [
    [6, 3],
    [9, 7],
    [5, 8],
    [10, 2],
  ]) {
    q(cx, -1, cz, "minecraft:chain", undefined, "minecraft:iron_bars");
    q(cx, -2, cz, "minecraft:chain", undefined, "minecraft:iron_bars");
  }
  q(9, -4, 8, "minecraft:bone_block");
  q(10, -4, 8, "minecraft:skeleton_skull", undefined, "minecraft:skull");
  q(8, -4, 2, "minecraft:bone_block");
  for (let x = 2; x <= W - 2; x++) {
    for (let z = 2; z <= D - 2; z++) {
      if (rng() < 0.22) {
        ops.push({ x: ox + x, y: oy - 4, z: oz + z, id: pickBloodBlock(rng, true), onlyIfAirAboveSolid: true });
      }
    }
  }

  // 2. GROUND FLOOR SLAB (y = 0) with 2x2 closed spruce trapdoors + holes
  for (let x = 0; x <= W; x++) {
    for (let z = 0; z <= D; z++) {
      const isWall = x === 0 || x === W || z === 0 || z === D;
      if (isWall) {
        const ws = randStone(rng);
        q(x, 0, z, ws.id, undefined, ws.fb);
      } else if ((x === 2 || x === 3) && (z === 2 || z === 3)) {
        const tdDir = x === 2 ? 0 : 1; // east / west facing
        q(x, 0, z, "minecraft:spruce_trapdoor", { direction: tdDir, open_bit: false, upside_down_bit: true }, "minecraft:trapdoor");
      } else {
        const isFrontPath = (x >= 5 && x <= 7 && z <= 5) || (x >= 3 && x <= 6 && z >= 2 && z <= 4);
        if (!isFrontPath && rng() < 0.13) {
          q(x, 0, z, "minecraft:air");
        } else {
          const pl = randPlank(rng);
          q(x, 0, z, pl.id, undefined, pl.fb);
        }
      }
    }
  }

  // Ladder down into cellar (facing east = 5 in Bedrock facing_direction)
  for (let y = -4; y <= -1; y++) {
    q(1, y, 2, "minecraft:mossy_cobblestone", undefined, "minecraft:cobblestone");
    q(2, y, 2, "minecraft:ladder", { facing_direction: 5 });
  }
  q(2, -5, 2, "minecraft:cobblestone");

  // 3. STORY WALLS (1st floor y=1..4, 2nd floor y=6..9)
  const buildStoryWalls = (yStart, yEnd, hasFrontDoor) => {
    for (let y = yStart; y <= yEnd; y++) {
      for (let x = 0; x <= W; x++) {
        for (let z = 0; z <= D; z++) {
          const isWall = x === 0 || x === W || z === 0 || z === D;
          if (!isWall) continue;
          const isCorner = (x === 0 || x === W) && (z === 0 || z === D);
          if (hasFrontDoor && z === 0 && x === 6 && (y === yStart || y === yStart + 1)) continue;
          if (isCorner) {
            q(x, y, z, "minecraft:dark_oak_log", { pillar_axis: "y" }, "minecraft:log2");
            continue;
          }
          const isWinH = y === yStart + 1 || y === yStart + 2;
          const isWinSlot =
            isWinH &&
            (((z === 0 || z === D) && (x === 2 || x === 3 || x === 9 || x === 10)) ||
              ((x === 0 || x === W) && (z === 3 || z === 4 || z === 7)));
          if (isWinSlot) {
            if (rng() < 0.52) q(x, y, z, "minecraft:glass_pane");
            else q(x, y, z, "minecraft:air");
            continue;
          }
          if (y >= yStart + 1 && rng() < 0.08) {
            q(x, y, z, "minecraft:air");
          } else if (y === yStart && hasFrontDoor) {
            const ws = randStone(rng);
            q(x, y, z, ws.id, undefined, ws.fb);
          } else {
            const pl = randPlank(rng);
            q(x, y, z, pl.id, undefined, pl.fb);
          }
        }
      }
    }
  };
  buildStoryWalls(1, 4, true);
  buildStoryWalls(6, 9, false);

  // Porch steps & ajar dark oak front door at (6, 1, 0)
  q(6, 0, -1, "minecraft:cobblestone_stairs", { weirdo_direction: DIR_SOUTH, upside_down_bit: false });
  q(6, 1, 0, "minecraft:dark_oak_door", { direction: 1, open_bit: true, upper_block_bit: false }, "minecraft:wooden_door");
  q(6, 2, 0, "minecraft:dark_oak_door", { direction: 1, open_bit: true, upper_block_bit: true }, "minecraft:wooden_door");

  // 4. SECOND FLOOR SLAB (y = 5) + stairwell + broken spruce stairs
  for (let x = 0; x <= W; x++) {
    for (let z = 0; z <= D; z++) {
      const isWall = x === 0 || x === W || z === 0 || z === D;
      if (isWall) {
        q(x, 5, z, "minecraft:spruce_log", { pillar_axis: "y" }, "minecraft:log");
      } else if (x >= 9 && x <= 11 && z >= 4 && z <= 8) {
        q(x, 5, z, "minecraft:air");
      } else if (rng() < 0.16) {
        q(x, 5, z, "minecraft:air");
      } else {
        const pl = randPlank(rng);
        q(x, 5, z, pl.id, undefined, pl.fb);
      }
    }
  }
  for (let step = 0; step < 5; step++) {
    const sy = 1 + step;
    const sz = 4 + step;
    q(11, sy, sz, "minecraft:spruce_stairs", { weirdo_direction: DIR_SOUTH, upside_down_bit: false }, "minecraft:oak_stairs");
    if (step !== 2) {
      q(10, sy, sz, "minecraft:spruce_stairs", { weirdo_direction: DIR_SOUTH, upside_down_bit: false }, "minecraft:oak_stairs");
    }
  }

  // 5. PITCHED RUINED ROOF (y = 10..15)
  for (let layer = 0; layer <= 5; layer++) {
    const ry = 10 + layer;
    const zFront = -1 + layer;
    const zBack = D + 1 - layer;
    for (let x = -1; x <= W + 1; x++) {
      const holeFront = (x >= 3 && x <= 5 && layer >= 2 && layer <= 4) || (x >= 9 && x <= 10 && layer === 3);
      const holeBack = x >= 7 && x <= 9 && layer >= 1 && layer <= 3;
      if (zFront < zBack) {
        if (!holeFront) {
          const isMossy = rng() < 0.25;
          q(
            x,
            ry,
            zFront,
            isMossy ? "minecraft:mossy_cobblestone_stairs" : "minecraft:dark_oak_stairs",
            { weirdo_direction: DIR_SOUTH, upside_down_bit: false },
            isMossy ? "minecraft:cobblestone_stairs" : "minecraft:oak_stairs"
          );
        }
        if (!holeBack) {
          const isMossy = rng() < 0.25;
          q(
            x,
            ry,
            zBack,
            isMossy ? "minecraft:mossy_cobblestone_stairs" : "minecraft:dark_oak_stairs",
            { weirdo_direction: DIR_NORTH, upside_down_bit: false },
            isMossy ? "minecraft:cobblestone_stairs" : "minecraft:oak_stairs"
          );
        }
        if (x === 0 || x === W) {
          for (let gz = zFront + 1; gz < zBack; gz++) {
            if (rng() > 0.14) {
              const pl = randPlank(rng);
              q(x, ry, gz, pl.id, undefined, pl.fb);
            }
          }
        }
      } else if (zFront === zBack && !(x >= 4 && x <= 5)) {
        q(x, ry, zFront, "minecraft:dark_oak_slab", undefined, "minecraft:wooden_slab");
      }
    }
  }

  // Ruined stone chimney
  for (let y = 0; y <= 14; y++) {
    const cs = randStone(rng);
    q(0, y, 7, cs.id, undefined, cs.fb);
    if (y <= 12) {
      const cs2 = randStone(rng);
      q(0, y, 8, cs2.id, undefined, cs2.fb);
    }
  }

  // 6. RANSACKED FLOOR 1 (blood trail, broken furniture — NO CHEST!)
  const bloodPath1 = [
    [6, 1], [6, 2], [5, 2], [5, 3], [4, 3], [4, 2], [3, 4],
    [7, 4], [8, 5], [9, 4], [6, 6], [5, 7], [3, 7], [2, 6], [8, 8],
  ];
  for (const [bx, bz] of bloodPath1) {
    ops.push({ x: ox + bx, y: oy + 1, z: oz + bz, id: pickBloodBlock(rng, bx === 4 && bz === 3), onlyIfAirAboveSolid: true });
  }
  q(1, 1, 7, "minecraft:campfire", { extinguished: true });
  q(2, 1, 9, "minecraft:bookshelf");
  q(3, 1, 9, "minecraft:bookshelf");
  q(2, 2, 9, "minecraft:bookshelf");
  q(4, 1, 8, "minecraft:oak_fence", undefined, "minecraft:fence");
  q(5, 1, 8, "minecraft:spruce_stairs", { weirdo_direction: DIR_NORTH, upside_down_bit: true }, "minecraft:oak_stairs");
  q(10, 1, 2, "minecraft:crafting_table");
  q(9, 1, 1, "minecraft:barrel");

  for (let i = 0; i < 14; i++) {
    ops.push({
      x: ox + 1 + Math.floor(rng() * (W - 1)),
      y: oy + 3 + Math.floor(rng() * 2),
      z: oz + 1 + Math.floor(rng() * (D - 1)),
      id: "minecraft:web",
      fb: "minecraft:cobweb",
      onlyIfAir: true,
    });
  }

  // 7. FLOOR 2: bed, soul lantern, blood, attic cobwebs, AND THE ONLY CHEST AT (1, 6, 2)!
  q(2, 5, 8, "minecraft:spruce_planks", undefined, "minecraft:planks");
  q(2, 5, 9, "minecraft:spruce_planks", undefined, "minecraft:planks");
  q(2, 6, 8, "minecraft:bed", { direction: 0, head_piece_bit: false, occupied_bit: false });
  q(2, 6, 9, "minecraft:bed", { direction: 0, head_piece_bit: true, occupied_bit: false });
  q(6, 9, 5, "minecraft:soul_lantern", { hanging: true }, "minecraft:lantern");

  // Single chest support & chest
  q(1, 5, 2, "minecraft:spruce_planks", undefined, "minecraft:planks");
  q(1, 6, 2, "minecraft:chest", { "minecraft:cardinal_direction": "east" }, "minecraft:chest");
  chestToFill = { x: ox + 1, y: oy + 6, z: oz + 2 };

  for (let x = 1; x <= W - 1; x++) {
    for (let z = 1; z <= D - 1; z++) {
      if (x === 1 && z === 2) continue;
      if (rng() < 0.18) {
        ops.push({ x: ox + x, y: oy + 6, z: oz + z, id: pickBloodBlock(rng, rng() < 0.35), onlyIfAirAboveSolid: true });
      }
      if (rng() < 0.28) {
        ops.push({ x: ox + x, y: oy + 9, z: oz + z, id: "minecraft:web", fb: "minecraft:cobweb", onlyIfAir: true });
      }
    }
  }

  return ops;
}

function fillSingleChest(dim, pos) {
  const b = safeBlock(dim, pos);
  if (!b) return false;
  try {
    const inv = b.getComponent("minecraft:inventory");
    const container = inv && inv.container;
    if (!container) return false;
    // Clear first in case anything existed
    container.clearAll();
    // Slot 13: cursed red "I SEE YOU" book!
    try {
      container.setItem(13, new ItemStack("hollowstalker:iseeyou_book", 1));
    } catch {
      // ignore
    }
    try { container.setItem(5, new ItemStack("minecraft:bread", randInt(1, 3))); } catch {}
    try { container.setItem(12, new ItemStack("minecraft:coal", randInt(3, 6))); } catch {}
    try { container.setItem(16, new ItemStack("minecraft:web", randInt(2, 3))); } catch {}
    try { container.setItem(20, new ItemStack("minecraft:stone_sword", 1)); } catch {}
    return true;
  } catch {
    return false;
  }
}

export function startHouseBuildNear(dim, anchor, force = false) {
  if (!force && (isHouseSpawned() || buildQueue.length > 0)) return getHouseOrigin();

  const seed = Math.floor(Math.random() * 0x7fffffff) ^ Math.floor(anchor.x * 73856093) ^ Math.floor(anchor.z * 19349663);
  const rng = mulberry32(seed);
  let chosen = undefined;

  for (let attempt = 0; attempt < 48; attempt++) {
    const ang = rng() * Math.PI * 2;
    const dist = 28 + rng() * 14; // ~35 blocks away!
    const cx = Math.floor(anchor.x + Math.cos(ang) * dist);
    const cz = Math.floor(anchor.z + Math.sin(ang) * dist);
    const y = getSurfaceY(dim, cx, cz, anchor.y);
    if (y === undefined || y < 62 || y > 130) continue;

    const g = safeBlock(dim, { x: cx, y: y - 1, z: cz });
    const gAbove = safeBlock(dim, { x: cx, y, z: cz });
    if (!g || !gAbove || !isSolid(g) || g.isLiquid || gAbove.isLiquid) continue;

    const y1 = getSurfaceY(dim, cx + 12, cz, y);
    const y2 = getSurfaceY(dim, cx, cz + 10, y);
    const y3 = getSurfaceY(dim, cx + 12, cz + 10, y);
    if (y1 === undefined || y2 === undefined || y3 === undefined) continue;
    const diff = Math.max(Math.abs(y - y1), Math.abs(y - y2), Math.abs(y - y3));
    if (diff > 9) continue;

    const mid = safeBlock(dim, { x: cx + 6, y: y - 1, z: cz + 5 });
    if (!mid || mid.isLiquid) continue;

    chosen = { x: cx, y, z: cz };
    break;
  }

  if (!chosen) {
    const ang = rng() * Math.PI * 2;
    const cx = Math.floor(anchor.x + Math.cos(ang) * 35);
    const cz = Math.floor(anchor.z + Math.sin(ang) * 35);
    const sy = getSurfaceY(dim, cx, cz, anchor.y);
    chosen = { x: cx, y: sy !== undefined ? Math.max(64, sy) : Math.max(64, Math.floor(anchor.y)), z: cz };
  }

  buildDimId = dim.id;
  pendingOrigin = chosen;
  buildQueue = queueHouseOps(chosen, seed);
  pausedTicks = 0;
  return chosen;
}

export function tickHouseBuilder() {
  if (buildQueue.length === 0) return;
  if (pausedTicks > 0) {
    pausedTicks--;
    return;
  }

  let dim;
  try {
    dim = world.getDimension(buildDimId);
  } catch {
    pausedTicks = 20;
    return;
  }

  let processed = 0;
  while (buildQueue.length > 0 && processed < OPS_PER_TICK) {
    const op = buildQueue[0];
    const b = safeBlock(dim, op);
    if (!b) {
      // Chunk not loaded yet -> pause briefly and retry later
      pausedTicks = 20;
      return;
    }
    buildQueue.shift();
    processed++;

    if (op.onlyIfNotSolid && isSolid(b)) continue;
    if (op.onlyIfSolid && !isSolid(b)) continue;
    if (op.onlyIfAir && !b.isAir) continue;
    if (op.onlyIfAirAboveSolid) {
      const below = safeBlock(dim, { x: op.x, y: op.y - 1, z: op.z });
      if (!b.isAir || !below || !isSolid(below)) continue;
    }
    place(dim, op, op.id, op.states, op.fb);
  }

  if (buildQueue.length === 0) {
    if (chestToFill) {
      fillSingleChest(dim, chestToFill);
      chestToFill = undefined;
    }
    if (pendingOrigin) {
      try {
        world.setDynamicProperty(PROP_HOUSE, JSON.stringify(pendingOrigin));
      } catch {
        // ignore
      }
      pendingOrigin = undefined;
    }
  }
}

export function createISeeYouBookStack() {
  return new ItemStack("hollowstalker:iseeyou_book", 1);
}
