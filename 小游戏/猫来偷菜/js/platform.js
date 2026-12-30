/**
 * 平台适配：微信小游戏用 wx，浏览器预览用 canvas + localStorage。
 * 这样同一套玩法既能提审，也能在电脑上直接打开 index.html。
 */
(function (root) {
  var isWx = typeof wx !== 'undefined' && typeof wx.createCanvas === 'function';

  function createCanvas() {
    if (isWx) return wx.createCanvas();
    var canvas = document.getElementById('game');
    if (!canvas) {
      canvas = document.createElement('canvas');
      canvas.id = 'game';
      document.body.appendChild(canvas);
    }
    return canvas;
  }

  function getSystemInfo() {
    if (isWx) {
      try {
        return wx.getSystemInfoSync();
      } catch (e) {
        return { windowWidth: 375, windowHeight: 667, pixelRatio: 2, SDKVersion: '2.0.0' };
      }
    }
    return {
      windowWidth: window.innerWidth,
      windowHeight: window.innerHeight,
      pixelRatio: window.devicePixelRatio || 1,
      SDKVersion: '0.0.0'
    };
  }

  function onTouch(canvas, handler) {
    if (isWx) {
      wx.onTouchStart(function (e) {
        var t = e.touches[0] || e.changedTouches[0];
        if (t) handler(t.clientX, t.clientY);
      });
      return;
    }
    function pick(ev) {
      var rect = canvas.getBoundingClientRect();
      var src = ev.changedTouches ? ev.changedTouches[0] : ev;
      handler(src.clientX - rect.left, src.clientY - rect.top);
    }
    canvas.addEventListener('mousedown', pick);
    canvas.addEventListener('touchstart', function (ev) {
      ev.preventDefault();
      pick(ev);
    }, { passive: false });
  }

  function createOffscreen(w, h) {
    var c;
    if (isWx && typeof wx.createCanvas === 'function') c = wx.createCanvas();
    else c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    return c;
  }

  function createImage() {
    if (isWx && typeof wx.createImage === 'function') return wx.createImage();
    return new Image();
  }

  function storageGet(key, fallback) {
    try {
      if (isWx) {
        var v = wx.getStorageSync(key);
        return v === '' || v === undefined || v === null ? fallback : v;
      }
      var raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (e) {
      return fallback;
    }
  }

  function storageSet(key, value) {
    try {
      if (isWx) wx.setStorageSync(key, value);
      else localStorage.setItem(key, JSON.stringify(value));
    } catch (e) {}
  }

  function share(title) {
    if (isWx && wx.shareAppMessage) {
      wx.shareAppMessage({ title: title });
      return;
    }
    if (navigator.share) {
      navigator.share({ title: title, text: title }).catch(function () {});
      return;
    }
    if (navigator.clipboard) navigator.clipboard.writeText(title);
  }

  function showShareMenu() {
    if (isWx && wx.showShareMenu) {
      wx.showShareMenu({ withShareTicket: true, menus: ['shareAppMessage', 'shareTimeline'] });
    }
    if (isWx && wx.onShareAppMessage) {
      wx.onShareAppMessage(function () {
        return { title: '猫来偷菜：这几盘我配完了，你来试试？' };
      });
    }
  }

  var api = {
    isWx: isWx,
    createCanvas: createCanvas,
    createOffscreen: createOffscreen,
    createImage: createImage,
    getSystemInfo: getSystemInfo,
    onTouch: onTouch,
    storageGet: storageGet,
    storageSet: storageSet,
    share: share,
    showShareMenu: showShareMenu
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.NMS_PLATFORM = api;
})(typeof GameGlobal !== 'undefined' ? GameGlobal : (typeof window !== 'undefined' ? window : this));
