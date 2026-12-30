import { createAvatar } from '@dicebear/core';
import { avataaars } from '@dicebear/collection';
import fs from 'node:fs';
import path from 'node:path';

const outDir = path.resolve('../assets/people');
fs.mkdirSync(outDir, { recursive: true });

const people = [
  ['student', { seed: '路过学生', top: ['shortFlat'], clothing: ['hoodie'], accessories: ['prescription02'] }],
  ['auntie', { seed: '下班阿姨', top: ['bob'], clothing: ['blazerAndShirt'], skinColor: ['f8d25c'] }],
  ['kid', { seed: '小朋友', top: ['shortCurly'], clothing: ['overall'], eyes: ['happy'] }],
  ['rush', { seed: '催单大哥', top: ['theCaesar'], clothing: ['shirtCrewNeck'], facialHair: ['beardMedium'] }],
  ['girl', { seed: '改口女生', top: ['longHairStraight'], clothing: ['collarAndSweater'] }],
  ['worker', { seed: '加班族', top: ['shortWaved'], clothing: ['blazerAndShirt'], accessories: ['prescription01'] }],
  ['regular', { seed: '回头客', top: ['dreads01'], clothing: ['graphicShirt'] }],
  ['runner', { seed: '夜跑的人', top: ['shortFlat'], clothing: ['shirtScoopNeck'] }],
  ['cutkid', { seed: '插队小孩', top: ['fro'], clothing: ['hoodie'], eyes: ['surprised'] }],
  ['rider', { seed: '催单骑手', top: ['hat'], clothing: ['collarAndSweater'], facialHair: ['moustacheMagnum'] }],
  ['streamer', { seed: '催单主播', top: ['longHairBob'], clothing: ['shirtVNeck'], accessories: ['sunglasses'] }],
  ['family', { seed: '家庭大单', top: ['bun'], clothing: ['blazerAndSweater'] }],
  ['nurse', { seed: '加班护士', top: ['miaWallace'], clothing: ['collarAndSweater'] }],
  ['drunk', { seed: '插队醉汉', top: ['shaggyMullet'], clothing: ['shirtCrewNeck'], facialHair: ['beardLight'], eyes: ['eyeRoll'] }]
];

for (const [id, opts] of people) {
  const avatar = createAvatar(avataaars, {
    size: 256,
    ...opts,
    backgroundColor: ['f6d7b0']
  });
  const svg = avatar.toString();
  fs.writeFileSync(path.join(outDir, id + '.svg'), svg);
  console.log('wrote', id);
}
