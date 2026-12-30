/**
 * 猫来偷菜 · 全局配置
 * 广告位 ID 上线前换成流量主后台的真实 adUnitId。
 * 测试号 / 浏览器预览会走本地模拟广告，不请求微信广告。
 */
(function (root) {
  var config = {
    name: '猫来偷菜',
    version: '2.7.0',
    // 换成你的正式小游戏 AppID 后，把下面改成流量主广告位
    rewardedAdUnitId: 'adunit-rewarded-placeholder',
    interstitialAdUnitId: 'adunit-interstitial-placeholder',
    // 每过几关尝试一次插屏；第 1 关结算不插
    interstitialEvery: 2,
    designWidth: 750,
    designHeight: 1334
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = config;
  }
  root.NMS_CONFIG = config;
})(typeof GameGlobal !== 'undefined' ? GameGlobal : (typeof window !== 'undefined' ? window : this));
