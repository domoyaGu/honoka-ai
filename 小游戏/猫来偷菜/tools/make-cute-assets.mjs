// 猫来偷菜 · 可爱风界面素材。透明底菜品、客人、摊位、托盘和提醒图标。
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../tools-dicebear/package.json'));
const { Resvg } = require('@resvg/resvg-js');

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const foodDir = path.join(root, 'assets', 'food');
const peopleDir = path.join(root, 'assets', 'people');
const stallDir = path.join(root, 'assets', 'stall');
const uiDir = path.join(root, 'assets', 'ui');

for (const dir of [foodDir, peopleDir, stallDir, uiDir]) fs.mkdirSync(dir, { recursive: true });

function png(svg, out, width) {
  const resvg = new Resvg(svg, { fitTo: { mode: 'width', value: width } });
  fs.writeFileSync(out, resvg.render().asPng());
}

const foods = {
  chuan: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <g stroke="#c47a4a" stroke-width="8" stroke-linecap="round">
      <path d="M78 34v188"/><path d="M128 24v200"/><path d="M178 38v184"/>
    </g>
    <g stroke="#fff6ea" stroke-width="4">
      <rect x="52" y="52" width="52" height="42" rx="18" fill="#ff9a62"/>
      <rect x="50" y="102" width="56" height="42" rx="18" fill="#f4844c"/>
      <rect x="54" y="152" width="50" height="42" rx="18" fill="#ffb07a"/>
      <rect x="102" y="42" width="54" height="44" rx="18" fill="#f4844c"/>
      <rect x="100" y="96" width="58" height="44" rx="18" fill="#ff9a62"/>
      <rect x="104" y="150" width="52" height="44" rx="18" fill="#ef7a45"/>
      <rect x="152" y="56" width="52" height="42" rx="18" fill="#ffb07a"/>
      <rect x="150" y="106" width="56" height="42" rx="18" fill="#f4844c"/>
      <rect x="154" y="156" width="50" height="42" rx="18" fill="#ff9a62"/>
    </g>
    <g fill="#fff" opacity=".7">
      <ellipse cx="68" cy="66" rx="8" ry="5"/><ellipse cx="118" cy="56" rx="8" ry="5"/><ellipse cx="168" cy="70" rx="8" ry="5"/>
    </g>
  </svg>`,
  fen: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <ellipse cx="128" cy="168" rx="98" ry="54" fill="#ffd08a" stroke="#fff6ea" stroke-width="6"/>
    <ellipse cx="128" cy="150" rx="86" ry="44" fill="#ffe3a8"/>
    <g fill="none" stroke="#f0b45a" stroke-width="8" stroke-linecap="round">
      <path d="M60 140c28-22 50 16 82-4 20-14 40 8 56-2"/>
      <path d="M64 158c28-16 48 14 76-2 22-12 40 8 56 0"/>
      <path d="M72 174c24-12 44 10 70 0"/>
    </g>
    <ellipse cx="108" cy="136" rx="16" ry="12" fill="#fff8e4" stroke="#f0c98a" stroke-width="3"/>
    <circle cx="150" cy="128" r="8" fill="#7dce6a"/>
    <circle cx="132" cy="162" r="7" fill="#6cbc5c"/>
  </svg>`,
  tofu: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <g stroke="#fff6ea" stroke-width="5">
      <rect x="42" y="68" width="78" height="70" rx="20" fill="#6a4632"/>
      <rect x="120" y="52" width="84" height="74" rx="20" fill="#7a5238"/>
      <rect x="68" y="124" width="88" height="78" rx="20" fill="#5c3c2a"/>
      <rect x="146" y="118" width="72" height="74" rx="20" fill="#704830"/>
    </g>
    <circle cx="78" cy="96" r="7" fill="#ff7a6a"/>
    <circle cx="168" cy="84" r="7" fill="#ff8d6a"/>
    <circle cx="118" cy="156" r="8" fill="#ff6f62"/>
    <circle cx="96" cy="150" r="6" fill="#8fd46a"/>
  </svg>`,
  hulu: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <rect x="118" y="24" width="20" height="210" rx="10" fill="#e0b56a" stroke="#fff6ea" stroke-width="4"/>
    <g stroke="#fff6ea" stroke-width="5">
      <circle cx="128" cy="64" r="34" fill="#ff6b78"/>
      <circle cx="128" cy="114" r="34" fill="#ff5d6c"/>
      <circle cx="128" cy="164" r="34" fill="#ff6b78"/>
      <circle cx="128" cy="210" r="28" fill="#f25564"/>
    </g>
    <g fill="#ffd0d4">
      <ellipse cx="116" cy="52" rx="10" ry="7"/><ellipse cx="116" cy="102" rx="10" ry="7"/><ellipse cx="116" cy="152" rx="10" ry="7"/>
    </g>
  </svg>`,
  leng: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <rect x="34" y="68" width="188" height="128" rx="32" fill="#ffd27a" stroke="#fff6ea" stroke-width="6"/>
    <rect x="52" y="86" width="152" height="92" rx="24" fill="#ffe4a4"/>
    <path d="M70 128c28-26 68 22 110-6" fill="none" stroke="#ff8d62" stroke-width="12" stroke-linecap="round"/>
    <circle cx="98" cy="118" r="10" fill="#7dce6a"/>
    <circle cx="154" cy="142" r="10" fill="#ff7a6a"/>
  </svg>`,
  mei: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <path d="M76 58h104l-14 158H90z" fill="#ff8aa0" stroke="#fff6ea" stroke-width="6"/>
    <path d="M86 78h84l-6 42H92z" fill="#ffb3c0"/>
    <ellipse cx="128" cy="58" rx="56" ry="16" fill="#ffc2cc" stroke="#fff6ea" stroke-width="5"/>
    <rect x="120" y="22" width="16" height="48" rx="8" fill="#fff" stroke="#f2d7c4" stroke-width="3"/>
    <circle cx="112" cy="108" r="12" fill="#fff" opacity=".75"/>
    <circle cx="144" cy="124" r="10" fill="#fff" opacity=".6"/>
  </svg>`,
  jian: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <ellipse cx="128" cy="150" rx="100" ry="60" fill="#ffd48a" stroke="#fff6ea" stroke-width="6"/>
    <ellipse cx="128" cy="142" rx="84" ry="46" fill="#ffe7b0"/>
    <path d="M64 142c24-34 104-34 128 0-26 26-102 26-128 0z" fill="#fff1c8"/>
    <circle cx="128" cy="136" r="16" fill="#7dce6a"/>
    <rect x="98" y="148" width="60" height="12" rx="6" fill="#ff8d62"/>
  </svg>`,
  yu: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <rect x="84" y="34" width="88" height="188" rx="44" fill="#ffe06a" stroke="#fff6ea" stroke-width="6"/>
    <g fill="none" stroke="#f0c24a" stroke-width="5" stroke-linecap="round">
      <path d="M100 68c18 10 38 10 56 0"/><path d="M98 94c20 10 40 10 60 0"/>
      <path d="M98 120c20 10 40 10 60 0"/><path d="M98 146c20 10 40 10 60 0"/>
      <path d="M100 172c18 8 38 8 56 0"/>
    </g>
    <path d="M116 26h24l-12 22z" fill="#7dce6a"/>
    <ellipse cx="112" cy="104" rx="8" ry="12" fill="#fff6c8" opacity=".8"/>
  </svg>`,
  xia: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <g stroke="#fff6ea" stroke-width="5" fill="#ff7a6e">
      <ellipse cx="128" cy="128" rx="48" ry="36"/>
      <ellipse cx="128" cy="166" rx="42" ry="28"/>
      <ellipse cx="128" cy="198" rx="32" ry="22"/>
      <path d="M94 116c-30-8-48-30-42-44 20 4 36 20 50 38z"/>
      <path d="M162 116c30-8 48-30 42-44-20 4-36 20-50 38z"/>
    </g>
    <path d="M108 94c-16-26-8-50 8-60" fill="none" stroke="#ff9a90" stroke-width="5" stroke-linecap="round"/>
    <path d="M148 94c16-26 8-50-8-60" fill="none" stroke="#ff9a90" stroke-width="5" stroke-linecap="round"/>
    <circle cx="112" cy="122" r="6" fill="#5a3030"/>
    <circle cx="144" cy="122" r="6" fill="#5a3030"/>
    <circle cx="114" cy="120" r="2" fill="#fff"/>
    <circle cx="146" cy="120" r="2" fill="#fff"/>
    <path d="M112 146c10 10 22 10 32 0" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/>
  </svg>`,
  bing: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <ellipse cx="128" cy="168" rx="94" ry="52" fill="#9ad8ef" stroke="#fff6ea" stroke-width="6"/>
    <ellipse cx="128" cy="150" rx="80" ry="42" fill="#e7f8fd"/>
    <g fill="#fff" stroke="#c5eaf5" stroke-width="3">
      <rect x="78" y="122" width="42" height="30" rx="12"/>
      <rect x="118" y="136" width="46" height="32" rx="12"/>
      <rect x="96" y="150" width="40" height="28" rx="12"/>
    </g>
    <path d="M80 128c22-20 74-20 96 0" fill="none" stroke="#e0a36a" stroke-width="8" stroke-linecap="round"/>
    <circle cx="152" cy="126" r="7" fill="#c9844a"/>
  </svg>`
};

function person(opts) {
  const hair = opts.hair;
  const shirt = opts.shirt;
  const skin = opts.skin || '#ffd7c2';
  let backHair = '';
  let hairShape = `<path d="M74 124c6-68 146-68 152 0v22H74z" fill="${hair}"/>`;
  if (opts.style === 'bun') {
    hairShape = `<path d="M74 126c8-70 144-70 152 0v24H74z" fill="${hair}"/><circle cx="206" cy="62" r="30" fill="${hair}"/>`;
  } else if (opts.style === 'long') {
    backHair = `<path d="M62 156c4-84 172-84 176 0v118H62z" fill="${hair}"/>`;
    hairShape = `<path d="M84 128c10-58 122-58 132 0v20c-20-18-112-18-132 0z" fill="${hair}"/>`;
  } else if (opts.style === 'kid') {
    hairShape = `<path d="M80 124c8-60 132-60 140 0v18H80z" fill="${hair}"/><circle cx="82" cy="132" r="20" fill="${hair}"/><circle cx="218" cy="132" r="20" fill="${hair}"/>`;
  } else if (opts.style === 'helmet') {
    hairShape = `<path d="M66 132c8-74 160-74 168 0v12H66z" fill="#7aa0d8"/><rect x="84" y="98" width="152" height="30" rx="14" fill="#a9c4ea"/>`;
  } else if (opts.style === 'cap') {
    hairShape = `<path d="M78 128c8-62 136-62 144 0v16H78z" fill="${hair}"/><path d="M64 114h192v24H64z" fill="#7ec8c4"/><path d="M76 86h168v40H76z" fill="#9ad8d2"/>`;
  } else if (opts.style === 'nurse') {
    hairShape = `<path d="M74 126c8-70 144-70 152 0v24H74z" fill="${hair}"/><rect x="116" y="46" width="88" height="38" rx="14" fill="#fff" stroke="#f0d5dc" stroke-width="3"/><rect x="150" y="54" width="20" height="20" rx="4" fill="#ff8aa0"/>`;
  }
  const brows = opts.angry
    ? `<path d="M106 136l30 10" stroke="#6a4038" stroke-width="6" stroke-linecap="round"/><path d="M194 136l-30 10" stroke="#6a4038" stroke-width="6" stroke-linecap="round"/>`
    : '';
  const glasses = opts.glasses
    ? `<rect x="102" y="140" width="42" height="30" rx="12" fill="none" stroke="#6a5870" stroke-width="4"/><rect x="156" y="140" width="42" height="30" rx="12" fill="none" stroke="#6a5870" stroke-width="4"/><path d="M144 154h12" stroke="#6a5870" stroke-width="4"/>`
    : '';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 360">
    <ellipse cx="150" cy="330" rx="92" ry="18" fill="#f3c7b4" opacity=".35"/>
    <path d="M36 252c22-46 206-46 228 0v88H36z" fill="${shirt}"/>
    ${backHair}
    <rect x="126" y="216" width="48" height="42" rx="16" fill="${skin}"/>
    <ellipse cx="150" cy="160" rx="72" ry="78" fill="${skin}"/>
    <ellipse cx="74" cy="164" rx="16" ry="20" fill="${skin}"/>
    <ellipse cx="226" cy="164" rx="16" ry="20" fill="${skin}"/>
    ${hairShape}
    ${brows}
    <ellipse cx="122" cy="158" rx="12" ry="14" fill="#4a342e"/>
    <ellipse cx="178" cy="158" rx="12" ry="14" fill="#4a342e"/>
    <circle cx="126" cy="153" r="4" fill="#fff"/>
    <circle cx="182" cy="153" r="4" fill="#fff"/>
    <ellipse cx="104" cy="180" rx="12" ry="7" fill="#ffb3b0" opacity=".8"/>
    <ellipse cx="196" cy="180" rx="12" ry="7" fill="#ffb3b0" opacity=".8"/>
    <path d="M128 190c14 16 30 16 44 0" fill="none" stroke="#e08984" stroke-width="5" stroke-linecap="round"/>
    ${glasses}
    ${opts.extra || ''}
  </svg>`;
}

const people = {
  student: person({ hair: '#5a463c', shirt: '#8ec5f2', style: 'short' }),
  auntie: person({ hair: '#8a5a48', shirt: '#ff9aab', style: 'bun', extra: '<circle cx="74" cy="180" r="6" fill="#ffd36a"/><circle cx="226" cy="180" r="6" fill="#ffd36a"/>' }),
  kid: person({ hair: '#6a4a3a', shirt: '#ffd36a', style: 'kid', skin: '#ffe0cc' }),
  rush: person({ hair: '#4a3830', shirt: '#ff8b78', style: 'short', angry: true }),
  girl: person({ hair: '#7a4a48', shirt: '#ffb0d0', style: 'long' }),
  worker: person({ hair: '#4e4540', shirt: '#9aa8c4', style: 'short', glasses: true }),
  regular: person({ hair: '#6a5040', shirt: '#8fd6b0', style: 'short' }),
  runner: person({ hair: '#4a3c36', shirt: '#7ed4dc', style: 'cap' }),
  cutkid: person({ hair: '#6a4a3a', shirt: '#ffb56a', style: 'kid', skin: '#ffe0cc' }),
  rider: person({ hair: '#4a3c36', shirt: '#ffe08a', style: 'helmet' }),
  streamer: person({ hair: '#c46a8a', shirt: '#c9a6f0', style: 'long', extra: '<rect x="204" y="236" width="30" height="48" rx="8" fill="#6a5870"/>' }),
  family: person({ hair: '#6a4c40', shirt: '#9eb6ea', style: 'short' }),
  nurse: person({ hair: '#5a4a44', shirt: '#f7fbff', style: 'nurse' }),
  drunk: person({ hair: '#6a5244', shirt: '#d7b0a4', style: 'short', extra: '<circle cx="104" cy="180" r="11" fill="#ffb0a4" opacity=".75"/><circle cx="196" cy="180" r="11" fill="#ffb0a4" opacity=".75"/>' })
};

const stallBg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 750 1334">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#8eb7ef"/>
      <stop offset="0.55" stop-color="#f7c7d8"/>
      <stop offset="1" stop-color="#ffe6c8"/>
    </linearGradient>
    <linearGradient id="wood" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffe0b8"/>
      <stop offset="1" stop-color="#f3c48a"/>
    </linearGradient>
  </defs>
  <rect width="750" height="1334" fill="url(#sky)"/>
  <circle cx="620" cy="86" r="46" fill="#fff4c8"/>
  <circle cx="604" cy="78" r="10" fill="#fff"/>
  <g fill="#fff" opacity=".8">
    <circle cx="90" cy="70" r="4"/><circle cx="180" cy="48" r="3"/><circle cx="300" cy="78" r="3"/><circle cx="470" cy="52" r="4"/>
  </g>
  <g>
    <rect x="28" y="188" width="150" height="86" rx="18" fill="#ffb7c8"/>
    <path d="M16 188h174l-16-28H32z" fill="#ff8eab"/>
    <rect x="198" y="172" width="168" height="102" rx="18" fill="#ffd0a8"/>
    <path d="M186 172h192l-16-30H202z" fill="#ffb07a"/>
    <rect x="392" y="196" width="142" height="78" rx="18" fill="#c9b6f2"/>
    <path d="M380 196h166l-16-28H396z" fill="#b39ae8"/>
    <rect x="556" y="180" width="166" height="94" rx="18" fill="#b7e3d4"/>
    <path d="M544 180h190l-16-30H560z" fill="#8fd0bc"/>
  </g>
  <path d="M36 78c170 64 508 64 678 0" fill="none" stroke="#fff4d2" stroke-width="6"/>
  <g>
    <rect x="84" y="98" width="36" height="48" rx="16" fill="#ff9aab"/>
    <rect x="196" y="110" width="36" height="48" rx="16" fill="#ffd36a"/>
    <rect x="308" y="116" width="36" height="48" rx="16" fill="#ff9aab"/>
    <rect x="420" y="116" width="36" height="48" rx="16" fill="#ffd36a"/>
    <rect x="532" y="110" width="36" height="48" rx="16" fill="#ff9aab"/>
    <rect x="644" y="98" width="36" height="48" rx="16" fill="#ffd36a"/>
  </g>
  <path d="M0 286h750v28H0z" fill="#ff9eb4"/>
  <path d="M0 314h750v18H0z" fill="#fff4ea"/>
  <path d="M0 332h750v1002H0z" fill="url(#wood)"/>
  <path d="M0 332h750v28H0z" fill="#fff1dc"/>
  <g fill="#f0c48a" opacity=".35">
    <circle cx="80" cy="430" r="8"/><circle cx="200" cy="520" r="6"/><circle cx="340" cy="470" r="7"/>
    <circle cx="520" cy="560" r="8"/><circle cx="660" cy="450" r="6"/><circle cx="140" cy="700" r="7"/>
    <circle cx="400" cy="760" r="6"/><circle cx="600" cy="820" r="8"/><circle cx="90" cy="940" r="6"/>
  </g>
  <rect x="0" y="1268" width="750" height="66" fill="#f0b57a"/>
  <rect x="0" y="1268" width="750" height="16" fill="#ffe2b8"/>
</svg>`;

const bin = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 150">
  <rect x="8" y="14" width="164" height="124" rx="28" fill="#fff7ef" stroke="#f0c9a8" stroke-width="6"/>
  <rect x="22" y="30" width="136" height="92" rx="22" fill="#ffe8d2"/>
  <ellipse cx="90" cy="42" rx="48" ry="8" fill="#fff" opacity=".55"/>
</svg>`;

const tray = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 150">
  <rect x="8" y="12" width="664" height="126" rx="36" fill="#ffd7a8" stroke="#fff6ea" stroke-width="6"/>
  <rect x="28" y="30" width="624" height="90" rx="28" fill="#ffe9cc"/>
</svg>`;

const cat = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 120">
  <ellipse cx="78" cy="78" rx="46" ry="28" fill="#ffe0b8"/>
  <circle cx="112" cy="58" r="24" fill="#ffe0b8"/>
  <path d="M96 40l6-22 14 16z" fill="#ffe0b8"/>
  <path d="M118 38l16-20 4 20z" fill="#ffe0b8"/>
  <circle cx="106" cy="56" r="3" fill="#5a4038"/>
  <circle cx="122" cy="56" r="3" fill="#5a4038"/>
  <path d="M40 78c-18-4-28-18-22-30" fill="none" stroke="#ffe0b8" stroke-width="8" stroke-linecap="round"/>
</svg>`;

const dog = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 120">
  <ellipse cx="74" cy="78" rx="48" ry="28" fill="#f0c08a"/>
  <circle cx="112" cy="60" r="24" fill="#f0c08a"/>
  <ellipse cx="96" cy="48" rx="10" ry="16" fill="#e0a86e"/>
  <ellipse cx="128" cy="50" rx="10" ry="16" fill="#e0a86e"/>
  <circle cx="106" cy="58" r="3" fill="#5a4038"/>
  <circle cx="122" cy="58" r="3" fill="#5a4038"/>
  <ellipse cx="116" cy="70" rx="8" ry="5" fill="#e08984"/>
  <path d="M34 80c-16 2-24-10-18-22" fill="none" stroke="#f0c08a" stroke-width="8" stroke-linecap="round"/>
</svg>`;

for (const [id, svg] of Object.entries(foods)) png(svg, path.join(foodDir, id + '.png'), 256);
for (const [id, svg] of Object.entries(people)) png(svg, path.join(peopleDir, id + '.png'), 320);
png(stallBg, path.join(stallDir, 'bg.png'), 750);
png(bin, path.join(stallDir, 'bin.png'), 180);
png(tray, path.join(stallDir, 'tray.png'), 680);
png(cat, path.join(stallDir, 'cat.png'), 160);
png(dog, path.join(stallDir, 'dog.png'), 160);
console.log('cute assets ready');
