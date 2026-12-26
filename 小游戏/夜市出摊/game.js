/**
 * 微信小游戏入口。浏览器请打开 index.html。
 */
var g = typeof GameGlobal !== 'undefined' ? GameGlobal : this;

function load(path) {
  // 小游戏用 require；把模块挂到 GameGlobal 供后续文件读取
  return require(path);
}

load('./js/config.js');
load('./js/platform.js');
load('./js/ads.js');
load('./js/levels.js');
load('./js/main.js');
