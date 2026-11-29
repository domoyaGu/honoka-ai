// Quiet news-bed + sparse UI SFX. Voice leads; avoid Am–F–C–G / 4-on-floor default.
import { DUR, BPM, CUES, PUNCH, SEG } from './timeline.js';
export { DUR };

export default function score(S) {
  S.tempo(BPM);
  S.space({ room: 0.45, damp: 0.55, width: 0.7 });

  const beds = S.bus('beds', { gain: 0.32, reverb: 0.35, duck: 0.75, highpass: 140 });
  const pulse = S.bus('pulse', { gain: 0.22, duck: 0.8, highpass: 200 });
  const sfx = S.bus('sfx', { gain: 0.55, reverb: 0.12 });

  // D dorian color — light news underscore, not club
  const roots = ['D2', 'G2', 'C3', 'A2'];
  const bars = Math.ceil(DUR / S.bar(1));
  for (let bar = 0; bar < bars; bar++) {
    const t = S.bar(bar);
    const root = roots[bar % roots.length];
    const q = bar % 4 === 3 ? 'sus2' : 'min7';
    beds.add(S.pad(S.chord(S.midi(root) + 12, q), S.bar(1) * 0.95, { cutoff: 1100 + (bar % 3) * 180 }), t, { gain: 0.85 });
    // soft kalimba motif every other bar
    if (bar % 2 === 0) {
      const notes = S.scale(root, 'dorian');
      for (let i = 0; i < 3; i++) {
        pulse.add(S.mallet(notes(i * 2), 0.55, { material: 'kalimba', bright: 0.35 }), t + S.beat(i * 1.2 + 0.25), { gain: 0.35, pan: (i - 1) * 0.25 });
      }
    }
    // very light off-beat tick as news pulse (no kick grid)
    for (let k = 0; k < 4; k++) {
      pulse.add(S.hat({ decay: 0.028 }), t + S.beat(k) + S.beat(0.5), { gain: 0.18, pan: 0.15 });
    }
  }

  // section lifts
  for (const t of [SEG.s03[0], SEG.s06[0], SEG.s09[0], SEG.s12[0]]) {
    beds.add(S.bass('D2', 0.35, { cutoff: 400, sub: 0.2 }), t, { gain: 0.4 });
    S.duck(t, 0.5);
  }

  for (const c of CUES) {
    if (c.sfx === 'pop') sfx.add(S.pop('E5'), c.t, { gain: 0.45 });
    if (c.sfx === 'tick') sfx.add(S.tick(), c.t, { gain: 0.4, pan: Math.sin(c.t * 5) * 0.4 });
    if (c.sfx === 'whoosh') sfx.add(S.whoosh(0.45), c.t - 0.28, { gain: 0.5 });
    if (c.sfx === 'impact') {
      sfx.add(S.impact(), c.t, { gain: 0.7 });
      sfx.add(S.clap(), c.t, { gain: 0.35 });
      S.duck(c.t, 0.85);
    }
    if (c.sfx === 'shimmer') sfx.add(S.shimmer(1.2), c.t, { gain: 0.35 });
  }

  // soft resolve after punch
  beds.add(S.pad(S.chord('D3', 'maj7'), 2.4, { cutoff: 1600 }), PUNCH + 0.2, { gain: 0.7 });
}
