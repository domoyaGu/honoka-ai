/**
 * 关卡表：三关短局。
 * 玩家按盘配菜。猫只偷 liked 里的菜。点逗猫棒把猫引开。
 * 盘齐了自动收走。桌子满了且配不齐任何在场的盘，这一局失败。
 */
(function (root) {
  var ITEMS = {
    chuan: { id: 'chuan', name: '烤串', price: 3, color: '#c45c26', img: 'assets/food/chuan.png', liked: true },
    fen: { id: 'fen', name: '炒粉', price: 8, color: '#d4a017', img: 'assets/food/fen.png' },
    tofu: { id: 'tofu', name: '臭豆腐', price: 6, color: '#6b4f2a', img: 'assets/food/tofu.png' },
    hulu: { id: 'hulu', name: '糖葫芦', price: 5, color: '#c0392b', img: 'assets/food/hulu.png' },
    leng: { id: 'leng', name: '烤冷面', price: 8, color: '#e67e22', img: 'assets/food/leng.png' },
    mei: { id: 'mei', name: '酸梅汤', price: 4, color: '#8e2f4a', img: 'assets/food/mei.png' },
    jian: { id: 'jian', name: '煎饼', price: 7, color: '#c9a227', img: 'assets/food/jian.png' },
    yu: { id: 'yu', name: '烤玉米', price: 5, color: '#f1c40f', img: 'assets/food/yu.png' },
    xia: { id: 'xia', name: '小龙虾', price: 16, color: '#e74c3c', img: 'assets/food/xia.png', liked: true },
    bing: { id: 'bing', name: '冰粉', price: 6, color: '#5dade2', img: 'assets/food/bing.png' }
  };

  function D(name, order) {
    return { name: name, order: order };
  }

  var LEVELS = [
    {
      id: 1,
      title: '猫刚来',
      tag: '教学',
      blurb: '先学会配盘、引开猫。这一关要能过。',
      tray: 5,
      board: 2,
      liked: ['chuan'],
      cat: { notice: 4.2, lure: 4.6, cooldown: 0.6 },
      stall: ['chuan', 'fen', 'hulu', 'mei'],
      dishes: [
        D('第一盘', ['chuan', 'mei']),
        D('第二盘', ['fen']),
        D('第三盘', ['hulu', 'mei']),
        D('第四盘', ['chuan', 'fen'])
      ]
    },
    {
      id: 2,
      title: '猫盯上了',
      tag: '高难',
      blurb: '三盘抢同一张桌子。猫来得勤，很多人会倒在这里。',
      tray: 4,
      board: 3,
      liked: ['chuan', 'xia'],
      cat: { notice: 2.3, lure: 3.1, cooldown: 2.4 },
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'mei', 'yu', 'jian', 'xia'],
      dishes: [
        D('烤串炒粉', ['chuan', 'fen']),
        D('小龙虾酸梅汤', ['xia', 'mei']),
        D('臭豆腐糖葫芦', ['tofu', 'hulu']),
        D('双串酸梅汤', ['chuan', 'chuan', 'mei']),
        D('炒粉烤玉米', ['fen', 'yu']),
        D('小龙虾煎饼', ['xia', 'jian']),
        D('糖葫芦玉米汤', ['hulu', 'yu', 'mei']),
        D('烤串臭豆腐', ['chuan', 'tofu']),
        D('炒粉煎饼汤', ['fen', 'jian', 'mei']),
        D('小龙虾糖葫芦', ['xia', 'hulu'])
      ]
    },
    {
      id: 3,
      title: '猫更挑了',
      tag: '极限',
      blurb: '猫爱吃的变多。逗猫棒冷却更长，仍是短局。',
      tray: 4,
      board: 3,
      liked: ['chuan', 'xia', 'leng'],
      cat: { notice: 1.7, lure: 2.5, cooldown: 3.4 },
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'leng', 'mei', 'jian', 'yu', 'xia', 'bing'],
      dishes: [
        D('冷面烤串', ['leng', 'chuan']),
        D('小龙虾冰粉', ['xia', 'bing']),
        D('炒粉玉米汤', ['fen', 'yu', 'mei']),
        D('双串冷面', ['chuan', 'chuan', 'leng']),
        D('臭豆腐煎饼', ['tofu', 'jian']),
        D('小龙虾烤串', ['xia', 'chuan']),
        D('糖葫芦冰粉', ['hulu', 'bing']),
        D('冷面玉米汤', ['leng', 'yu', 'mei']),
        D('炒粉小龙虾', ['fen', 'xia']),
        D('烤串糖葫芦汤', ['chuan', 'hulu', 'mei']),
        D('煎饼冰粉玉米', ['jian', 'bing', 'yu']),
        D('冷面小龙虾', ['leng', 'xia'])
      ]
    }
  ];

  var api = { ITEMS: ITEMS, LEVELS: LEVELS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.NMS_LEVELS = api;
})(typeof GameGlobal !== 'undefined' ? GameGlobal : (typeof window !== 'undefined' ? window : this));
