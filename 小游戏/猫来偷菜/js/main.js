/**
 * 猫来偷菜 · 主循环
 * 上方挂着要配的盘。大木桌铺满下半屏，配菜格在桌面上沿、猫的近处。点桌上的菜放到格子里，点格子可退回。
 * 某盘菜齐了立刻自动收走。配菜格满了且配不齐任何在场的盘，这一局失败。
 * 猫只偷它爱吃的烤串、小龙虾、烤冷面。对局用拆开的桌子、盘子、菜和猫素材拼出来；盯上后爪子伸上来，到点猫探身去叼那一格，菜飞到嘴边。
 * 点逗猫棒把猫引开几秒。引开期间可以安心配爱吃的菜。
 * 数据流：点桌上的菜 → 进配菜格 → 匹配在场的盘 → 自动收盘 → 格子满且配不齐则失败。
 * 没过第 1 关只开第 1 关；过了默认第 2 关；过了第 2 关才能选第 2 或第 3 关。
 */
(function (root) {
  var platform = root.NMS_PLATFORM;
  var ads = root.NMS_ADS;
  var levelsApi = root.NMS_LEVELS;
  var config = root.NMS_CONFIG;
  var ITEMS = levelsApi.ITEMS;
  var LEVELS = levelsApi.LEVELS;

  var SAVE_KEY = 'mao_save_v1';
  var canvas = platform.createCanvas();
  var ctx = canvas.getContext('2d');
  var sys = platform.getSystemInfo();
  var dpr = sys.pixelRatio || 1;
  var viewW = sys.windowWidth;
  var viewH = sys.windowHeight;
  var scale = Math.min(viewW / config.designWidth, viewH / config.designHeight);
  var offsetX = (viewW - config.designWidth * scale) / 2;
  var offsetY = (viewH - config.designHeight * scale) / 2;

  var foodImg = {};
  var stallImg = {};
  var assetsReady = false;
  var save = loadSave();
  var scene = 'home';
  var buttons = [];
  var toast = { text: '', until: 0 };
  var mockAd = null;
  var play = null;
  var lastTs = 0;

  function loadSave() {
    var data = platform.storageGet(SAVE_KEY, null) || {};
    var unlocked = Math.min(LEVELS.length, Math.max(1, data.unlocked || 1));
    var stars = data.stars || {};
    return {
      unlocked: unlocked,
      cleared1: !!(data.cleared1 || unlocked > 1 || stars[1]),
      cleared2: !!(data.cleared2 || unlocked > 2 || stars[2]),
      stars: stars,
      mute: !!data.mute,
      tutorialDone: !!data.tutorialDone,
      wins: data.wins || 0,
      money: data.money || 0
    };
  }

  function persist() {
    platform.storageSet(SAVE_KEY, save);
  }

  function loadOne(src, bucket, key) {
    var img = platform.createImage();
    img.onload = function () { img._ok = true; };
    img.onerror = function () { img._fail = true; };
    img.src = src;
    bucket[key] = img;
  }

  function loadAssets() {
    var id;
    for (id in ITEMS) loadOne(ITEMS[id].img + '?v=cat2', foodImg, id);
    // 对局用拆开的小素材拼场景，猫、爪子、盘子和菜各自活动。
    loadOne('assets/stall/ui-play/sprites/bg.png?v=spr1', stallImg, 'bg');
    loadOne('assets/stall/ui-play/sprites/plate.png?v=spr1', stallImg, 'plate');
    loadOne('assets/stall/ui-play/sprites/cat-peek.png?v=spr1', stallImg, 'catPeek');
    loadOne('assets/stall/ui-play/sprites/paw-one.png?v=spr1', stallImg, 'pawOne');
    loadOne('assets/stall/ui-play/sprites/paw-left.png?v=spr1', stallImg, 'pawLeft');
    loadOne('assets/stall/ui-play/sprites/paw-right.png?v=spr1', stallImg, 'pawRight');
    loadOne('assets/stall/ui-play/sprites/cat-steal-1.png?v=spr1', stallImg, 'steal1');
    loadOne('assets/stall/ui-play/sprites/cat-steal-2.png?v=spr1', stallImg, 'steal2');
    loadOne('assets/stall/ui-play/sprites/cat-steal-3.png?v=spr1', stallImg, 'steal3');
    loadOne('assets/stall/ui-play/sprites/cat-steal-4.png?v=spr1', stallImg, 'steal4');
    loadOne('assets/stall/ui-play/sprites/cat-steal-5.png?v=spr1', stallImg, 'steal5');
    for (id in ITEMS) loadOne('assets/stall/ui-play/sprites/dish-' + id + '.png?v=spr1', stallImg, 'dish_' + id);
    assetsReady = true;
  }

  function resize() {
    sys = platform.getSystemInfo();
    dpr = sys.pixelRatio || 1;
    viewW = sys.windowWidth;
    viewH = sys.windowHeight;
    canvas.width = Math.floor(viewW * dpr);
    canvas.height = Math.floor(viewH * dpr);
    if (canvas.style) {
      canvas.style.width = viewW + 'px';
      canvas.style.height = viewH + 'px';
    }
    scale = Math.min(viewW / config.designWidth, viewH / config.designHeight);
    offsetX = (viewW - config.designWidth * scale) / 2;
    offsetY = (viewH - config.designHeight * scale) / 2;
  }

  function beep(freq, dur) {
    if (save.mute) return;
    try {
      var AC = root.AudioContext || root.webkitAudioContext;
      if (!AC && typeof wx !== 'undefined' && wx.createWebAudioContext) {
        var wxCtx = wx.createWebAudioContext();
        var o = wxCtx.createOscillator();
        var g = wxCtx.createGain();
        o.frequency.value = freq;
        g.gain.value = 0.04;
        o.connect(g);
        g.connect(wxCtx.destination);
        o.start();
        o.stop(wxCtx.currentTime + dur);
        return;
      }
      if (!AC) return;
      if (!root.__nmsAudio) root.__nmsAudio = new AC();
      var ac = root.__nmsAudio;
      var osc = ac.createOscillator();
      var gain = ac.createGain();
      osc.frequency.value = freq;
      gain.gain.value = 0.04;
      osc.connect(gain);
      gain.connect(ac.destination);
      osc.start();
      osc.stop(ac.currentTime + dur);
    } catch (e) {}
  }

  function showToast(text) {
    toast.text = text;
    toast.until = Date.now() + 1800;
  }

  function hit(x, y, b) {
    return x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h;
  }

  function addBtn(id, x, y, w, h, extra) {
    var b = { id: id, x: x, y: y, w: w, h: h };
    if (extra) {
      for (var k in extra) b[k] = extra[k];
    }
    buttons.push(b);
    return b;
  }

  function roundRect(x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function fillRound(x, y, w, h, r, color) {
    ctx.fillStyle = color;
    roundRect(x, y, w, h, r);
    ctx.fill();
  }

  function strokeRound(x, y, w, h, r, color, width) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width || 3;
    roundRect(x, y, w, h, r);
    ctx.stroke();
  }

  function text(str, x, y, size, color, align) {
    ctx.fillStyle = color || '#fff';
    ctx.font = 'bold ' + size + 'px sans-serif';
    ctx.textAlign = align || 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(str, x, y);
  }

  function textFit(str, x, y, size, color, maxW, align) {
    var s = size;
    ctx.font = 'bold ' + s + 'px sans-serif';
    while (s > 12 && ctx.measureText(str).width > maxW) {
      s -= 1;
      ctx.font = 'bold ' + s + 'px sans-serif';
    }
    text(str, x, y, s, color, align);
  }

  function drawCover(img, x, y, w, h, r) {
    if (!img || !img._ok || !img.width) return false;
    ctx.save();
    ctx.imageSmoothingEnabled = true;
    roundRect(x, y, w, h, r || 10);
    ctx.clip();
    var scaleImg = Math.max(w / img.width, h / img.height);
    var dw = img.width * scaleImg;
    var dh = img.height * scaleImg;
    ctx.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh);
    ctx.restore();
    return true;
  }

  function drawSprite(img, x, y, w, h) {
    if (!img || !img._ok || !img.width) return false;
    ctx.imageSmoothingEnabled = true;
    var fit = Math.min(w / img.width, h / img.height);
    var dw = img.width * fit;
    var dh = img.height * fit;
    ctx.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh);
    return true;
  }

  // 单张猫图用走路起伏、呼吸和朝向把动作做活，避免整只猫平移发僵。
  function drawLivingCat(img, x, y, w, h, opt) {
    opt = opt || {};
    var t = opt.t == null ? Date.now() / 1000 : opt.t;
    var mode = opt.mode || 'idle';
    var face = opt.face == null ? 1 : opt.face;
    var step = Math.sin(t * (mode === 'walk' ? 8.4 : 2.2));
    var bob = 0;
    var rot = 0;
    var sx = 1;
    var sy = 1;
    if (mode === 'walk') {
      bob = -Math.abs(step) * Math.max(8, h * 0.08);
      rot = step * 0.055;
      sy = 1 - Math.abs(step) * 0.05;
      sx = 1 + Math.abs(step) * 0.035;
    } else if (mode === 'watch') {
      bob = Math.sin(t * 7.5) * 3;
      rot = 0.07 + Math.sin(t * 4.2) * 0.035;
      sx = 1.03;
    } else if (mode === 'away') {
      bob = -Math.abs(Math.sin(t * 9.2)) * Math.max(10, h * 0.1);
      rot = Math.sin(t * 9.2) * 0.08;
      sy = 1 + Math.abs(Math.sin(t * 9.2)) * 0.04;
    } else if (mode === 'steal') {
      bob = -6;
      rot = 0.12;
      sx = 1.08;
    } else {
      bob = Math.sin(t * 2.1) * 4;
      sy = 1 + Math.sin(t * 2.1) * 0.025;
      sx = 1 - Math.sin(t * 2.1) * 0.015;
      rot = Math.sin(t * 1.15) * 0.02;
    }
    ctx.save();
    ctx.translate(x + w / 2, y + h + bob);
    ctx.rotate(rot);
    ctx.scale(face < 0 ? -sx : sx, sy);
    ctx.globalAlpha = 0.22;
    ctx.fillStyle = '#1a100c';
    ctx.beginPath();
    ctx.ellipse(0, 4, w * 0.28, 10, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1;
    if (!drawSprite(img, -w / 2, -h, w, h)) {
      fillRound(-40, -h + 24, 80, 52, 18, '#e8842a');
    }
    ctx.restore();
    return true;
  }

  function stallSprite(key) {
    var img = stallImg[key];
    return img && img._ok ? img : null;
  }

  // 五盘桌子上沿配菜盘。平常、盯梢、偷菜都对这五个盘子。
  var POSE_PLATES = [
    { x: 50, y: 824, w: 114, h: 72 },
    { x: 191, y: 824, w: 114, h: 72 },
    { x: 331, y: 824, w: 114, h: 72 },
    { x: 470, y: 824, w: 114, h: 72 },
    { x: 610, y: 824, w: 114, h: 72 }
  ];

  var PLATE_CENTERS = [
    { cx: 95.1, cy: 858.5 },
    { cx: 236.3, cy: 857.9 },
    { cx: 375.7, cy: 857.9 },
    { cx: 515.6, cy: 857.2 },
    { cx: 654.9, cy: 857.9 }
  ];

  var PLATE_SPRITE = { x: 298.2, y: 809.6, w: 155.6, h: 104.2 };

  var CAT_PEEK = { x: 207.7, y: 577.1, w: 340.5, h: 184.3 };
  var CAT_STEAL = {
    1: { x: 115.2, y: 553.0, w: 367.2, h: 249.5 },
    2: { x: 149.7, y: 556.9, w: 339.8, h: 240.4 },
    3: { x: 206.4, y: 597.3, w: 404.3, h: 229.9 },
    4: { x: 233.7, y: 596.7, w: 318.4, h: 219.5 },
    5: { x: 227.9, y: 582.3, w: 380.2, h: 226.0 }
  };
  var PAW_BOX = {
    one: { x: 230.5, y: 719.8, w: 79.4, h: 53.4 },
    left: { x: 210.9, y: 717.2, w: 74.9, h: 48.9 },
    right: { x: 469.4, y: 714.5, w: 74.2, h: 48.9 }
  };

  // 偷盘时嘴里叼菜的位置。菜从格子飞到这里。
  var STEAL_MOUTH = {
    1: { x: 234, y: 726, s: 92 },
    2: { x: 248, y: 726, s: 92 },
    3: { x: 376, y: 726, s: 92 },
    4: { x: 364, y: 726, s: 92 },
    5: { x: 372, y: 724, s: 92 }
  };

  var DISH_BOX = {
    chuan: { x: 8.5, y: 930.2, w: 160.8, h: 119.9 },
    fen: { x: 153.6, y: 941.2, w: 162.1, h: 108.1 },
    tofu: { x: 294.9, y: 948.4, w: 161.5, h: 100.3 },
    hulu: { x: 442.1, y: 929.5, w: 162.1, h: 117.2 },
    jian: { x: 556.0, y: 938.6, w: 162.1, h: 110.1 },
    mei: { x: 0.0, y: 1061.7, w: 194.0, h: 122.5 },
    leng: { x: 160.8, y: 1072.8, w: 162.1, h: 121.2 },
    yu: { x: 295.6, y: 1062.4, w: 162.1, h: 132.9 },
    xia: { x: 416.0, y: 1061.7, w: 211.6, h: 125.1 },
    bing: { x: 583.3, y: 1063.0, w: 161.5, h: 116.6 }
  };

  // 下面两排菜的点击范围。
  var POSE_TABLE = [
    { id: 'chuan', x: 36, y: 960, w: 130, h: 108 },
    { id: 'fen', x: 176, y: 960, w: 130, h: 108 },
    { id: 'tofu', x: 316, y: 960, w: 130, h: 108 },
    { id: 'hulu', x: 456, y: 960, w: 130, h: 108 },
    { id: 'jian', x: 596, y: 960, w: 120, h: 108 },
    { id: 'mei', x: 36, y: 1084, w: 130, h: 112 },
    { id: 'leng', x: 176, y: 1084, w: 130, h: 112 },
    { id: 'yu', x: 316, y: 1084, w: 130, h: 112 },
    { id: 'xia', x: 456, y: 1084, w: 130, h: 112 },
    { id: 'bing', x: 596, y: 1084, w: 120, h: 112 }
  ];

  function stealPoseIndex(slot, cap) {
    if (cap === 4) return [1, 2, 4, 5][slot] || 3;
    return Math.max(1, Math.min(5, slot + 1));
  }

  function posePlayOn() {
    return !!(stallImg.bg && stallImg.bg._ok);
  }

  function drawLaid(img, box, dx, dy) {
    if (!img || !img._ok || !box) return false;
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(img, box.x + (dx || 0), box.y + (dy || 0), box.w, box.h);
    return true;
  }

  function watchProgress() {
    if (!play || play.cat.mode !== 'watch') return 0;
    var total = play.catCfg.notice || 1;
    return 1 - Math.max(0, play.cat.watchLeft) / total;
  }

  function stealProgress() {
    if (!play || !play.stealFx) return 0;
    return Math.max(0, Math.min(1, (Date.now() - play.stealFx.startedAt) / 420));
  }

  function catBob() {
    return Math.sin(Date.now() / 420) * 3.2;
  }

  function drawPawSprite(img, box, amount) {
    if (!img || amount <= 0) return;
    var dy = (1 - amount) * 42;
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, 708, 750, 160);
    ctx.clip();
    ctx.globalAlpha = Math.min(1, amount * 1.4);
    drawLaid(img, box, 0, dy);
    ctx.restore();
  }

  // 桌子、盘子、菜、猫分开画。猫探头起伏，盯梢时爪子伸上来，偷菜时猫探身、菜飞到嘴边。
  function drawStallScene(opt) {
    opt = opt || {};
    var bg = stallSprite('bg');
    if (bg) {
      ctx.imageSmoothingEnabled = true;
      ctx.drawImage(bg, 0, 0, config.designWidth, config.designHeight);
    } else {
      ctx.fillStyle = '#1a1420';
      ctx.fillRect(0, 0, config.designWidth, config.designHeight);
      return;
    }

    var plateImg = stallSprite('plate');
    var i;
    if (plateImg) {
      for (i = 0; i < PLATE_CENTERS.length; i++) {
        drawLaid(plateImg, PLATE_SPRITE, PLATE_CENTERS[i].cx - (PLATE_SPRITE.x + PLATE_SPRITE.w / 2), PLATE_CENTERS[i].cy - (PLATE_SPRITE.y + PLATE_SPRITE.h / 2));
      }
    }

    if (play && opt.playfield) {
      var slots = traySlots(trayCap());
      var shown = visualTrayIds();
      slots.forEach(function (slot, t) {
        var stolenHere = play.stealFx && play.stealFx.slot === t;
        var placingHere = play.placeFx && play.placeFx.slot === t;
        if (shown[t] && !stolenHere && !placingHere) {
          var icon = Math.min(slot.w, slot.h) - 16;
          drawFoodIcon(shown[t], slot.x + (slot.w - icon) / 2, slot.y + (slot.h - icon) / 2, icon);
        }
      });
    }

    var motion = catBob();
    var stealOn = !!(play && play.stealFx && opt.playfield);
    if (stealOn) {
      var poseIndex = stealPoseIndex(play.stealFx.slot, trayCap());
      var stealImg = stallSprite('steal' + poseIndex) || stallSprite('catPeek');
      var stealBox = CAT_STEAL[poseIndex] || CAT_PEEK;
      var plate = traySlotBox(play.stealFx.slot);
      var u = stealProgress();
      var lunge = Math.sin(Math.min(1, u) * Math.PI);
      var dx = ((plate.x + plate.w / 2) - 375) * 0.06 * lunge;
      var dy = 16 * lunge + motion * 0.3;
      drawLaid(stealImg, stealBox, dx, dy);
    } else {
      var peek = stallSprite('catPeek');
      var sink = 0;
      var rise = 0;
      if (play && opt.playfield) {
        if (play.cat.mode === 'away') sink = 62;
        else if (play.cat.mode === 'watch') rise = 8 + watchProgress() * 10;
      }
      drawLaid(peek, CAT_PEEK, 0, motion - rise + sink);
      if (play && opt.playfield && play.cat.mode !== 'away' && !play.stealFx) {
        var p = watchProgress();
        if (play.cat.mode === 'watch') {
          if (p < 0.42) drawPawSprite(stallSprite('pawOne'), PAW_BOX.one, Math.min(1, p / 0.42));
          else {
            drawPawSprite(stallSprite('pawLeft'), PAW_BOX.left, 1);
            drawPawSprite(stallSprite('pawRight'), PAW_BOX.right, Math.min(1, (p - 0.42) / 0.3));
          }
        }
      }
    }

    if (opt.dishes !== false) {
      POSE_TABLE.forEach(function (food) {
        var box = DISH_BOX[food.id];
        var img = stallSprite('dish_' + food.id);
        var usable = !play || !opt.playfield || stallHas(food.id);
        ctx.save();
        ctx.globalAlpha = usable ? 1 : 0.4;
        if (!drawLaid(img, box, 0, 0)) {
          drawFoodIcon(food.id, food.x + 20, food.y + 16, 72);
        }
        ctx.restore();
      });
    }
  }

  // 桌面铺满下半屏后，十个菜按两排摆在配菜格下面。
  var TABLE_FOODS = [
    { id: 'chuan', x: 16, y: 946, w: 142, h: 120 },
    { id: 'fen', x: 162, y: 950, w: 142, h: 112 },
    { id: 'tofu', x: 308, y: 950, w: 142, h: 112 },
    { id: 'hulu', x: 454, y: 946, w: 136, h: 120 },
    { id: 'jian', x: 594, y: 950, w: 140, h: 112 },
    { id: 'mei', x: 16, y: 1072, w: 142, h: 128 },
    { id: 'leng', x: 162, y: 1076, w: 142, h: 120 },
    { id: 'yu', x: 308, y: 1076, w: 142, h: 120 },
    { id: 'xia', x: 454, y: 1072, w: 136, h: 128 },
    { id: 'bing', x: 594, y: 1076, w: 140, h: 120 }
  ];

  var ORDER_PLATES = [
    { x: 48, y: 118, w: 214, h: 92 },
    { x: 279, y: 128, w: 204, h: 88 },
    { x: 512, y: 118, w: 205, h: 92 }
  ];

  function drawPlayBg() {
    drawStallScene({ playfield: true, dishes: true });
  }

  // 盖住底图里原来的菜和桌下格子，让木桌从桌沿一直铺到屏幕底。
  function drawPlayTable() {
    var top = 768;
    var g = ctx.createLinearGradient(0, top, 0, 1334);
    g.addColorStop(0, '#f0a24c');
    g.addColorStop(0.42, '#e08a38');
    g.addColorStop(1, '#c46828');
    ctx.fillStyle = g;
    ctx.fillRect(0, top, 750, 1334 - top);
    ctx.strokeStyle = 'rgba(132, 58, 16, 0.16)';
    ctx.lineWidth = 2;
    var y;
    for (y = top + 16; y < 1320; y += 26) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.bezierCurveTo(190, y + 7, 430, y - 6, 750, y + 2);
      ctx.stroke();
    }
    ctx.fillStyle = 'rgba(255, 214, 150, 0.16)';
    ctx.fillRect(0, top, 750, 10);
  }

  // 木桌盖住下半屏后，把猫头从底图裁回来，避免下巴被桌面切掉。
  function drawPlayCatHead() {
    var img = stallImg.posePeek;
    if (!img || !img._ok) return;
    ctx.save();
    ctx.beginPath();
    ctx.ellipse(375, 698, 118, 82, 0, 0, Math.PI * 2);
    ctx.clip();
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(img, 0, 0, config.designWidth, config.designHeight);
    ctx.restore();
  }

  function traySlotBox(slot) {
    var slots = traySlots(trayCap());
    return slots[slot] || slots[0];
  }

  function stallHas(id) {
    return play && play.stall.indexOf(id) >= 0;
  }

  function traySlots(cap) {
    // 五盘桌子固定。格子数不是 5 时，按左右把现有格子对到最近的盘子上。
    if (posePlayOn()) {
      var mapped = [];
      var i;
      for (i = 0; i < cap; i++) {
        var plateIndex = cap === 5 ? i : Math.round(i * 4 / Math.max(1, cap - 1));
        mapped.push(POSE_PLATES[plateIndex] || POSE_PLATES[0]);
      }
      return mapped;
    }
    // 配菜格放在桌面上沿，挨着猫。
    var bandY = 838;
    var bandH = 88;
    var slots = [];
    var i;
    var gap = 10;
    var totalW = 690;
    var slotW = Math.floor((totalW - gap * (cap - 1)) / cap);
    var start = Math.floor((750 - (slotW * cap + gap * (cap - 1))) / 2);
    for (i = 0; i < cap; i++) {
      slots.push({ x: start + i * (slotW + gap), y: bandY, w: slotW, h: bandH });
    }
    return slots;
  }

  function homeCatMotion(t) {
    var cycle = t % 9.2;
    if (cycle < 3.4) {
      return { x: 150 + cycle * 72, face: 1, mode: 'walk' };
    }
    if (cycle < 4.6) {
      return { x: 395, face: 1, mode: 'watch' };
    }
    if (cycle < 8.0) {
      return { x: 395 - (cycle - 4.6) * 72, face: -1, mode: 'walk' };
    }
    return { x: 150, face: 1, mode: 'idle' };
  }

  function drawBg() {
    drawStallScene({ playfield: false, dishes: true });
    var shade = ctx.createLinearGradient(0, 280, 0, config.designHeight);
    shade.addColorStop(0, 'rgba(28, 16, 12, 0)');
    shade.addColorStop(1, 'rgba(28, 16, 12, 0.28)');
    ctx.fillStyle = shade;
    ctx.fillRect(0, 280, config.designWidth, config.designHeight - 280);
  }

  function panel(x, y, w, h, r) {
    fillRound(x, y + 3, w, h, r || 22, 'rgba(48, 24, 16, 0.18)');
    fillRound(x, y, w, h, r || 22, 'rgba(255, 246, 236, 0.95)');
    strokeRound(x, y, w, h, r || 22, '#e4b48a', 2);
  }

  function drawBtn(b, label, bg, fg) {
    fillRound(b.x, b.y + 4, b.w, b.h, 22, 'rgba(48, 24, 16, 0.22)');
    fillRound(b.x, b.y, b.w, b.h, 22, bg);
    fillRound(b.x + 10, b.y + 6, b.w - 20, 10, 6, 'rgba(255,255,255,0.22)');
    textFit(label, b.x + b.w / 2, b.y + b.h / 2 + 1, 28, fg || '#fff8f2', b.w - 20);
  }

  function pulseOn() {
    return 0.72 + 0.28 * Math.sin(Date.now() / 180);
  }

  function itemName(id) {
    return ITEMS[id] ? ITEMS[id].name : id;
  }

  function itemPrice(id) {
    return ITEMS[id] ? ITEMS[id].price : 0;
  }

  function orderPrice(order) {
    var sum = 0;
    for (var i = 0; i < order.length; i++) sum += itemPrice(order[i]);
    return sum;
  }

  function countMap(list) {
    var map = {};
    list.forEach(function (id) { map[id] = (map[id] || 0) + 1; });
    return map;
  }

  function canFill(tray, order) {
    var have = countMap(tray);
    var need = countMap(order);
    for (var id in need) {
      if ((have[id] || 0) < need[id]) return false;
    }
    return true;
  }

  function takeFromTray(order) {
    order.forEach(function (id) {
      var i = play.tray.indexOf(id);
      if (i >= 0) play.tray.splice(i, 1);
    });
  }

  function trayCap() {
    return play.trayMax + play.trayBonus;
  }

  function likedOnTray() {
    var found = [];
    play.tray.forEach(function (id, slot) {
      if (play.liked.indexOf(id) >= 0) found.push({ id: id, slot: slot });
    });
    return found;
  }

  function isLiked(id) {
    return play.liked.indexOf(id) >= 0;
  }

  function defaultLevel() {
    if (!save.cleared1) return 1;
    if (!save.cleared2) return 2;
    return 3;
  }

  function cloneDish(d, idx) {
    return {
      uid: idx,
      name: d.name,
      order: d.order.slice()
    };
  }

  function fillBoard() {
    while (play.board.length < play.boardMax && play.pending.length) {
      play.board.push(play.pending.shift());
    }
  }

  function startLevel(id) {
    var lv = LEVELS[id - 1];
    play = {
      levelId: id,
      title: lv.title,
      tag: lv.tag,
      trayMax: lv.tray,
      trayBonus: 0,
      boardMax: lv.board,
      stall: lv.stall.slice(),
      liked: lv.liked.slice(),
      catCfg: lv.cat,
      pending: lv.dishes.map(cloneDish),
      board: [],
      tray: [],
      done: 0,
      total: lv.dishes.length,
      earned: 0,
      stolen: 0,
      hintUntil: 0,
      paused: false,
      revived: false,
      startedAt: Date.now(),
      elapsed: 0,
      guide: id === 1 && !save.tutorialDone,
      guideStep: 0,
      cat: {
        mode: 'idle',
        watchLeft: 0,
        awayLeft: 0,
        coolLeft: 0,
        target: null
      },
      stealFx: null,
      placeFx: null
    };
    fillBoard();
    scene = 'brief';
    beep(520, 0.08);
  }

  function confirmLevel() {
    if (!play || scene !== 'brief') return;
    play.startedAt = Date.now();
    scene = 'play';
  }

  function anyBoardFillable() {
    for (var i = 0; i < play.board.length; i++) {
      if (canFill(play.tray, play.board[i].order)) return true;
    }
    return false;
  }

  // 先收能配齐的盘，再看桌子是不是卡死。
  function settleBoard() {
    var changed = true;
    while (changed) {
      changed = false;
      for (var i = 0; i < play.board.length; i++) {
        var dish = play.board[i];
        if (!canFill(play.tray, dish.order)) continue;
        takeFromTray(dish.order);
        var pay = orderPrice(dish.order);
        play.earned += pay;
        save.money += pay;
        play.done += 1;
        play.board.splice(i, 1);
        fillBoard();
        showToast(dish.name + '配齐了  ¥' + pay);
        beep(740, 0.1);
        persist();
        changed = true;
        break;
      }
    }
    if (!play.board.length && !play.pending.length) {
      winLevel();
      return;
    }
    if (play.tray.length >= trayCap() && !anyBoardFillable()) {
      failLevel('配菜格满了，这盘配不上');
    }
  }

  function winLevel() {
    var stars = play.revived ? 2 : 3;
    if (play.stolen >= 2) stars = Math.min(stars, 2);
    if (play.stolen >= 4) stars = 1;
    var prev = save.stars[play.levelId] || 0;
    if (stars > prev) save.stars[play.levelId] = stars;
    if (play.levelId === 1) save.cleared1 = true;
    if (play.levelId === 2) save.cleared2 = true;
    if (play.levelId >= save.unlocked && play.levelId < LEVELS.length) {
      save.unlocked = play.levelId + 1;
    }
    save.wins += 1;
    save.tutorialDone = true;
    persist();
    scene = 'win';
    beep(880, 0.16);
    if (play.levelId > 1 && play.levelId % config.interstitialEvery === 0) {
      ads.showInterstitial(function () {});
    }
  }

  function failLevel(reason) {
    play.failReason = reason;
    scene = 'lose';
    beep(140, 0.2);
  }

  function startWatch() {
    var liked = likedOnTray();
    if (!liked.length) {
      play.cat.mode = 'idle';
      play.cat.target = null;
      return;
    }
    play.cat.mode = 'watch';
    play.cat.watchLeft = play.catCfg.notice;
    play.cat.target = liked[liked.length - 1];
    showToast('猫盯上了' + itemName(play.cat.target.id));
    beep(300, 0.08);
  }

  function stealNow() {
    var liked = likedOnTray();
    if (!liked.length) {
      play.cat.mode = 'idle';
      play.cat.target = null;
      return;
    }
    var pick = liked[liked.length - 1];
    if (play.cat.target) {
      for (var i = 0; i < liked.length; i++) {
        if (liked[i].slot === play.cat.target.slot && play.tray[liked[i].slot] === play.cat.target.id) {
          pick = liked[i];
          break;
        }
      }
    }
    var stolen = play.tray[pick.slot];
    var stolenBox = traySlotBox(pick.slot);
    // 先记下偷之前的格子，动画期间别的盘不要跟着往前挤。
    var layoutBefore = play.tray.slice();
    play.tray.splice(pick.slot, 1);
    play.stolen += 1;
    play.stealFx = {
      name: itemName(stolen),
      id: stolen,
      slot: pick.slot,
      box: { x: stolenBox.x, y: stolenBox.y, w: stolenBox.w, h: stolenBox.h },
      layoutBefore: layoutBefore,
      startedAt: Date.now(),
      until: Date.now() + 1600
    };
    play.cat.mode = 'idle';
    play.cat.target = null;
    showToast('猫叼走了' + itemName(stolen));
    beep(220, 0.16);
    settleBoard();
  }

  function lureCat() {
    if (!play || scene !== 'play') return;
    if (play.cat.coolLeft > 0) {
      showToast('逗猫棒还在收');
      return;
    }
    play.cat.mode = 'away';
    play.cat.awayLeft = play.catCfg.lure;
    play.cat.coolLeft = play.catCfg.cooldown;
    play.cat.watchLeft = 0;
    play.cat.target = null;
    showToast('猫去追逗猫棒了');
    beep(640, 0.1);
    if (play.guide && play.guideStep === 1) play.guideStep = 2;
  }

  function tickCat(dt) {
    if (play.stealFx && Date.now() > play.stealFx.until) play.stealFx = null;
    if (play.placeFx && Date.now() > play.placeFx.until) play.placeFx = null;
    if (play.cat.coolLeft > 0) play.cat.coolLeft = Math.max(0, play.cat.coolLeft - dt);

    if (play.guide && play.guideStep === 0) return;

    if (play.cat.mode === 'away') {
      play.cat.awayLeft -= dt;
      if (play.cat.awayLeft <= 0) {
        play.cat.mode = 'idle';
        play.cat.awayLeft = 0;
      }
      return;
    }

    var liked = likedOnTray();
    if (!liked.length) {
      play.cat.mode = 'idle';
      play.cat.target = null;
      play.cat.watchLeft = 0;
      return;
    }

    if (play.cat.mode !== 'watch') startWatch();
    play.cat.watchLeft -= dt;
    if (play.cat.watchLeft <= 0) stealNow();
  }

  function tickPlay(dt) {
    if (!play || play.paused || scene !== 'play' || mockAd) return;
    play.elapsed += dt;
    tickCat(dt);
  }

  function drawLobbyBg() {
    drawStallScene({ playfield: false, dishes: true });
    var shade = ctx.createLinearGradient(0, 860, 0, 1334);
    shade.addColorStop(0, 'rgba(28, 16, 12, 0)');
    shade.addColorStop(1, 'rgba(28, 16, 12, 0.72)');
    ctx.fillStyle = shade;
    ctx.fillRect(0, 860, 750, 474);
  }

  function startLabel() {
    if (!save.cleared1) return '开始第1关';
    if (!save.cleared2) return '继续第2关';
    return '挑战第3关';
  }

  function drawHome() {
    drawLobbyBg();
    fillRound(18, 22, 250, 64, 28, 'rgba(255, 246, 236, 0.94)');
    fillRound(30, 34, 40, 40, 20, '#f0b45a');
    text('¥', 50, 54, 22, '#8c3a32');
    text(String(save.money || 0), 86, 54, 26, '#8c3a32', 'left');

    addBtn('mute', 548, 26, 84, 56);
    fillRound(548, 26, 84, 56, 22, 'rgba(255, 246, 236, 0.94)');
    text(save.mute ? '静音' : '声音', 590, 54, 20, '#8c3a32');
    addBtn('settings', 644, 26, 84, 56);
    fillRound(644, 26, 84, 56, 22, 'rgba(255, 246, 236, 0.94)');
    text('设置', 686, 54, 20, '#8c3a32');

    fillRound(86, 104, 578, 118, 28, 'rgba(255, 246, 236, 0.94)');
    strokeRound(86, 104, 578, 118, 28, '#e4b48a', 3);
    text('猫来偷菜', 375, 146, 44, '#8c3a32');
    text('猫只偷它爱吃的，先引开再配', 375, 190, 22, '#8a6554');

    var progress = '还没过第1关，先走教学';
    if (save.cleared2) progress = '第2关已过，可以挑战第3关';
    else if (save.cleared1) progress = '第1关已过，下一关是第2关';
    fillRound(118, 236, 514, 44, 18, 'rgba(255, 246, 236, 0.88)');
    text(progress, 375, 258, 20, '#6a4638');

    addBtn('start', 125, 980, 500, 118);
    fillRound(125, 990, 500, 118, 36, 'rgba(28, 16, 12, 0.28)');
    fillRound(125, 980, 500, 118, 36, '#3f9a62');
    strokeRound(125, 980, 500, 118, 36, '#f6d48a', 6);
    text(startLabel(), 375, 1038, 40, '#fff8f2');

    var extras = [];
    if (save.cleared1) extras.push({ id: 'play2', label: save.cleared2 ? '再做第2关' : '去第2关', color: save.cleared2 ? '#3f7d78' : '#d4654a', fg: '#fff8f2' });
    if (save.cleared2) extras.push({ id: 'play3', label: '第3关', color: '#d4654a', fg: '#fff8f2' });
    extras.push({ id: 'tutorial', label: '再看教程', color: '#fff6ec', fg: '#8c3a32' });
    extras.push({ id: 'privacy', label: '说明', color: '#fff6ec', fg: '#8c3a32' });
    var extraW = extras.length >= 4 ? 156 : 180;
    var extraGap = 16;
    var extraTotal = extras.length * extraW + (extras.length - 1) * extraGap;
    var extraX = Math.floor((750 - extraTotal) / 2);
    extras.forEach(function (item, i) {
      var x = extraX + i * (extraW + extraGap);
      addBtn(item.id, x, 1120, extraW, 72);
      fillRound(x, 1120, extraW, 72, 22, item.color);
      textFit(item.label, x + extraW / 2, 1156, 22, item.fg, extraW - 16);
    });

    text('配齐就收，格子满了配不齐就停', 375, 1238, 20, '#f3e0cc');
  }

  function drawFoodIcon(id, x, y, size) {
    if (!drawSprite(foodImg[id], x, y, size, size)) {
      fillRound(x, y, size, size, 8, ITEMS[id] ? ITEMS[id].color : '#444');
      textFit(itemName(id), x + size / 2, y + size / 2, 14, '#fff', size - 6);
    }
  }

  // 桌上的菜垫一只椭圆盘，俯视木桌时仍看得出是圆盘子。
  function drawFoodPlate(cx, cy, rx, ry, usable) {
    ctx.save();
    ctx.globalAlpha = usable ? 1 : 0.42;
    ctx.fillStyle = 'rgba(72, 28, 10, 0.22)';
    ctx.beginPath();
    ctx.ellipse(cx + 2, cy + 7, rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#e4c39a';
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#fff7ec';
    ctx.beginPath();
    ctx.ellipse(cx, cy - 2, rx * 0.8, ry * 0.76, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#d2a57a';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.55)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(cx, cy - 3, rx * 0.8, ry * 0.76, 0, Math.PI * 1.05, Math.PI * 1.85);
    ctx.stroke();
    ctx.restore();
  }

  function strokeFoodPlate(cx, cy, rx, ry, color, width) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx + 4, ry + 3, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  function orderGroups(order) {
    var groups = [];
    var index = {};
    order.forEach(function (id) {
      if (index[id] == null) {
        index[id] = groups.length;
        groups.push({ id: id, count: 0 });
      }
      groups[index[id]].count += 1;
    });
    return groups;
  }

  function trayCount(id) {
    var n = 0;
    play.tray.forEach(function (item) { if (item === id) n += 1; });
    return n;
  }

  function briefLines() {
    return [
      { title: '配齐就收', color: '#3f8f62', body: '点桌上的菜放到桌面上沿的格子。对上某一盘就自动收走。' },
      { title: '猫只偷爱吃的', color: '#d4654a', body: '烤串、小龙虾、烤冷面会被盯上，青菜糖水它不碰。' },
      { title: '先引开再配', color: '#6d5a78', body: '猫盯上后点逗猫棒。配菜格满了又配不齐，这一局就停。' }
    ];
  }

  function drawBrief() {
    drawLobbyBg();
    ctx.fillStyle = 'rgba(28, 16, 12, 0.5)';
    ctx.fillRect(0, 0, 750, 1334);
    panel(55, 250, 640, 760, 28);
    text('第' + play.levelId + '关 · ' + play.tag, 375, 310, 32, '#8c3a32');
    textFit(play.title + '  ' + LEVELS[play.levelId - 1].blurb, 375, 356, 20, '#6a4638', 560);
    briefLines().forEach(function (row, i) {
      var y = 400 + i * 150;
      fillRound(95, y, 560, 132, 20, '#fff8f2');
      strokeRound(95, y, 560, 132, 20, '#e4b48a', 2);
      fillRound(115, y + 22, 168, 40, 14, row.color);
      text(row.title, 199, y + 42, 22, '#fff8f2');
      textFit(row.body, 375, y + 92, 20, '#6a4638', 500);
    });
    addBtn('brief_ok', 145, 880, 460, 84);
    drawBtn(buttons[buttons.length - 1], '确认，开始配菜', '#d4654a');
  }

  function playLayout() {
    return {
      ticketY: 118,
      statusY: 228,
      lureY: 262,
      trayY: 838,
      trayH: 88
    };
  }

  function drawGuideBar() {
    if (!play.guide || play.guideStep >= 3) return;
    var lines = [
      '教学 1/3  先点桌上的烤串，放到桌面上沿的格子',
      '教学 2/3  猫盯上烤串了，点逗猫棒把它引开',
      '教学 3/3  再点酸梅汤放进格子，这盘会自动收走'
    ];
    fillRound(28, 228, 694, 30, 14, '#f6d48a');
    textFit(lines[Math.min(play.guideStep, 2)], 375, 243, 17, '#6a3e22', 660);
  }

  function plateForTicket(i, n) {
    if (n <= 1) return ORDER_PLATES[1];
    if (n === 2) return i === 0 ? ORDER_PLATES[0] : ORDER_PLATES[2];
    return ORDER_PLATES[i] || ORDER_PLATES[1];
  }

  function drawTickets() {
    var n = Math.max(1, play.board.length);
    play.board.forEach(function (dish, i) {
      var plate = plateForTicket(i, n);
      var groups = orderGroups(dish.order);
      var icon = groups.length >= 3 ? 34 : 40;
      var totalW = 0;
      groups.forEach(function (g) { totalW += icon + (g.count > 1 ? 22 : 4); });
      var ix = plate.x + Math.max(8, (plate.w - totalW) / 2);
      var iy = plate.y + 18;
      groups.forEach(function (group) {
        drawFoodIcon(group.id, ix, iy, icon);
        if (trayCount(group.id) >= group.count) {
          ctx.fillStyle = 'rgba(95, 191, 122, 0.35)';
          roundRect(ix, iy, icon, icon, 10);
          ctx.fill();
        }
        if (isLiked(group.id)) {
          strokeRound(ix - 2, iy - 2, icon + 4, icon + 4, 12, '#d4654a', 3);
        }
        if (group.count > 1) {
          text('x' + group.count, ix + icon + 1, iy + icon / 2, 14, '#8c3a32', 'left');
          ix += icon + 22;
        } else {
          ix += icon + 4;
        }
      });
      textFit(dish.name, plate.x + plate.w / 2, plate.y + plate.h - 16, 13, '#8c3a32', plate.w - 20);
    });
  }

  function drawCatBar() {
    var status = '猫在对面探头';
    var color = '#fff4e4';
    if (play.cat.mode === 'away') {
      status = '猫去玩了  ' + Math.max(0, play.cat.awayLeft).toFixed(1) + '秒';
      color = '#d8ffd8';
    } else if (play.cat.mode === 'watch') {
      status = '猫要偷' + itemName(play.cat.target ? play.cat.target.id : 'chuan') + '  ' + Math.max(0, play.cat.watchLeft).toFixed(1) + '秒';
      color = '#ffd2c4';
    } else if (play.stealFx) {
      status = '猫伸爪叼走了' + play.stealFx.name;
      color = '#ffd2c4';
    } else {
      status = '配菜格里有它爱吃的，它才会伸爪';
    }
    if (!(play.guide && play.guideStep < 3)) {
      fillRound(86, 228, 578, 30, 14, 'rgba(28, 16, 12, 0.55)');
      textFit(status, 375, 243, 17, color, 540);
    }
    var lureReady = play.cat.mode === 'watch' || play.cat.coolLeft <= 0;
    addBtn('lure', 195, 262, 360, 46);
    drawBtn(buttons[buttons.length - 1], lureReady ? '逗猫棒，把猫引开' : '逗猫棒还在收', lureReady ? '#d4654a' : '#8d6a58');
    if (play.cat.mode === 'watch') {
      ctx.save();
      ctx.globalAlpha = pulseOn();
      strokeRound(195, 262, 360, 46, 22, '#f6d48a', 4);
      ctx.restore();
    }
  }

  function neededSet() {
    var map = {};
    play.board.forEach(function (dish) {
      dish.order.forEach(function (id) { map[id] = (map[id] || 0) + 1; });
    });
    play.tray.forEach(function (id) { map[id] = (map[id] || 0) - 1; });
    return map;
  }

  // 偷菜动画期间按偷之前的盘子摆菜。后面被自动收走的份会空出来，但别的盘不往前挤。
  function visualTrayIds() {
    var cap = trayCap();
    var ids = [];
    var t;
    if (!play.stealFx || !play.stealFx.layoutBefore) {
      for (t = 0; t < cap; t++) ids.push(play.tray[t] || null);
      return ids;
    }
    var remain = countMap(play.tray);
    var before = play.stealFx.layoutBefore;
    for (t = 0; t < cap; t++) {
      if (t === play.stealFx.slot) {
        ids.push(null);
        continue;
      }
      var id = before[t] || null;
      if (id && remain[id]) {
        ids.push(id);
        remain[id] -= 1;
      } else {
        ids.push(null);
      }
    }
    return ids;
  }

  function paintEmptyPlate(slot, wide) {
    var cx = slot.x + slot.w / 2;
    var cy = slot.y + slot.h / 2 + 2;
    var rx = slot.w * (wide ? 0.56 : 0.46);
    var ry = slot.h * (wide ? 0.54 : 0.40);
    ctx.fillStyle = '#f4ead8';
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#e2c8a4';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.stroke();
  }

  function drawStealFoodOverlay() {
    if (!play.stealFx || !play.stealFx.id) return;
    var poseIndex = stealPoseIndex(play.stealFx.slot, trayCap());
    var mouth = STEAL_MOUTH[poseIndex] || STEAL_MOUTH[3];
    var slot = play.stealFx.box || traySlotBox(play.stealFx.slot);
    var u = Math.max(0, Math.min(1, (Date.now() - play.stealFx.startedAt) / 520));
    var x = slot.x + slot.w / 2 + (mouth.x - (slot.x + slot.w / 2)) * u;
    var y = slot.y + slot.h / 2 + (mouth.y - (slot.y + slot.h / 2)) * u - Math.sin(u * Math.PI) * 36;
    var size = 56 + u * 28;
    drawFoodIcon(play.stealFx.id, x - size / 2, y - size / 2, size);
  }

  function drawPlaceFx() {
    if (!play.placeFx) return;
    var u = Math.max(0, Math.min(1, (Date.now() - play.placeFx.startedAt) / 260));
    var x = play.placeFx.x0 + (play.placeFx.x1 - play.placeFx.x0) * u;
    var y = play.placeFx.y0 + (play.placeFx.y1 - play.placeFx.y0) * u - Math.sin(u * Math.PI) * 28;
    drawFoodIcon(play.placeFx.id, x - 28, y - 28, 56);
  }

  function drawPlay() {
    var poseOn = posePlayOn();
    drawPlayBg();
    if (!poseOn) {
      drawPlayTable();
      drawPlayCatHead();
    }

    fillRound(16, 12, 250, 52, 18, 'rgba(255, 246, 236, 0.88)');
    text('第' + play.levelId + '关 · ' + play.tag, 32, 30, 18, '#8c3a32', 'left');
    var left = play.total - play.done;
    text('还差 ' + left + ' 盘', 32, 50, 15, '#6a4638', 'left');
    fillRound(548, 12, 186, 52, 18, 'rgba(255, 246, 236, 0.88)');
    text('¥' + play.earned, 710, 38, 22, '#c45c3a', 'right');

    drawTickets();
    drawGuideBar();
    drawCatBar();

    var need = neededSet();
    var hintOn = Date.now() < play.hintUntil;
    var tableFoods = poseOn ? POSE_TABLE : TABLE_FOODS;
    tableFoods.forEach(function (food) {
      var usable = stallHas(food.id);
      var cx = food.x + food.w / 2;
      var cy = food.y + food.h / 2 + 8;
      var rx = Math.min(food.w * 0.48, 68);
      var ry = rx * 0.58;
      var icon = Math.min(food.w, food.h) - 18;
      if (!poseOn) {
        drawFoodPlate(cx, cy, rx, ry, usable);
        ctx.save();
        ctx.globalAlpha = usable ? 1 : 0.38;
        drawFoodIcon(food.id, cx - icon / 2, cy - icon / 2 - 10, icon);
        ctx.restore();
      }
      if (!usable) return;
      addBtn('stall', food.x, food.y, food.w, food.h, { item: food.id });
      if (hintOn && need[food.id] > 0) {
        ctx.save();
        ctx.globalAlpha = pulseOn();
        strokeFoodPlate(cx, cy, rx, ry, '#f6d48a', 5);
        ctx.restore();
      }
      if (isLiked(food.id) && play.cat.mode === 'watch' && play.cat.target && play.cat.target.id === food.id) {
        strokeFoodPlate(cx, cy, rx, ry, '#d4654a', 4);
      }
    });

    var cap = trayCap();
    var slots = traySlots(cap);
    var shown = visualTrayIds();
    slots.forEach(function (slot, t) {
      addBtn('tray', slot.x, slot.y, slot.w, slot.h, { slot: t });
      if (!poseOn) {
        fillRound(slot.x, slot.y, slot.w, slot.h, 16, '#f6e6cc');
        strokeRound(slot.x, slot.y, slot.w, slot.h, 16, '#c48a58', 3);
      }
      if (shown[t] || (play.cat.mode === 'watch' && play.cat.target && play.cat.target.slot === t)) {
        if (play.cat.mode === 'watch' && play.cat.target && play.cat.target.slot === t) {
          strokeRound(slot.x, slot.y, slot.w, slot.h, 18, '#d4654a', 4);
        } else if (shown[t] && isLiked(shown[t]) && play.cat.mode === 'watch') {
          strokeRound(slot.x, slot.y, slot.w, slot.h, 18, '#d4654a', 3);
        }
      }
    });
    drawPlaceFx();
    drawStealFoodOverlay();

    fillRound(0, 1228, 750, 106, 0, 'rgba(48, 20, 14, 0.55)');
    addBtn('hint', 18, 1256, 168, 56);
    drawBtn(buttons[buttons.length - 1], '提示', '#3f7d78');
    addBtn('slot', 198, 1256, 168, 56);
    drawBtn(buttons[buttons.length - 1], '加位', '#6d5a78');
    addBtn('pause', 378, 1256, 168, 56);
    drawBtn(buttons[buttons.length - 1], '暂停', '#8d6a58');
    addBtn('home', 558, 1256, 174, 56);
    drawBtn(buttons[buttons.length - 1], '回首页', '#d4654a');
  }

  function drawPause() {
    drawPlay();
    ctx.fillStyle = 'rgba(28, 16, 12, 0.45)';
    ctx.fillRect(0, 0, 750, 1334);
    panel(95, 420, 560, 420, 26);
    text('暂停', 375, 500, 44, '#8c3a32');
    addBtn('resume', 175, 560, 400, 80);
    drawBtn(buttons[buttons.length - 1], '继续', '#d4654a');
    addBtn('home', 175, 670, 400, 80);
    drawBtn(buttons[buttons.length - 1], '回首页', '#6d5a78');
  }

  function drawWin() {
    drawBg();
    panel(70, 180, 610, 280, 26);
    var stars = save.stars[play.levelId] || 1;
    var allClear = play.levelId >= LEVELS.length;
    text(allClear ? '三关都配完了' : '这几盘配完了', 375, 240, 44, '#8c3a32');
    text('★'.repeat(stars) + '☆'.repeat(3 - stars), 375, 310, 48, '#e0a15a');
    text('本局收入 ¥' + play.earned + '  · 被偷 ' + play.stolen + ' 次', 375, 370, 22, '#6a4638');
    text('累计收入 ¥' + save.money, 375, 414, 26, '#c45c3a');
    addBtn('share', 175, 500, 400, 80);
    drawBtn(buttons[buttons.length - 1], '发给朋友来配', '#3f7d78');
    if (play.levelId < LEVELS.length) {
      addBtn('next', 175, 600, 400, 80);
      drawBtn(buttons[buttons.length - 1], '下一关', '#d4654a');
    }
    addBtn('home', 175, play.levelId < LEVELS.length ? 700 : 600, 400, 80);
    drawBtn(buttons[buttons.length - 1], '回首页', '#6d5a78');
  }

  function drawLose() {
    drawBg();
    panel(70, 200, 610, 250, 26);
    text('配菜卡住了', 375, 258, 44, '#8c3a32');
    text(play.failReason || '这盘配不上', 375, 318, 26, '#6a4638');
    text('配到第 ' + play.done + ' 盘，还差 ' + (play.total - play.done) + ' 盘', 375, 362, 22, '#6a4638');
    text('本局已入账 ¥' + play.earned + '，累计 ¥' + save.money, 375, 404, 22, '#c45c3a');
    if (!play.revived) {
      addBtn('revive', 175, 490, 400, 90);
      drawBtn(buttons[buttons.length - 1], '看广告复活', '#3f8f62');
    }
    addBtn('retry', 175, 610, 400, 80);
    drawBtn(buttons[buttons.length - 1], '重开本关', '#d4654a');
    addBtn('share', 175, 710, 400, 80);
    drawBtn(buttons[buttons.length - 1], '发给朋友来挑战', '#3f7d78');
    addBtn('home', 175, 810, 400, 80);
    drawBtn(buttons[buttons.length - 1], '回首页', '#6d5a78');
  }

  function drawSettings() {
    drawBg();
    panel(70, 120, 610, 90, 24);
    text('设置', 375, 165, 44, '#8c3a32');
    addBtn('mute', 175, 300, 400, 80);
    drawBtn(buttons[buttons.length - 1], save.mute ? '打开声音' : '关闭声音', '#8d6a58');
    addBtn('tutorial', 175, 410, 400, 80);
    drawBtn(buttons[buttons.length - 1], '再看教程', '#3f7d78');
    addBtn('reset', 175, 520, 400, 80);
    drawBtn(buttons[buttons.length - 1], '清空进度', '#d4654a');
    addBtn('home', 175, 630, 400, 80);
    drawBtn(buttons[buttons.length - 1], '返回', '#6d5a78');
    text('进度、收入和静音都存在本地', 375, 760, 22, '#f3e0cc');
  }

  function drawPrivacy() {
    drawBg();
    panel(70, 100, 610, 80, 24);
    text('隐私说明', 375, 140, 40, '#8c3a32');
    panel(48, 200, 654, 460, 24);
    var lines = [
      '本游戏本地保存进度、收入和静音。',
      '微信环境下可能使用分享和广告组件。',
      '激励视频需你主动点击才会播放。',
      '不看广告也能继续游戏。',
      '不收集身份证号等敏感信息。',
      '正式上线前请在后台完善隐私指引。'
    ];
    lines.forEach(function (line, i) {
      text(line, 375, 250 + i * 56, 24, '#6a4638');
    });
    addBtn('home', 175, 700, 400, 80);
    drawBtn(buttons[buttons.length - 1], '返回', '#6d5a78');
  }

  function drawMockAd() {
    if (!mockAd) return;
    ctx.fillStyle = 'rgba(0,0,0,0.78)';
    ctx.fillRect(0, 0, 750, 1334);
    fillRound(70, 380, 610, 480, 24, '#1c1c1c');
    if (mockAd.kind === 'interstitial') {
      text('模拟插屏广告', 375, 460, 36, '#fff');
      text('关卡结算插入', 375, 520, 24, '#ccc');
      text(mockAd.left > 0 ? ('剩余 ' + mockAd.left + ' 秒') : '可以关闭', 375, 590, 30, '#f1c40f');
      if (mockAd.left <= 0) {
        addBtn('mock_ok', 175, 680, 400, 80);
        drawBtn(buttons[buttons.length - 1], '关闭', '#1e8449');
      }
      return;
    }
    text('模拟激励视频', 375, 460, 36, '#fff');
    text(mockAd.reason, 375, 520, 24, '#ccc');
    text(mockAd.left > 0 ? ('剩余 ' + mockAd.left + ' 秒') : '可以领取奖励', 375, 590, 30, '#f1c40f');
    if (mockAd.left <= 0) {
      addBtn('mock_ok', 175, 660, 400, 80);
      drawBtn(buttons[buttons.length - 1], '领取奖励', '#1e8449');
    }
    addBtn('mock_cancel', 175, 760, 400, 70);
    drawBtn(buttons[buttons.length - 1], '关闭（不发奖）', '#555');
  }

  function drawToast() {
    if (Date.now() > toast.until || !toast.text) return;
    var toastY = scene === 'play' || scene === 'pause' ? 318 : 1048;
    fillRound(125, toastY, 500, 58, 18, '#d4654a');
    textFit(toast.text, 375, toastY + 29, 22, '#fff8f2', 470);
  }

  function render() {
    buttons = [];
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, viewW, viewH);
    ctx.fillStyle = '#1a1420';
    ctx.fillRect(0, 0, viewW, viewH);
    ctx.save();
    ctx.translate(offsetX, offsetY);
    ctx.scale(scale, scale);

    if (!assetsReady) {
      drawBg();
      text('正在摆盘…', 375, 640, 32, '#8c3a32');
    } else if (scene === 'home') drawHome();
    else if (scene === 'brief') drawBrief();
    else if (scene === 'play') drawPlay();
    else if (scene === 'pause') drawPause();
    else if (scene === 'win') drawWin();
    else if (scene === 'lose') drawLose();
    else if (scene === 'settings') drawSettings();
    else if (scene === 'privacy') drawPrivacy();

    drawToast();
    drawMockAd();
    ctx.restore();
  }

  function toDesign(clientX, clientY) {
    return {
      x: (clientX - offsetX) / scale,
      y: (clientY - offsetY) / scale
    };
  }

  function onTap(clientX, clientY) {
    var p = toDesign(clientX, clientY);
    for (var i = buttons.length - 1; i >= 0; i--) {
      if (!hit(p.x, p.y, buttons[i])) continue;
      handleBtn(buttons[i]);
      return;
    }
  }

  function watchAd(reason, onReward) {
    ads.showRewarded(reason, onReward, function (msg) {
      showToast(msg || '未获得奖励');
    });
  }

  function junkItems() {
    var useful = {};
    play.board.forEach(function (dish) {
      dish.order.forEach(function (id) { useful[id] = true; });
    });
    var junk = [];
    play.tray.forEach(function (id, slot) {
      if (!useful[id]) junk.push(slot);
    });
    return junk;
  }

  function handleBtn(b) {
    beep(600, 0.04);
    if (mockAd) {
      if (b.id === 'mock_ok' && mockAd.left <= 0) {
        var ok = mockAd.onReward;
        mockAd = null;
        if (ok) ok();
      } else if (b.id === 'mock_cancel') {
        var cancel = mockAd.onCancel;
        mockAd = null;
        if (cancel) cancel('未获得奖励');
      }
      return;
    }

    if (b.id === 'start') startLevel(defaultLevel());
    else if (b.id === 'play2') startLevel(2);
    else if (b.id === 'play3') startLevel(3);
    else if (b.id === 'brief_ok') confirmLevel();
    else if (b.id === 'settings') scene = 'settings';
    else if (b.id === 'privacy') scene = 'privacy';
    else if (b.id === 'home') { scene = 'home'; play = null; }
    else if (b.id === 'tutorial') {
      save.tutorialDone = false;
      persist();
      showToast('下一局第1关会再出提示');
    } else if (b.id === 'pause') {
      play.paused = true;
      scene = 'pause';
    } else if (b.id === 'resume') {
      play.paused = false;
      scene = 'play';
    } else if (b.id === 'lure' && scene === 'play') {
      lureCat();
    } else if (b.id === 'stall' && scene === 'play') {
      if (play.tray.length >= trayCap()) {
        showToast('配菜格满了，先退回或等收盘');
        settleBoard();
        return;
      }
      if (play.guide && play.guideStep === 0 && b.item !== 'chuan') {
        showToast('先拿烤串');
        return;
      }
      if (play.guide && play.guideStep === 1) {
        showToast('先点逗猫棒，把猫引开');
        return;
      }
      var dest = traySlotBox(play.tray.length);
      play.tray.push(b.item);
      play.placeFx = {
        id: b.item,
        slot: play.tray.length - 1,
        x0: b.x + b.w / 2,
        y0: b.y + b.h / 2,
        x1: dest.x + dest.w / 2,
        y1: dest.y + dest.h / 2,
        startedAt: Date.now(),
        until: Date.now() + 260
      };
      if (play.guide && play.guideStep === 0 && b.item === 'chuan') play.guideStep = 1;
      if (play.guide && play.guideStep === 2 && canFill(play.tray, play.board[0].order)) {
        play.guideStep = 3;
        save.tutorialDone = true;
        persist();
      }
      settleBoard();
    } else if (b.id === 'tray' && scene === 'play') {
      if (play.stealFx) return;
      if (play.tray[b.slot]) play.tray.splice(b.slot, 1);
      settleBoard();
    } else if (b.id === 'hint') {
      watchAd('提示现在还缺什么菜', function () {
        play.hintUntil = Date.now() + 4000;
        showToast('缺的菜已标黄');
      });
    } else if (b.id === 'slot') {
      if (play.trayBonus >= 1) {
        showToast('本关已经加过位');
        return;
      }
      watchAd('本关配菜格加一格', function () {
        play.trayBonus = 1;
        showToast('配菜格加了一格');
      });
    } else if (b.id === 'next') startLevel(play.levelId + 1);
    else if (b.id === 'retry') startLevel(play.levelId);
    else if (b.id === 'share') {
      var line = scene === 'lose'
        ? ('猫来偷菜第' + play.levelId + '关我倒在第' + play.done + '盘，你来？')
        : ('猫来偷菜第' + play.levelId + '关我配完了，你来？');
      platform.share(line);
      showToast('已准备分享文案');
    } else if (b.id === 'revive') {
      watchAd('复活并清掉桌上配不上的菜', function () {
        play.revived = true;
        var junk = junkItems();
        if (junk.length) {
          play.tray.splice(junk[junk.length - 1], 1);
        } else if (play.tray.length) {
          play.tray.pop();
        }
        play.cat.mode = 'away';
        play.cat.awayLeft = play.catCfg.lure;
        scene = 'play';
        play.paused = false;
        settleBoard();
      });
    } else if (b.id === 'mute') {
      save.mute = !save.mute;
      persist();
    } else if (b.id === 'reset') {
      save = {
        unlocked: 1,
        cleared1: false,
        cleared2: false,
        stars: {},
        mute: save.mute,
        tutorialDone: false,
        wins: 0,
        money: 0
      };
      persist();
      showToast('进度已清空');
    }
  }

  function loop(ts) {
    if (!lastTs) lastTs = ts;
    var dt = Math.min(0.05, (ts - lastTs) / 1000);
    lastTs = ts;
    if (mockAd && mockAd.left > 0) {
      mockAd.acc = (mockAd.acc || 0) + dt;
      if (mockAd.acc >= 1) {
        mockAd.acc = 0;
        mockAd.left -= 1;
      }
    }
    tickPlay(dt);
    render();
    var raf = root.requestAnimationFrame || function (fn) { return setTimeout(function () { fn(Date.now()); }, 16); };
    raf(loop);
  }

  ads.setMockHandler(function (reason, onReward, onCancel) {
    mockAd = { kind: 'rewarded', reason: reason, left: 3, onReward: onReward, onCancel: onCancel };
  });
  ads.setMockInterstitialHandler(function (done) {
    mockAd = { kind: 'interstitial', left: 2, onReward: done, onCancel: done };
  });

  loadAssets();
  resize();
  if (!platform.isWx) {
    window.addEventListener('resize', resize);
  }
  platform.onTouch(canvas, onTap);
  platform.showShareMenu();
  ads.init();
  loop(Date.now());
})(typeof GameGlobal !== 'undefined' ? GameGlobal : (typeof window !== 'undefined' ? window : this));
