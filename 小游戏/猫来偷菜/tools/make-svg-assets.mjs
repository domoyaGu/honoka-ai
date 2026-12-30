// 猫来偷菜 · 把摊位、菜品、客人画成游戏素材并导出透明 PNG。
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

for (const dir of [foodDir, peopleDir, stallDir]) fs.mkdirSync(dir, { recursive: true });

function png(svg, out, width) {
  const resvg = new Resvg(svg, { fitTo: { mode: 'width', value: width } });
  fs.writeFileSync(out, resvg.render().asPng());
}

const foods = {
  chuan: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <g fill="none" stroke="#6b3a18" stroke-width="6" stroke-linecap="round">
      <path d="M78 28v200"/><path d="M128 18v214"/><path d="M178 32v196"/>
    </g>
    <g stroke="#5a2a12" stroke-width="4">
      <rect x="54" y="48" width="48" height="40" rx="12" fill="#c45a28"/>
      <rect x="52" y="96" width="52" height="40" rx="12" fill="#a94420"/>
      <rect x="56" y="144" width="46" height="40" rx="12" fill="#d06a32"/>
      <rect x="104" y="40" width="50" height="42" rx="12" fill="#b84e24"/>
      <rect x="102" y="92" width="54" height="42" rx="12" fill="#c85c2a"/>
      <rect x="106" y="144" width="48" height="42" rx="12" fill="#9e3e1c"/>
      <rect x="154" y="54" width="48" height="40" rx="12" fill="#d07038"/>
      <rect x="152" y="102" width="52" height="40" rx="12" fill="#b44822"/>
      <rect x="156" y="150" width="46" height="40" rx="12" fill="#c45a28"/>
    </g>
    <g fill="#f0c080" opacity=".7">
      <ellipse cx="70" cy="62" rx="8" ry="5"/><ellipse cx="122" cy="54" rx="8" ry="5"/><ellipse cx="172" cy="68" rx="8" ry="5"/>
    </g>
  </svg>`,
  fen: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <ellipse cx="128" cy="168" rx="96" ry="52" fill="#c9843a" stroke="#7a4a1c" stroke-width="5"/>
    <ellipse cx="128" cy="150" rx="88" ry="46" fill="#f0c56a"/>
    <g fill="none" stroke="#d4923a" stroke-width="7" stroke-linecap="round">
      <path d="M58 142c28-24 52 18 84-6 22-16 40 8 58-4"/>
      <path d="M62 158c30-18 48 16 78-4 24-14 42 10 60-2"/>
      <path d="M70 174c26-14 46 12 74-2 20-10 36 8 50 0"/>
    </g>
    <ellipse cx="108" cy="138" rx="16" ry="12" fill="#fff4d2" stroke="#c9a15a" stroke-width="3"/>
    <path d="M150 124l16-18 8 22-18 8z" fill="#4f9a3c"/>
    <path d="M124 160l18-14 8 18-16 8z" fill="#3f8632"/>
  </svg>`,
  tofu: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <g stroke="#2a1a10" stroke-width="4">
      <rect x="42" y="70" width="78" height="70" rx="10" fill="#3b2a1c"/>
      <rect x="118" y="54" width="82" height="74" rx="10" fill="#4a3422"/>
      <rect x="70" y="124" width="86" height="76" rx="10" fill="#332418"/>
      <rect x="146" y="118" width="70" height="72" rx="10" fill="#43301e"/>
    </g>
    <g fill="#6a4a30" opacity=".55">
      <rect x="54" y="82" width="40" height="10" rx="4"/>
      <rect x="132" y="68" width="42" height="10" rx="4"/>
      <rect x="84" y="138" width="44" height="10" rx="4"/>
    </g>
    <circle cx="96" cy="108" r="8" fill="#d23a2c"/>
    <circle cx="168" cy="150" r="9" fill="#c43228"/>
    <path d="M58 168c10-16 22-8 18 8-12 2-20-2-18-8z" fill="#3f8a34"/>
  </svg>`,
  hulu: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <rect x="120" y="22" width="16" height="214" rx="8" fill="#c4924a" stroke="#7a5424" stroke-width="4"/>
    <g stroke="#8e1c24" stroke-width="4">
      <circle cx="128" cy="62" r="34" fill="#e23a42"/>
      <circle cx="128" cy="112" r="34" fill="#d4323c"/>
      <circle cx="128" cy="162" r="34" fill="#e23a42"/>
      <circle cx="128" cy="208" r="28" fill="#c92c36"/>
    </g>
    <g fill="#ffb0a8" opacity=".75">
      <ellipse cx="116" cy="50" rx="10" ry="7"/>
      <ellipse cx="116" cy="100" rx="10" ry="7"/>
      <ellipse cx="116" cy="150" rx="10" ry="7"/>
    </g>
  </svg>`,
  leng: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <rect x="36" y="70" width="184" height="124" rx="22" fill="#e0a84a" stroke="#8a5420" stroke-width="5"/>
    <rect x="52" y="86" width="152" height="92" rx="16" fill="#f0c56c"/>
    <path d="M68 128c28-28 70 24 112-8" fill="none" stroke="#c45a28" stroke-width="10" stroke-linecap="round"/>
    <ellipse cx="96" cy="118" rx="12" ry="9" fill="#4f9a3c"/>
    <circle cx="150" cy="142" r="10" fill="#d23a2c"/>
    <rect x="74" y="150" width="108" height="12" rx="6" fill="#d4843a" opacity=".7"/>
  </svg>`,
  mei: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <path d="M78 62h100l-12 156H90z" fill="#7a2436" stroke="#3e101a" stroke-width="5"/>
    <path d="M86 78h84l-6 46H92z" fill="#a33a4c"/>
    <ellipse cx="128" cy="62" rx="54" ry="16" fill="#b84a5c" stroke="#3e101a" stroke-width="4"/>
    <rect x="122" y="24" width="12" height="46" rx="6" fill="#f2f0e6" stroke="#8a8478" stroke-width="3"/>
    <circle cx="112" cy="104" r="12" fill="#e8f2f6" opacity=".8"/>
    <circle cx="142" cy="122" r="10" fill="#e8f2f6" opacity=".65"/>
  </svg>`,
  jian: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <ellipse cx="128" cy="150" rx="98" ry="58" fill="#d7a04a" stroke="#8a5420" stroke-width="5"/>
    <ellipse cx="128" cy="142" rx="84" ry="46" fill="#f0c878"/>
    <path d="M62 142c24-36 108-36 132 0-28 28-104 28-132 0z" fill="#f6d890"/>
    <ellipse cx="128" cy="136" rx="22" ry="16" fill="#4f9a3c"/>
    <rect x="96" y="148" width="64" height="12" rx="6" fill="#c44a2c"/>
  </svg>`,
  yu: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <rect x="86" y="36" width="84" height="184" rx="42" fill="#f0c43c" stroke="#8a6414" stroke-width="5"/>
    <g fill="none" stroke="#d4a024" stroke-width="4">
      <path d="M98 64c20 10 40 10 60 0"/><path d="M96 88c22 10 42 10 64 0"/>
      <path d="M96 112c22 10 42 10 64 0"/><path d="M96 136c22 10 42 10 64 0"/>
      <path d="M98 160c20 10 40 10 60 0"/><path d="M100 184c18 8 38 8 56 0"/>
    </g>
    <path d="M118 28h20l-10 20z" fill="#4f9a3c"/>
    <ellipse cx="112" cy="100" rx="8" ry="12" fill="#ffe9a0" opacity=".7"/>
  </svg>`,
  xia: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <g stroke="#7a1c18" stroke-width="4" fill="#e24a3c">
      <ellipse cx="128" cy="132" rx="46" ry="34"/>
      <ellipse cx="128" cy="168" rx="40" ry="26"/>
      <ellipse cx="128" cy="198" rx="30" ry="20"/>
      <path d="M96 118c-28-8-46-28-42-40 18 4 34 18 48 34z"/>
      <path d="M160 118c28-8 46-28 42-40-18 4-34 18-48 34z"/>
      <path d="M108 214c-8 16-4 26 8 28 4-12 6-20 10-28z"/>
      <path d="M148 214c8 16 4 26-8 28-4-12-6-20-10-28z"/>
    </g>
    <path d="M108 96c-18-28-10-52 6-62" fill="none" stroke="#7a1c18" stroke-width="4"/>
    <path d="M148 96c18-28 10-52-6-62" fill="none" stroke="#7a1c18" stroke-width="4"/>
    <circle cx="112" cy="124" r="5" fill="#2a1210"/>
    <circle cx="144" cy="124" r="5" fill="#2a1210"/>
    <path d="M104 150c16 10 32 10 48 0" fill="none" stroke="#f0a090" stroke-width="4"/>
  </svg>`,
  bing: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
    <ellipse cx="128" cy="168" rx="92" ry="50" fill="#5aa0c4" stroke="#2e6480" stroke-width="5"/>
    <ellipse cx="128" cy="150" rx="80" ry="42" fill="#d7f1f6"/>
    <g fill="#f4fcfe" stroke="#9ec9d6" stroke-width="3">
      <rect x="78" y="122" width="42" height="30" rx="8"/>
      <rect x="118" y="136" width="46" height="32" rx="8"/>
      <rect x="96" y="150" width="40" height="28" rx="8"/>
    </g>
    <path d="M78 128c24-22 76-22 100 0" fill="none" stroke="#a06638" stroke-width="8" stroke-linecap="round"/>
    <circle cx="150" cy="126" r="7" fill="#8a4e28"/>
  </svg>`
};

function person(opts) {
  const hair = opts.hair;
  const shirt = opts.shirt;
  const skin = opts.skin || '#f0c2a0';
  let backHair = '';
  let hairShape = `<path d="M78 118c4-62 140-62 144 0v18H78z" fill="${hair}"/>`;
  if (opts.style === 'bun') {
    hairShape = `<path d="M78 122c6-64 138-64 144 0v22H78z" fill="${hair}"/><circle cx="196" cy="62" r="28" fill="${hair}"/>`;
  } else if (opts.style === 'long') {
    backHair = `<path d="M68 150c2-78 162-78 164 0v120H68z" fill="${hair}"/>`;
    hairShape = `<path d="M86 124c8-54 120-54 128 0v18c-18-16-110-16-128 0z" fill="${hair}"/>`;
  } else if (opts.style === 'kid') {
    hairShape = `<path d="M84 120c6-56 126-56 132 0v16H84z" fill="${hair}"/><circle cx="86" cy="128" r="18" fill="${hair}"/><circle cx="214" cy="128" r="18" fill="${hair}"/>`;
  } else if (opts.style === 'helmet') {
    hairShape = `<path d="M70 128c6-70 154-70 160 0v10H70z" fill="#3d4a62"/><rect x="86" y="96" width="148" height="28" rx="10" fill="#5b6d8c"/>`;
  } else if (opts.style === 'cap') {
    hairShape = `<path d="M80 124c6-58 134-58 140 0v14H80z" fill="${hair}"/><path d="M68 112h184v22H68z" fill="#2f5f96"/><path d="M78 86h164v36H78z" fill="#3d78b8"/>`;
  } else if (opts.style === 'nurse') {
    hairShape = `<path d="M78 122c6-64 138-64 144 0v22H78z" fill="${hair}"/><rect x="118" y="48" width="84" height="36" rx="8" fill="#f4f7f8" stroke="#c5ced4" stroke-width="3"/><rect x="150" y="56" width="20" height="20" fill="#d64545"/>`;
  }
  const brows = opts.angry
    ? `<path d="M108 132l28 8" stroke="#3a2a22" stroke-width="5" stroke-linecap="round"/><path d="M192 132l-28 8" stroke="#3a2a22" stroke-width="5" stroke-linecap="round"/>`
    : '';
  const glasses = opts.glasses
    ? `<rect x="104" y="136" width="40" height="28" rx="8" fill="none" stroke="#2c3340" stroke-width="4"/><rect x="156" y="136" width="40" height="28" rx="8" fill="none" stroke="#2c3340" stroke-width="4"/><path d="M144 148h12" stroke="#2c3340" stroke-width="4"/>`
    : '';
  const extra = opts.extra || '';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 360">
    <path d="M40 250c20-40 200-40 220 0v90H40z" fill="${shirt}"/>
    ${backHair}
    <rect x="128" y="214" width="44" height="40" rx="14" fill="${skin}"/>
    <ellipse cx="150" cy="156" rx="68" ry="74" fill="${skin}" stroke="#8a5a40" stroke-width="4"/>
    <ellipse cx="78" cy="160" rx="14" ry="18" fill="${skin}" stroke="#8a5a40" stroke-width="3"/>
    <ellipse cx="222" cy="160" rx="14" ry="18" fill="${skin}" stroke="#8a5a40" stroke-width="3"/>
    ${hairShape}
    ${brows}
    <circle cx="124" cy="154" r="8" fill="#2a211c"/>
    <circle cx="176" cy="154" r="8" fill="#2a211c"/>
    <circle cx="127" cy="151" r="2.5" fill="#fff"/>
    <circle cx="179" cy="151" r="2.5" fill="#fff"/>
    <path d="M128 186c14 14 30 14 44 0" fill="none" stroke="#b45a52" stroke-width="5" stroke-linecap="round"/>
    ${glasses}
    ${extra}
  </svg>`;
}

const people = {
  student: person({ hair: '#2c2826', shirt: '#3d78c4', style: 'short', extra: '<path d="M92 250c8 30 8 50 4 70" stroke="#2a4e80" stroke-width="10"/>' }),
  auntie: person({ hair: '#5a3a2c', shirt: '#c4545c', style: 'bun', extra: '<circle cx="78" cy="176" r="5" fill="#e0b040"/><circle cx="222" cy="176" r="5" fill="#e0b040"/>' }),
  kid: person({ hair: '#3a2c24', shirt: '#e0a43c', style: 'kid', skin: '#f6d0ae' }),
  rush: person({ hair: '#241e1c', shirt: '#c44538', style: 'short', angry: true }),
  girl: person({ hair: '#4a2c28', shirt: '#d46a92', style: 'long' }),
  worker: person({ hair: '#2c2a28', shirt: '#4a5568', style: 'short', glasses: true }),
  regular: person({ hair: '#4a382c', shirt: '#3f8a62', style: 'short' }),
  runner: person({ hair: '#2a2422', shirt: '#2f9aa4', style: 'cap' }),
  cutkid: person({ hair: '#3a2a22', shirt: '#e07838', style: 'kid', skin: '#f6d0ae' }),
  rider: person({ hair: '#2a2422', shirt: '#e0b43c', style: 'helmet' }),
  streamer: person({ hair: '#7a3a58', shirt: '#7a4cb0', style: 'long', extra: '<rect x="196" y="230" width="28" height="46" rx="6" fill="#2c3340"/>' }),
  family: person({ hair: '#4a342c', shirt: '#4d74b0', style: 'short' }),
  nurse: person({ hair: '#3a322e', shirt: '#e8eef2', style: 'nurse' }),
  drunk: person({ hair: '#4a3a30', shirt: '#6a5048', style: 'short', extra: '<circle cx="108" cy="176" r="10" fill="#e09080" opacity=".7"/><circle cx="192" cy="176" r="10" fill="#e09080" opacity=".7"/>' })
};

const stallBg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 750 1334">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#141a33"/>
      <stop offset="1" stop-color="#2a3358"/>
    </linearGradient>
    <linearGradient id="wood" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#c4894e"/>
      <stop offset="1" stop-color="#8a542c"/>
    </linearGradient>
  </defs>
  <rect width="750" height="1334" fill="url(#sky)"/>
  <circle cx="620" cy="92" r="42" fill="#f3e2b0"/>
  <g>
    <rect x="24" y="168" width="150" height="92" fill="#6d342c"/>
    <polygon points="12,168 186,168 168,142 30,142" fill="#b44936"/>
    <rect x="196" y="150" width="168" height="110" fill="#5c3040"/>
    <polygon points="184,150 376,150 358,122 202,122" fill="#a8443a"/>
    <rect x="392" y="176" width="140" height="84" fill="#6a3c2a"/>
    <polygon points="380,176 544,176 528,150 396,150" fill="#b55238"/>
    <rect x="556" y="160" width="164" height="100" fill="#543244"/>
    <polygon points="544,160 732,160 714,132 562,132" fill="#a0403c"/>
  </g>
  <path d="M40 78c180 70 490 70 670 0" fill="none" stroke="#e0b45a" stroke-width="5"/>
  <g fill="#d45338">
    <rect x="86" y="96" width="34" height="46" rx="12"/><rect x="196" y="108" width="34" height="46" rx="12"/>
    <rect x="306" y="114" width="34" height="46" rx="12"/><rect x="416" y="114" width="34" height="46" rx="12"/>
    <rect x="526" y="108" width="34" height="46" rx="12"/><rect x="636" y="96" width="34" height="46" rx="12"/>
  </g>
  <rect x="0" y="268" width="750" height="70" fill="#3a2418"/>
  <path d="M0 330h750v1004H0z" fill="url(#wood)"/>
  <path d="M0 330h750v36H0z" fill="#d7a066"/>
  <g stroke="#7a4a28" stroke-width="2" opacity=".35">
    <path d="M0 400h750"/><path d="M0 470h750"/><path d="M0 540h750"/><path d="M0 610h750"/>
    <path d="M0 680h750"/><path d="M0 750h750"/><path d="M0 820h750"/><path d="M0 890h750"/>
    <path d="M0 960h750"/><path d="M0 1030h750"/><path d="M0 1100h750"/><path d="M0 1170h750"/>
  </g>
  <rect x="0" y="1268" width="750" height="66" fill="#6a3e22"/>
  <rect x="0" y="1268" width="750" height="14" fill="#a86a3a"/>
</svg>`;

const bin = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 150">
  <rect x="6" y="10" width="168" height="130" rx="18" fill="#6d7c8c" stroke="#3e4a56" stroke-width="5"/>
  <rect x="18" y="24" width="144" height="104" rx="14" fill="#2f3a46"/>
  <rect x="18" y="24" width="144" height="18" fill="#8b9aaa" opacity=".45"/>
</svg>`;

const tray = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 150">
  <rect x="8" y="14" width="664" height="124" rx="28" fill="#b67a42" stroke="#6a3e1e" stroke-width="6"/>
  <rect x="26" y="30" width="628" height="92" rx="20" fill="#d29a58"/>
</svg>`;

for (const [id, svg] of Object.entries(foods)) {
  png(svg, path.join(foodDir, id + '.png'), 256);
}
for (const [id, svg] of Object.entries(people)) {
  png(svg, path.join(peopleDir, id + '.png'), 320);
}
png(stallBg, path.join(stallDir, 'bg.png'), 750);
png(bin, path.join(stallDir, 'bin.png'), 180);
png(tray, path.join(stallDir, 'tray.png'), 680);
console.log('svg assets ready');
