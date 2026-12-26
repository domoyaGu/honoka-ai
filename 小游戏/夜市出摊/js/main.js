/**
 * 夜市出摊 · 主循环
 * 你是摊主：看订单、点客人决定先做谁、从摊上拿货。托盘空位有限。
 * 所有未出餐的客人都在掉耐心；催单更快；改单中途换菜单；后面关会有人插队。
 * 失败可看激励视频复活；结算可插屏。看广告时停表。
 * 数据流：触摸 → 命中按钮/客人/食材 → 改 state → 重绘。
 */
(function (root) {
  var platform = root.NMS_PLATFORM;
  var ads = root.NMS_ADS;
  var levelsApi = root.NMS_LEVELS;
  var config = root.NMS_CONFIG;
  var ITEMS = levelsApi.ITEMS;
  var LEVELS = levelsApi.LEVELS;

  var SAVE_KEY = 'nms_save_v1';
  var canvas = platform.createCanvas();
  var ctx = canvas.getContext('2d');
  var sys = platform.getSystemInfo();
  var dpr = sys.pixelRatio || 1;
  var viewW = sys.windowWidth;
  var viewH = sys.windowHeight;
  var scale = Math.min(viewW / config.designWidth, viewH / config.designHeight);
  var offsetX = (viewW - config.designWidth * scale) / 2;
  var offsetY = (viewH - config.designHeight * scale) / 2;

  var save = loadSave();
  var scene = 'home';
  var buttons = [];
  var toast = { text: '', until: 0 };
  var mockAd = null;
  var play = null;
  var lastTs = 0;
  var selectedLevel = Math.min(save.unlocked, LEVELS.length);
  var STALL_JITTER = [
    [0, 0], [10, -8], [-8, 10], [6, 4],
    [-10, -4], [8, 8], [-4, -10], [12, 2],
    [4, -6], [-12, 6], [2, 10], [-6, -2]
  ];

  function loadSave() {
    var data = platform.storageGet(SAVE_KEY, null) || {};
    return {
      unlocked: data.unlocked || 1,
      stars: data.stars || {},
      mute: !!data.mute,
      tutorialDone: !!data.tutorialDone,
      wins: data.wins || 0,
      bestScore: data.bestScore || 0
    };
  }

  function persist() {
    platform.storageSet(SAVE_KEY, save);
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

  function text(str, x, y, size, color, align) {
    ctx.fillStyle = color || '#fff';
    ctx.font = 'bold ' + size + 'px sans-serif';
    ctx.textAlign = align || 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(str, x, y);
  }

  function textFit(str, x, y, size, color, maxW) {
    var s = size;
    ctx.font = 'bold ' + s + 'px sans-serif';
    while (s > 14 && ctx.measureText(str).width > maxW) {
      s -= 1;
      ctx.font = 'bold ' + s + 'px sans-serif';
    }
    text(str, x, y, s, color);
  }

  function drawBg() {
    var g = ctx.createLinearGradient(0, 0, 0, config.designHeight);
    g.addColorStop(0, '#1a0f0a');
    g.addColorStop(0.45, '#3b1d12');
    g.addColorStop(1, '#120b08');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, config.designWidth, config.designHeight);
    ctx.fillStyle = 'rgba(255, 170, 60, 0.10)';
    for (var i = 0; i < 8; i++) {
      ctx.beginPath();
      ctx.arc(80 + i * 90, 90, 18, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function drawBtn(b, label, bg, fg) {
    fillRound(b.x, b.y, b.w, b.h, 16, bg);
    textFit(label, b.x + b.w / 2, b.y + b.h / 2, 30, fg || '#fff', b.w - 16);
  }

  function itemName(id) {
    return ITEMS[id] ? ITEMS[id].name : id;
  }

  function sameOrder(a, b) {
    if (a.length !== b.length) return false;
    var aa = a.slice().sort();
    var bb = b.slice().sort();
    for (var i = 0; i < aa.length; i++) if (aa[i] !== bb[i]) return false;
    return true;
  }

  function cloneCustomer(c) {
    return {
      name: c.name,
      order: c.order.slice(),
      patience: c.patience,
      maxPatience: c.patience,
      type: c.type,
      changeTo: c.changeTo ? c.changeTo.slice() : null,
      changed: false,
      served: false,
      calm: false
    };
  }

  function startLevel(id) {
    var lv = LEVELS[id - 1];
    play = {
      levelId: id,
      title: lv.title,
      trayMax: lv.tray,
      trayBonus: 0,
      stall: lv.stall.slice(),
      customers: lv.customers.map(cloneCustomer),
      cutIns: (lv.cutIns || []).map(function (ev) {
        return { after: ev.after, customer: cloneCustomer(ev.customer), done: false };
      }),
      selected: 0,
      tray: [],
      mistakes: 0,
      score: 0,
      hintUntil: 0,
      paused: false,
      revived: false,
      startedAt: Date.now(),
      elapsed: 0
    };
    selectedLevel = id;
    scene = save.tutorialDone || id > 1 ? 'play' : 'tutorial';
    beep(520, 0.08);
  }

  function waitingList() {
    var list = [];
    if (!play) return list;
    play.customers.forEach(function (c, i) {
      if (!c.served) list.push({ c: c, i: i });
    });
    return list;
  }

  function currentCustomer() {
    if (!play) return null;
    var c = play.customers[play.selected];
    if (c && !c.served) return c;
    var waiting = waitingList();
    if (!waiting.length) return null;
    play.selected = waiting[0].i;
    return waiting[0].c;
  }

  function trayCap() {
    return play.trayMax + play.trayBonus;
  }

  function neededSet() {
    var c = currentCustomer();
    var map = {};
    if (!c) return map;
    c.order.forEach(function (id) { map[id] = (map[id] || 0) + 1; });
    play.tray.forEach(function (id) { map[id] = (map[id] || 0) - 1; });
    return map;
  }

  function serve() {
    var c = currentCustomer();
    if (!c) return;
    if (!sameOrder(play.tray, c.order)) {
      play.mistakes += 1;
      showToast('单不对，客人摇头');
      beep(180, 0.12);
      return;
    }
    c.served = true;
    play.score += 20 + c.order.length * 8 + Math.max(0, Math.round(c.patience));
    play.tray = [];
    beep(740, 0.1);
    if (!waitingList().length) winLevel();
    else currentCustomer();
  }

  function winLevel() {
    var stars = 3;
    if (play.mistakes >= 1) stars = 2;
    if (play.mistakes >= 3) stars = 1;
    var prev = save.stars[play.levelId] || 0;
    if (stars > prev) save.stars[play.levelId] = stars;
    if (play.levelId >= save.unlocked && play.levelId < LEVELS.length) {
      save.unlocked = play.levelId + 1;
    }
    save.wins += 1;
    save.tutorialDone = true;
    if (play.score > (save.bestScore || 0)) save.bestScore = play.score;
    persist();
    scene = 'win';
    beep(880, 0.16);
    if (play.levelId > 1 && play.levelId % config.interstitialEvery === 0) {
      ads.showInterstitial(function () {});
    }
  }

  function failLevel(reason) {
    play.failReason = reason;
    play.tray = [];
    scene = 'lose';
    beep(140, 0.2);
  }

  function tickPlay(dt) {
    if (!play || play.paused || scene !== 'play' || mockAd) return;
    play.elapsed += dt;
    play.cutIns.forEach(function (ev) {
      if (ev.done || play.elapsed < ev.after) return;
      ev.done = true;
      play.customers.unshift(ev.customer);
      play.selected += 1;
      showToast(ev.customer.name + '插队了！');
      beep(320, 0.12);
    });

    var waiting = waitingList();
    for (var i = 0; i < waiting.length; i++) {
      var c = waiting[i].c;
      var drain = c.type === 'rush' && !c.calm ? 1.55 : 1;
      c.patience -= dt * drain;
      if (!c.changed && c.type === 'change' && c.patience < c.maxPatience * 0.55) {
        c.order = c.changeTo.slice();
        c.changed = true;
        showToast(c.name + '改口了！');
        beep(400, 0.1);
      }
      if (c.patience <= 0) {
        failLevel(c.name + '等不及走了');
        return;
      }
    }
  }

  function drawHome() {
    drawBg();
    text('夜市出摊', 375, 200, 72, '#ffd27a');
    text('你是摊主，先做谁的单你说了算', 375, 280, 28, '#f3d2b0');
    text('已解锁 ' + save.unlocked + ' / ' + LEVELS.length, 375, 340, 24, '#c9a27a');
    text('最高营业额 ' + (save.bestScore || 0), 375, 378, 22, '#c9a27a');
    addBtn('start', 175, 460, 400, 90);
    drawBtn(buttons[buttons.length - 1], save.unlocked > 1 ? ('继续第' + Math.min(save.unlocked, LEVELS.length) + '关') : '开始出摊', '#d35400');
    addBtn('levels', 175, 580, 400, 80);
    drawBtn(buttons[buttons.length - 1], '选关', '#8e3b12');
    addBtn('settings', 175, 690, 400, 80);
    drawBtn(buttons[buttons.length - 1], save.mute ? '设置（静音中）' : '设置', '#5d2a12');
    addBtn('privacy', 175, 800, 400, 70);
    drawBtn(buttons[buttons.length - 1], '隐私说明', '#3d2216');
    text('浏览器可直接玩；微信里把广告位换成正式 ID', 375, 1180, 20, '#8a6a52');
  }

  function drawLevels() {
    drawBg();
    text('选关', 375, 90, 48, '#ffd27a');
    for (var i = 0; i < LEVELS.length; i++) {
      var col = i % 3;
      var row = Math.floor(i / 3);
      var x = 70 + col * 220;
      var y = 180 + row * 200;
      var locked = i + 1 > save.unlocked;
      addBtn('lv', x, y, 190, 160, { level: i + 1, locked: locked });
      fillRound(x, y, 190, 160, 18, locked ? '#2a1a14' : '#6b2d12');
      text(String(i + 1), x + 95, y + 55, 40, locked ? '#666' : '#ffd27a');
      text(LEVELS[i].title, x + 95, y + 105, 22, locked ? '#555' : '#f3d2b0');
      var st = save.stars[i + 1] || 0;
      text(locked ? '未解锁' : ('★'.repeat(st) + '☆'.repeat(3 - st)), x + 95, y + 135, 20, '#f5c16c');
    }
    addBtn('back', 40, 40, 120, 60);
    drawBtn(buttons[buttons.length - 1], '返回', '#3d2216');
  }

  function drawTutorial() {
    drawPlay();
    ctx.fillStyle = 'rgba(0,0,0,0.62)';
    ctx.fillRect(0, 0, 750, 1334);
    fillRound(70, 300, 610, 620, 24, '#2a160f');
    text('怎么出摊', 375, 360, 40, '#ffd27a');
    text('1. 点客人，决定先做谁的单', 375, 440, 28, '#f3d2b0');
    text('2. 点摊上的食物放进托盘', 375, 490, 28, '#f3d2b0');
    text('3. 点托盘里的食物可以退回', 375, 540, 28, '#f3d2b0');
    text('4. 催单掉耐心更快，改单要重配', 375, 590, 28, '#f3d2b0');
    text('5. 后面会有人插队，别让人走掉', 375, 640, 28, '#f3d2b0');
    text('对上单再点「出餐」', 375, 700, 28, '#ffd27a');
    addBtn('tutorial_ok', 175, 780, 400, 80);
    drawBtn(buttons[buttons.length - 1], '知道了', '#d35400');
  }

  function drawCustomerCard(c, x, y, active) {
    fillRound(x, y, 210, 168, 16, active ? '#7a3414' : '#2c1810');
    if (active) {
      ctx.strokeStyle = '#ffd27a';
      ctx.lineWidth = 3;
      roundRect(x, y, 210, 168, 16);
      ctx.stroke();
    }
    textFit(c.name, x + 105, y + 26, 22, '#ffd27a', 190);
    var tag = c.type === 'rush' ? (c.calm ? '已安抚' : '催单') : (c.type === 'change' ? (c.changed ? '已改口' : '可能改口') : '普通');
    text(tag, x + 105, y + 50, 18, '#f0b27a');
    var names = c.order.map(itemName);
    if (names.length <= 2) {
      textFit(names.join(' '), x + 105, y + 86, 20, '#fff', 190);
    } else {
      textFit(names.slice(0, 2).join(' '), x + 105, y + 78, 18, '#fff', 190);
      textFit(names.slice(2).join(' '), x + 105, y + 102, 18, '#fff', 190);
    }
    var ratio = Math.max(0, c.patience / c.maxPatience);
    ctx.fillStyle = '#3a2218';
    ctx.fillRect(x + 16, y + 140, 178, 14);
    ctx.fillStyle = ratio < 0.3 ? '#e74c3c' : '#f1c40f';
    ctx.fillRect(x + 16, y + 140, 178 * ratio, 14);
  }

  function shownCustomers() {
    var waiting = waitingList();
    if (!waiting.length) return [];
    var selected = currentCustomer();
    var picked = [];
    waiting.forEach(function (row) {
      if (row.c === selected) picked.push(row);
    });
    waiting.forEach(function (row) {
      if (picked.length >= 3) return;
      if (row.c !== selected) picked.push(row);
    });
    return picked;
  }

  function drawPlay() {
    drawBg();
    text('第' + play.levelId + '关 · ' + play.title, 340, 36, 26, '#ffd27a');
    text('营业额 ' + play.score, 340, 64, 20, '#c9a27a');
    addBtn('pause', 620, 24, 100, 52);
    drawBtn(buttons[buttons.length - 1], '暂停', '#3d2216');

    var shown = shownCustomers();
    shown.forEach(function (row, i) {
      var x = 30 + i * 230;
      addBtn('guest', x, 88, 210, 168, { index: row.i });
      drawCustomerCard(row.c, x, 88, row.i === play.selected);
    });
    var extra = waitingList().length - shown.length;
    if (extra > 0) text('还有 ' + extra + ' 位在等', 375, 268, 18, '#c9a27a');

    text('托盘 ' + play.tray.length + '/' + trayCap() + '  · 点托盘可退回', 375, 296, 22, '#f3d2b0');
    var cap = trayCap();
    var slotW = Math.min(120, Math.floor(670 / cap) - 8);
    var gap = Math.floor((670 - slotW * cap) / Math.max(1, cap - 1));
    for (var t = 0; t < cap; t++) {
      var tx = 40 + t * (slotW + gap);
      addBtn('tray', tx, 318, slotW, 84, { slot: t });
      fillRound(tx, 318, slotW, 84, 12, '#24140e');
      if (play.tray[t]) {
        var it = ITEMS[play.tray[t]];
        fillRound(tx + 6, 324, slotW - 12, 72, 10, it.color);
        textFit(it.name, tx + slotW / 2, 360, 20, '#fff', slotW - 16);
      }
    }

    fillRound(24, 418, 702, 590, 20, 'rgba(40, 22, 14, 0.55)');
    var need = neededSet();
    var hintOn = Date.now() < play.hintUntil;
    play.stall.forEach(function (id, i) {
      var col = i % 4;
      var row = Math.floor(i / 4);
      var jitter = STALL_JITTER[i % STALL_JITTER.length];
      var x = 40 + col * 175 + jitter[0];
      var y = 434 + row * 145 + jitter[1];
      addBtn('stall', x, y, 160, 124, { item: id });
      var glow = hintOn && need[id] > 0;
      fillRound(x, y, 160, 124, 16, glow ? '#f4d03f' : ITEMS[id].color);
      text(ITEMS[id].name, x + 80, y + 62, 28, glow ? '#3b1d12' : '#fff');
    });

    addBtn('serve', 40, 1040, 210, 80);
    drawBtn(buttons[buttons.length - 1], '出餐', '#1e8449');
    addBtn('hint', 270, 1040, 210, 80);
    drawBtn(buttons[buttons.length - 1], '看广告提示', '#1a5276');
    addBtn('slot', 500, 1040, 210, 80);
    drawBtn(buttons[buttons.length - 1], '看广告加位', '#6c3483');
    addBtn('calm', 175, 1140, 400, 70);
    drawBtn(buttons[buttons.length - 1], '看广告安抚催单', '#922b21');
  }

  function drawPause() {
    drawPlay();
    ctx.fillStyle = 'rgba(0,0,0,0.55)';
    ctx.fillRect(0, 0, 750, 1334);
    fillRound(95, 420, 560, 420, 24, '#2a160f');
    text('暂停', 375, 500, 44, '#ffd27a');
    addBtn('resume', 175, 560, 400, 80);
    drawBtn(buttons[buttons.length - 1], '继续', '#d35400');
    addBtn('home', 175, 670, 400, 80);
    drawBtn(buttons[buttons.length - 1], '回首页', '#3d2216');
  }

  function drawWin() {
    drawBg();
    var stars = save.stars[play.levelId] || 1;
    text('这摊清完了', 375, 250, 52, '#ffd27a');
    text('★'.repeat(stars) + '☆'.repeat(3 - stars), 375, 330, 48, '#f5c16c');
    text('营业额 ' + play.score + '  · 失误 ' + play.mistakes + ' 次', 375, 400, 26, '#f3d2b0');
    text('乱摊收成整齐，发给朋友来一摊', 375, 450, 22, '#c9a27a');
    addBtn('share', 175, 540, 400, 80);
    drawBtn(buttons[buttons.length - 1], '发给朋友来一摊', '#1a5276');
    if (play.levelId < LEVELS.length) {
      addBtn('next', 175, 650, 400, 80);
      drawBtn(buttons[buttons.length - 1], '下一关', '#d35400');
    }
    addBtn('home', 175, 760, 400, 80);
    drawBtn(buttons[buttons.length - 1], '回首页', '#3d2216');
  }

  function drawLose() {
    drawBg();
    text('这单砸了', 375, 300, 52, '#ffd27a');
    text(play.failReason || '客人走了', 375, 380, 28, '#f3d2b0');
    if (!play.revived) {
      addBtn('revive', 175, 500, 400, 90);
      drawBtn(buttons[buttons.length - 1], '看广告复活', '#1e8449');
    }
    addBtn('retry', 175, 620, 400, 80);
    drawBtn(buttons[buttons.length - 1], '重开本关', '#d35400');
    addBtn('home', 175, 730, 400, 80);
    drawBtn(buttons[buttons.length - 1], '回首页', '#3d2216');
  }

  function drawSettings() {
    drawBg();
    text('设置', 375, 180, 48, '#ffd27a');
    addBtn('mute', 175, 300, 400, 80);
    drawBtn(buttons[buttons.length - 1], save.mute ? '打开声音' : '关闭声音', '#8e3b12');
    addBtn('tutorial', 175, 410, 400, 80);
    drawBtn(buttons[buttons.length - 1], '再看教程', '#6b2d12');
    addBtn('reset', 175, 520, 400, 80);
    drawBtn(buttons[buttons.length - 1], '清空进度', '#922b21');
    addBtn('home', 175, 630, 400, 80);
    drawBtn(buttons[buttons.length - 1], '返回', '#3d2216');
    text('广告为可选，不看也能重开或回首页', 375, 780, 22, '#c9a27a');
  }

  function drawPrivacy() {
    drawBg();
    text('隐私说明', 375, 120, 44, '#ffd27a');
    var lines = [
      '本游戏本地保存进度和静音设置。',
      '微信环境下可能使用分享和广告组件。',
      '激励视频需你主动点击才会播放。',
      '不看广告也能继续游戏。',
      '不收集身份证号等敏感信息。',
      '正式上线前请在后台完善隐私指引。'
    ];
    lines.forEach(function (line, i) {
      text(line, 375, 240 + i * 60, 26, '#f3d2b0');
    });
    addBtn('home', 175, 700, 400, 80);
    drawBtn(buttons[buttons.length - 1], '返回', '#3d2216');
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
    fillRound(125, 980, 500, 64, 16, 'rgba(0,0,0,0.7)');
    text(toast.text, 375, 1012, 24, '#fff');
  }

  function render() {
    buttons = [];
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, viewW, viewH);
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, viewW, viewH);
    ctx.save();
    ctx.translate(offsetX, offsetY);
    ctx.scale(scale, scale);

    if (scene === 'home') drawHome();
    else if (scene === 'levels') drawLevels();
    else if (scene === 'tutorial') drawTutorial();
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

    if (b.id === 'start') startLevel(Math.min(save.unlocked, LEVELS.length));
    else if (b.id === 'levels') scene = 'levels';
    else if (b.id === 'settings') scene = 'settings';
    else if (b.id === 'privacy') scene = 'privacy';
    else if (b.id === 'home') { scene = 'home'; play = null; }
    else if (b.id === 'back') scene = 'home';
    else if (b.id === 'lv') {
      if (b.locked) showToast('先过前面的关');
      else startLevel(b.level);
    } else if (b.id === 'tutorial_ok') {
      save.tutorialDone = true;
      persist();
      scene = 'play';
    } else if (b.id === 'tutorial') {
      save.tutorialDone = false;
      persist();
      showToast('下一局会再出教程');
    } else if (b.id === 'pause') {
      play.paused = true;
      scene = 'pause';
    } else if (b.id === 'resume') {
      play.paused = false;
      scene = 'play';
    } else if (b.id === 'guest' && scene === 'play') {
      play.selected = b.index;
    } else if (b.id === 'stall' && scene === 'play') {
      if (play.tray.length >= trayCap()) {
        showToast('托盘满了，先出餐或退回');
        return;
      }
      play.tray.push(b.item);
    } else if (b.id === 'tray' && scene === 'play') {
      if (play.tray[b.slot]) play.tray.splice(b.slot, 1);
    } else if (b.id === 'serve') serve();
    else if (b.id === 'hint') {
      watchAd('提示本单还缺什么', function () {
        play.hintUntil = Date.now() + 4000;
        showToast('缺的食物已标黄');
      });
    } else if (b.id === 'slot') {
      if (play.trayBonus >= 1) {
        showToast('本关已经加过位');
        return;
      }
      watchAd('本关托盘加一格', function () {
        play.trayBonus = 1;
        showToast('托盘加了一格');
      });
    } else if (b.id === 'calm') {
      var c = currentCustomer();
      if (!c || c.type !== 'rush') {
        showToast('先点一个催单客人');
        return;
      }
      if (c.calm) {
        showToast('这位已经安抚过了');
        return;
      }
      watchAd('安抚催单客人', function () {
        c.calm = true;
        c.patience = Math.min(c.maxPatience, c.patience + 6);
        showToast('客人消气了');
      });
    } else if (b.id === 'next') startLevel(play.levelId + 1);
    else if (b.id === 'retry') startLevel(play.levelId);
    else if (b.id === 'share') {
      platform.share('夜市出摊第' + play.levelId + '关我清完了，营业额' + play.score + '，你来？');
      showToast('已准备分享文案');
    } else if (b.id === 'revive') {
      watchAd('复活并回满当前客人耐心', function () {
        play.revived = true;
        waitingList().forEach(function (row) {
          row.c.patience = row.c.maxPatience;
        });
        scene = 'play';
        play.paused = false;
      });
    } else if (b.id === 'mute') {
      save.mute = !save.mute;
      persist();
    } else if (b.id === 'reset') {
      save = { unlocked: 1, stars: {}, mute: save.mute, tutorialDone: false, wins: 0, bestScore: 0 };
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

  resize();
  if (!platform.isWx) {
    window.addEventListener('resize', resize);
  }
  platform.onTouch(canvas, onTap);
  platform.showShareMenu();
  ads.init();
  loop(Date.now());
})(typeof GameGlobal !== 'undefined' ? GameGlobal : (typeof window !== 'undefined' ? window : this));
