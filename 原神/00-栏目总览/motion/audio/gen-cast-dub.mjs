/**
 * Generate multi-cast dub for 上班族旅行者 via edge-tts (project convention).
 * Voices approximate 夏洛蒂/荧/派蒙/钟离; rates intentionally brisk (user: 语速太慢).
 * Source lines: audio/user-script.json (user manuscript, not rewritten).
 */
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));
const scriptPath = path.join(root, 'user-script.json');
const outDir = path.join(root, 'cast-dub');
const gapSec = 0.12; // short breath between lines

const VOICE = {
  // 2026-11-28 对调：旅行者原来太尖，改暖声；夏洛蒂用原先那条偏亮的。
  charlotte: { voice: 'zh-CN-XiaoyiNeural', rate: '+6%', pitch: '+0Hz' },
  lumine: { voice: 'zh-CN-XiaoxiaoNeural', rate: '-4%', pitch: '-8Hz' },
  paimon: { voice: 'zh-CN-XiaoxiaoNeural', rate: '+38%', pitch: '+12Hz' },
  zhongli: { voice: 'zh-CN-YunjianNeural', rate: '+8%', pitch: '-6Hz' },
};

// 这两个词会被合成器并读。零宽空格拆成「提 / 瓦 / 特」「树 / 脂」，字本身不改。
function speakable(text) {
  const z = '\u200b';
  return text.replaceAll('提瓦特', `提${z}瓦${z}特`).replaceAll('树脂', `树${z}脂`);
}

/** segment id → speaker */
const CAST = {
  s01: 'charlotte', s02: 'charlotte',
  s03: 'lumine', s04: 'charlotte', s05: 'lumine',
  s06: 'charlotte', s07: 'lumine', s08: 'paimon',
  s09: 'charlotte', s10: 'zhongli', s11: 'lumine',
  s12: 'charlotte',
};

function runEdge({ text, outFile, voice, rate, pitch }) {
  const txt = `${outFile}.txt`;
  fs.writeFileSync(txt, text, 'utf8');
  // Pass rate/pitch as --rate=+28% so Windows shells won't eat the leading +
  const r = spawnSync('edge-tts', [
    `--voice=${voice}`,
    `--rate=${rate}`,
    `--pitch=${pitch}`,
    `--file=${txt}`,
    `--write-media=${outFile}`,
  ], { encoding: 'utf8', shell: false });
  try { fs.unlinkSync(txt); } catch {}
  if (r.status !== 0) throw new Error(r.stderr || r.stdout || `edge-tts failed ${outFile}`);
}

function probeDuration(file) {
  const r = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', file], { encoding: 'utf8' });
  const d = Number(r.stdout.trim());
  if (!(d > 0)) throw new Error(`bad duration ${file}`);
  return d;
}

fs.mkdirSync(outDir, { recursive: true });
const { segments } = JSON.parse(fs.readFileSync(scriptPath, 'utf8'));
const built = [];
let t = 0;

for (const seg of segments) {
  const who = CAST[seg.id];
  if (!who) throw new Error(`no cast for ${seg.id}`);
  const cfg = VOICE[who];
  const mp3 = path.join(outDir, `${seg.id}_${who}.mp3`);
  const wav = path.join(outDir, `${seg.id}_${who}.wav`);
  console.log(`tts ${seg.id} (${who})…`);
  runEdge({ text: speakable(seg.text), outFile: mp3, ...cfg });
  // normalize to 48k stereo wav for showreel import
  const ff = spawnSync('ffmpeg', ['-y', '-i', mp3, '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', wav], { encoding: 'utf8' });
  if (ff.status !== 0) throw new Error(ff.stderr || 'ffmpeg failed');
  const dur = probeDuration(wav);
  built.push({
    id: seg.id,
    text: seg.text,
    speaker: who,
    start: Number(t.toFixed(3)),
    end: Number((t + dur).toFixed(3)),
    file: path.relative(root, wav).replace(/\\/g, '/'),
  });
  t += dur + gapSec;
}

const listPath = path.join(outDir, 'concat.txt');
fs.writeFileSync(listPath, built.map(s => `file '${path.basename(s.file)}'`).join('\n'), 'utf8');
const fullWav = path.join(root, 'narration-cast.wav');
// concat with gaps via filter
const inputs = [];
const filters = [];
built.forEach((s, i) => {
  inputs.push('-i', path.join(root, s.file));
  filters.push(`[${i}:a]apad=pad_dur=${gapSec}[a${i}]`);
});
const concat = built.map((_, i) => `[a${i}]`).join('') + `concat=n=${built.length}:v=0:a=1[out]`;
const ff2 = spawnSync('ffmpeg', [
  '-y', ...inputs,
  '-filter_complex', `${filters.join(';')};${concat}`,
  '-map', '[out]', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', fullWav,
], { encoding: 'utf8' });
if (ff2.status !== 0) throw new Error(ff2.stderr?.slice(-800) || 'concat failed');

const total = probeDuration(fullWav);
const meta = {
  source: 'user',
  alignment: 'edge-tts-cast',
  provider: 'edge-tts',
  rateNote: 'brisk multi-cast; not official CV clone',
  duration: total,
  file: 'audio/narration-cast.wav',
  segments: built.map(s => ({ id: s.id, text: s.text, speaker: s.speaker, start: s.start, end: s.end })),
};
fs.writeFileSync(path.join(outDir, 'timeline.json'), JSON.stringify(meta, null, 2));
console.log(`done ${total.toFixed(2)}s → ${fullWav}`);
