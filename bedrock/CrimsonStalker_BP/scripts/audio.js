// scripts_src/audio.js
// Mutually exclusive horror music controller using Bedrock /music channel.
// STRICTLY uses ONLY user-provided audio from Folders 9, 10, 11, and 12:
// - Normal gameplay: Folder 10 (gameplay_ambient_1.ogg) loops continuously
// - Stalker nearby (<= 56 blocks, not vanishing): shuffled bag over all 5 Folder 9 approach tracks
// - One-time "I SEE YOU" book event: Folder 12 (book_i_see_you.ogg, 2.55s = 51 ticks),
//   starts when the title appears and stops cleanly when the title disappears!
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
      mode: "none", // "none" | "ambient" | "approach" | "book"
      bag: [],
      lastIdx: -1,
      trackElapsedSec: 0,
      trackLenSec: 0,
      bookTicksLeft: 0,
      playerRef: undefined,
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
  st.bookTicksLeft = 0;
  st.playerRef = player;
}

export function removeAudio(playerId) {
  playerStates.delete(playerId);
}

// Plays Folder 12 sound synced to the exact duration of the "I SEE YOU" title (default 51 ticks = 2.55s)
export function startBookSound(player, durationTicks = 51) {
  const st = getState(player.id);
  st.mode = "book";
  st.bookTicksLeft = durationTicks;
  st.trackElapsedSec = 0;
  st.trackLenSec = 0;
  st.playerRef = player;
  runCmd(player, "music stop 0.05");
  runCmd(player, "music play hollowstalker.book_i_see_you 1.0 0 play_once");
}

// Called every 1 tick so the Folder 12 book sound cuts off cleanly the exact tick the title disappears
export function tickAudioFast() {
  for (const [id, st] of playerStates.entries()) {
    if (st.bookTicksLeft <= 0) continue;
    st.bookTicksLeft--;
    if (st.bookTicksLeft <= 0) {
      st.bookTicksLeft = 0;
      st.mode = "none";
      const p = st.playerRef;
      if (p) {
        try {
          if (p.isValid()) runCmd(p, "music stop 0.15");
        } catch {
          playerStates.delete(id);
        }
      }
    }
  }
}

// Called every 20 ticks (1 second) per player
export function tickAudio(player, stalkerList, getStalkerState) {
  try {
    const st = getState(player.id);
    st.playerRef = player;

    // While the "I SEE YOU" title & Folder 12 sound are active, do not override channel
    if (st.bookTicksLeft > 0) return;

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
