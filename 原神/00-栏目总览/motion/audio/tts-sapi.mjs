/**
 * Local Windows SAPI TTS adapter for motion-showreel narration.mjs.
 * Normal speaking rate (Rate = 0). Voice defaults to Microsoft Huihui (zh-CN).
 * Text is passed via a UTF-8 file to avoid PowerShell encoding breakage.
 */
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export async function synthesize({ text, outFile, voice }) {
  if (!text?.trim()) {
    const err = new Error('empty text');
    err.retryable = false;
    throw err;
  }
  const voiceName = voice || process.env.SAPI_TTS_VOICE || 'Microsoft Huihui Desktop';
  const rate = Number(process.env.SAPI_TTS_RATE ?? 0); // 0 = normal
  if (!(rate >= -10 && rate <= 10)) {
    const err = new Error('SAPI_TTS_RATE must be -10..10');
    err.retryable = false;
    throw err;
  }

  const id = `showreel-sapi-${process.pid}-${Date.now()}-${Math.floor(Math.random() * 1e6)}`;
  const tmpDir = os.tmpdir();
  const tmpPs1 = path.join(tmpDir, `${id}.ps1`);
  const tmpTxt = path.join(tmpDir, `${id}.txt`);
  const tmpWav = path.join(tmpDir, `${id}.wav`);
  const esc = s => String(s).replace(/'/g, "''");

  fs.writeFileSync(tmpTxt, text, 'utf8');
  const script = `
$OutputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::UTF8
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.Rate = ${rate}
try { $synth.SelectVoice('${esc(voiceName)}') } catch { }
$text = [IO.File]::ReadAllText('${esc(tmpTxt)}', [Text.Encoding]::UTF8)
$synth.SetOutputToWaveFile('${esc(tmpWav)}')
$synth.Speak($text)
$synth.Dispose()
`;
  // UTF-8 BOM so Windows PowerShell parses Chinese paths/comments safely
  fs.writeFileSync(tmpPs1, '\uFEFF' + script, 'utf8');
  try {
    const r = spawnSync('powershell.exe', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', tmpPs1], {
      encoding: 'utf8',
      timeout: 120000,
    });
    if (r.status !== 0 || !fs.existsSync(tmpWav) || fs.statSync(tmpWav).size < 44) {
      const err = new Error(`SAPI TTS failed: ${(r.stderr || r.stdout || `exit ${r.status}`).slice(0, 300)}`);
      err.retryable = false;
      throw err;
    }
    fs.copyFileSync(tmpWav, outFile);
  } finally {
    for (const f of [tmpPs1, tmpTxt, tmpWav]) {
      try { fs.unlinkSync(f); } catch {}
    }
  }
}
