// timeline.js — locked to edge-tts multi-cast narration (brisk rates).
export const BPM = 108;
export const BEAT = 60 / BPM;
export const BAR = BEAT * 4;
export const b = n => n * BEAT;
export const revealOn = (hit, dur, reveal = 0) => hit - reveal * dur;

/** Cast dub 40.97s + end hold; user asked faster VO 2026-11-28 */
export const DUR = 41.6;

export const SEG = {
  s01: [0, 5.28],
  s02: [5.4, 7.536],
  s03: [7.656, 11.328],
  s04: [11.448, 12.432],
  s05: [12.552, 14.832],
  s06: [14.952, 16.608],
  s07: [16.728, 18.072],
  s08: [18.192, 21.528],
  s09: [21.648, 23.184],
  s10: [23.304, 28.152],
  s11: [28.272, 31.152],
  s12: [31.272, 40.848],
};

export const SHOTS = [
  { id: 'hook', t0: SEG.s01[0], t1: SEG.s02[0] },
  { id: 'ask', t0: SEG.s02[0], t1: SEG.s03[0] },
  { id: 'routine', t0: SEG.s03[0], t1: SEG.s06[0] },
  { id: 'map', t0: SEG.s06[0], t1: SEG.s09[0] },
  { id: 'later', t0: SEG.s09[0], t1: SEG.s12[0] },
  { id: 'punch', t0: SEG.s12[0], t1: DUR },
];

/** Design beat inside s12 for comic stamp (not word-level ASR). */
export const PUNCH = SEG.s12[0] + (SEG.s12[1] - SEG.s12[0]) * 0.38;

export const CUES = [
  { t: 0.3, sfx: 'whoosh' },
  { t: SEG.s03[0] + 0.35, sfx: 'tick' },
  { t: SEG.s03[0] + 1.4, sfx: 'tick' },
  { t: SEG.s03[0] + 2.5, sfx: 'tick' },
  { t: SEG.s05[0] + 0.35, sfx: 'pop' },
  { t: SEG.s07[0] + 0.15, sfx: 'pop' },
  { t: SEG.s08[0] + 0.9, sfx: 'shimmer' },
  { t: SEG.s11[0] + 0.25, sfx: 'pop' },
  { t: PUNCH - 0.45, sfx: 'whoosh' },
  { t: PUNCH, sfx: 'impact' },
];

export const HOLDS = [[40.9, DUR]];
export const DROPS = [PUNCH];
