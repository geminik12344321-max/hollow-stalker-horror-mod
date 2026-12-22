// scripts_src/audio.js
// Mutually exclusive horror music controller using Bedrock /music channel:
// - Normal gameplay: Folder 10 (gameplay_ambient) loops continuously
// - Stalker nearby (<= 56 blocks, not vanishing): shuffled bag over all 5 Folder 9 approach tracks
// - One-time "I SEE YOU" book event: 15s (300 ticks) strange_book_music, then returns to ambient
import { runCmd } from "./util.js";

const APPROACH_TRIGGER_DIST = 56.0;
const APPROACH_TRACKS = [
  { id: "hollowstalker.approach_1", lenSec: 17.6 },
  { id: "hollowstalker.approach_2", lenSec: 38.6 },
  { id: "hollowstalker.approach_3", lenSec: 95.0 },
  { id: "hollowstalker.approach_4", lenSec: 16.3 },
  { id: "hollowstalker.approach_5", lenSec: 16.4 },
];

const playerStates = new Map();

function getState(id) {
  let st = playerStates.get(id);
  if (!st) {
    st = {
      mode: "none", // "none" | "ambient" | "approach" | "strange"
      bag: [],
      lastIdx: -1,
      trackElapsedSec: 0,
      trackLenSec: 0,
      strangeTicksLeft: 0,
    };
    playerStates.set(id, st);
  }
  return st;
}

function pickNextApproach(st) {
  if (st.bag.length === 0) {
    st.bag = [0, 1, 2, 3, 4];
    for (let i = st.bag.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = st.bag[i];
      st.bag[i] = st.bag[j];
      st.bag[j] = tmp;
    }
    if (st.bag[0] === st.lastIdx && st.bag.length > 1) {
      const tmp = st.bag[0];
      st.bag[0] = st.bag[st.bag.length - 1];
      st.bag[st.bag.length - 1] = tmp;
    }
  }
  const idx = st.bag.shift();
  st.lastIdx = idx;
  return APPROACH_TRACKS[idx];
}

export function resetAudio(player) {
  const st = getState(player.id);
  st.mode = "none";
  st.trackElapsedSec = 0;
  st.trackLenSec = 0;
  st.strangeTicksLeft = 0;
}

export function removeAudio(playerId) {
  playerStates.delete(playerId);
}

export function startStrangeMusic(player) {
  const st = getState(player.id);
  st.mode = "strange";
  st.strangeTicksLeft = 300; // 15.0 seconds at 20 TPS
  st.trackElapsedSec = 0;
  st.trackLenSec = 15.2;
  runCmd(player, "music stop 0.2");
  runCmd(player, "music play hollowstalker.strange_book_music 0.88 0 play_once");
}

// Called every 20 ticks (1 second) per player
export function tickAudio(player, stalkerList, getStalkerState) {
  try {
    const st = getState(player.id);

    // Priority: 15-second strange music from reading "I SEE YOU" book
    if (st.strangeTicksLeft > 0) {
      st.strangeTicksLeft -= 20;
      if (st.strangeTicksLeft <= 0) {
        st.strangeTicksLeft = 0;
        st.mode = "none";
        runCmd(player, "music stop 0.5");
      } else {
        return;
      }
    }

    const pLoc = player.location;
    let nearbyActive = false;
    for (const s of stalkerList) {
      try {
        if (!s.isValid() || s.dimension.id !== player.dimension.id) continue;
        const sl = s.location;
        const d = Math.hypot(sl.x - pLoc.x, sl.y - pLoc.y, sl.z - pLoc.z);
        if (d <= APPROACH_TRIGGER_DIST) {
          const info = getStalkerState(s);
          // Silence approach as soon as stalker is nearly vanished
          if (info && info.state === 4 && info.vanish >= 0.7) continue;
          nearbyActive = true;
          break;
        }
      } catch {
        // ignore invalid entity
      }
    }

    if (nearbyActive) {
      if (st.mode !== "approach") {
        st.mode = "approach";
        const track = pickNextApproach(st);
        st.trackElapsedSec = 0;
        st.trackLenSec = track.lenSec;
        runCmd(player, `music play ${track.id} 0.95 0.5 play_once`);
      } else {
        st.trackElapsedSec += 1.0;
        if (st.trackElapsedSec >= st.trackLenSec) {
          const track = pickNextApproach(st);
          st.trackElapsedSec = 0;
          st.trackLenSec = track.lenSec;
          runCmd(player, `music play ${track.id} 0.95 0.5 play_once`);
        }
      }
    } else {
      if (st.mode !== "ambient") {
        st.mode = "ambient";
        st.trackElapsedSec = 0;
        st.trackLenSec = 0;
        runCmd(player, "music play hollowstalker.gameplay_ambient 0.55 1 loop");
      }
    }
  } catch {
    // never crash tick loop
  }
}
