/**
 * 广告层：激励视频（复活 / 加空位 / 提示 / 安抚催单）+ 关卡结算插屏。
 * 微信环境走官方 API；浏览器或广告位仍是占位符时走模拟广告，方便本地验收。
 */
(function (root) {
  var config = root.NMS_CONFIG;
  var platform = root.NMS_PLATFORM;

  var rewarded = null;
  var interstitial = null;
  var rewardedReady = false;
  var mockRewardedHandler = null;
  var mockInterstitialHandler = null;

  function isPlaceholder(id) {
    return !id || id.indexOf('placeholder') !== -1;
  }

  function useMockRewarded() {
    return !platform.isWx || isPlaceholder(config.rewardedAdUnitId);
  }

  function useMockInterstitial() {
    return !platform.isWx || isPlaceholder(config.interstitialAdUnitId);
  }

  function setMockHandler(fn) {
    mockRewardedHandler = fn;
  }

  function setMockInterstitialHandler(fn) {
    mockInterstitialHandler = fn;
  }

  function initRewarded() {
    if (useMockRewarded() || rewarded) return;
    try {
      // 激励视频全局单例，重复创建会抢回调
      rewarded = wx.createRewardedVideoAd({ adUnitId: config.rewardedAdUnitId });
      rewarded.onLoad(function () { rewardedReady = true; });
      rewarded.onError(function () { rewardedReady = false; });
    } catch (e) {
      rewarded = null;
    }
  }

  function initInterstitial() {
    if (useMockInterstitial() || interstitial) return;
    try {
      interstitial = wx.createInterstitialAd({ adUnitId: config.interstitialAdUnitId });
      interstitial.onError(function () {});
    } catch (e) {
      interstitial = null;
    }
  }

  function init() {
    initRewarded();
    initInterstitial();
  }

  /**
   * 播激励视频。完整看完才 onReward；中途关掉走 onCancel。
   */
  function showRewarded(reason, onReward, onCancel) {
    if (useMockRewarded()) {
      if (mockRewardedHandler) mockRewardedHandler(reason, onReward, onCancel);
      else onReward();
      return;
    }
    initRewarded();
    if (!rewarded) {
      if (onCancel) onCancel('广告暂不可用');
      return;
    }

    var closed = false;
    function handleClose(res) {
      if (closed) return;
      closed = true;
      rewarded.offClose(handleClose);
      // 旧基础库可能没有 isEnded，按官方建议视为看完
      var ended = !res || res.isEnded === undefined || res.isEnded;
      if (ended) onReward();
      else if (onCancel) onCancel('看完广告才能领奖励');
    }
    rewarded.onClose(handleClose);

    rewarded.show().catch(function () {
      rewarded.load().then(function () {
        return rewarded.show();
      }).catch(function () {
        rewarded.offClose(handleClose);
        if (onCancel) onCancel('广告加载失败，请稍后再试');
      });
    });
  }

  function showInterstitial(done) {
    if (useMockInterstitial()) {
      if (mockInterstitialHandler) mockInterstitialHandler(done);
      else if (done) done();
      return;
    }
    initInterstitial();
    if (!interstitial) {
      if (done) done();
      return;
    }
    interstitial.show().then(function () {
      interstitial.onClose(function onClose() {
        interstitial.offClose(onClose);
        if (done) done();
      });
    }).catch(function () {
      if (done) done();
    });
  }

  var api = {
    init: init,
    setMockHandler: setMockHandler,
    setMockInterstitialHandler: setMockInterstitialHandler,
    showRewarded: showRewarded,
    showInterstitial: showInterstitial,
    useMock: useMockRewarded,
    rewardedReady: function () { return rewardedReady || useMockRewarded(); }
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.NMS_ADS = api;
})(typeof GameGlobal !== 'undefined' ? GameGlobal : (typeof window !== 'undefined' ? window : this));
