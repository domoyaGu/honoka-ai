/**
 * 关卡表：订单 + 有限托盘 + 催单/改单/插队。
 * 第 2 关明显难于第 1 关：多人同时等，催单掉得更快，要先决定做谁的单。
 */
(function (root) {
  var ITEMS = {
    chuan: { id: 'chuan', name: '烤串', color: '#c45c26' },
    fen: { id: 'fen', name: '炒粉', color: '#d4a017' },
    tofu: { id: 'tofu', name: '臭豆腐', color: '#6b4f2a' },
    hulu: { id: 'hulu', name: '糖葫芦', color: '#c0392b' },
    leng: { id: 'leng', name: '烤冷面', color: '#e67e22' },
    mei: { id: 'mei', name: '酸梅汤', color: '#8e2f4a' },
    jian: { id: 'jian', name: '煎饼', color: '#c9a227' },
    yu: { id: 'yu', name: '烤玉米', color: '#f1c40f' },
    xia: { id: 'xia', name: '小龙虾', color: '#e74c3c' },
    bing: { id: 'bing', name: '冰粉', color: '#5dade2' },
    mian: { id: 'mian', name: '烤面筋', color: '#a04000' },
    wan: { id: 'wan', name: '小丸子', color: '#af7ac5' }
  };

  function C(name, order, patience, type, changeTo) {
    return { name: name, order: order, patience: patience, type: type || 'normal', changeTo: changeTo || null };
  }

  var LEVELS = [
    {
      id: 1,
      title: '刚支摊',
      tray: 4,
      stall: ['chuan', 'fen', 'hulu', 'mei'],
      customers: [
        C('路过学生', ['chuan', 'mei'], 50),
        C('下班阿姨', ['fen'], 52),
        C('小朋友', ['hulu'], 54)
      ]
    },
    {
      id: 2,
      title: '晚饭点',
      tray: 4,
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'mei', 'yu'],
      customers: [
        C('催单大哥', ['chuan', 'chuan', 'mei'], 30, 'rush'),
        C('改口女生', ['fen', 'tofu'], 42, 'change', ['fen', 'yu']),
        C('加班族', ['hulu', 'mei'], 40),
        C('回头客', ['yu', 'chuan'], 38)
      ]
    },
    {
      id: 3,
      title: '加了新品',
      tray: 4,
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'leng', 'mei', 'jian'],
      customers: [
        C('情侣A', ['leng', 'mei'], 40),
        C('催单骑手', ['jian', 'chuan', 'chuan'], 24, 'rush'),
        C('改口大叔', ['tofu', 'fen'], 38, 'change', ['tofu', 'leng']),
        C('夜跑的人', ['hulu'], 42),
        C('摊主邻居', ['fen', 'mei'], 40)
      ],
      cutIns: [
        { after: 12, customer: C('插队小孩', ['hulu', 'mei'], 22, 'rush') }
      ]
    },
    {
      id: 4,
      title: '托盘更挤',
      tray: 3,
      stall: ['chuan', 'fen', 'tofu', 'leng', 'mei', 'jian', 'yu', 'mian'],
      customers: [
        C('三人拼单', ['chuan', 'fen', 'yu'], 40),
        C('催单主播', ['mian', 'mian'], 22, 'rush'),
        C('改口阿姨', ['jian', 'mei'], 36, 'change', ['jian', 'yu']),
        C('加班程序员', ['leng', 'tofu'], 34),
        C('小朋友又来', ['yu', 'mei'], 38)
      ]
    },
    {
      id: 5,
      title: '小龙虾上桌',
      tray: 4,
      stall: ['chuan', 'fen', 'xia', 'bing', 'mei', 'hulu', 'wan', 'yu'],
      customers: [
        C('夜宵党', ['xia', 'mei'], 38),
        C('催单司机', ['xia', 'chuan', 'bing'], 24, 'rush'),
        C('改口女生', ['wan', 'hulu'], 36, 'change', ['wan', 'bing']),
        C('甜口党', ['bing', 'hulu'], 40),
        C('重口党', ['xia', 'fen'], 34),
        C('收摊前', ['yu', 'mei'], 32)
      ],
      cutIns: [
        { after: 14, customer: C('醉汉插队', ['xia'], 20, 'rush') }
      ]
    },
    {
      id: 6,
      title: '周末夜市',
      tray: 4,
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'leng', 'mei', 'jian', 'yu', 'xia', 'bing'],
      customers: [
        C('家庭单', ['jian', 'hulu', 'mei'], 40),
        C('催单保安', ['xia', 'chuan'], 22, 'rush'),
        C('改口游客', ['leng', 'bing'], 34, 'change', ['leng', 'yu']),
        C('摄影博主', ['tofu', 'fen'], 36),
        C('催单二刷', ['xia', 'xia', 'mei'], 20, 'rush'),
        C('收工同事', ['chuan', 'fen', 'mei'], 34)
      ]
    },
    {
      id: 7,
      title: '雨夜出摊',
      tray: 3,
      stall: ['chuan', 'fen', 'leng', 'mei', 'jian', 'xia', 'bing', 'mian', 'wan'],
      customers: [
        C('躲雨的人', ['jian', 'mei'], 34),
        C('催单外卖', ['xia', 'mian', 'bing'], 22, 'rush'),
        C('改口情侣', ['wan', 'jian'], 32, 'change', ['wan', 'bing']),
        C('加班护士', ['leng', 'mei'], 30),
        C('催单再来', ['chuan', 'chuan', 'fen'], 20, 'rush'),
        C('末班地铁', ['mian', 'leng'], 28)
      ],
      cutIns: [
        { after: 10, customer: C('躲雨插队', ['mei'], 18, 'rush') }
      ]
    },
    {
      id: 8,
      title: '摊位全开',
      tray: 4,
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'leng', 'mei', 'jian', 'yu', 'xia', 'bing', 'mian', 'wan'],
      customers: [
        C('十二点档', ['xia', 'bing', 'mei'], 34),
        C('催单主播', ['wan', 'wan', 'hulu'], 20, 'rush'),
        C('改口大叔', ['tofu', 'jian'], 32, 'change', ['tofu', 'leng']),
        C('三人拼单', ['chuan', 'fen', 'yu'], 34),
        C('催单骑手', ['mian', 'xia'], 18, 'rush'),
        C('甜咸都要', ['bing', 'chuan'], 30),
        C('最后一桌', ['leng', 'mei', 'hulu'], 30)
      ]
    },
    {
      id: 9,
      title: '节日加场',
      tray: 3,
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'leng', 'mei', 'jian', 'yu', 'xia', 'bing', 'mian', 'wan'],
      customers: [
        C('拜年路过', ['hulu', 'bing'], 30),
        C('催单一家', ['xia', 'jian', 'mei'], 20, 'rush'),
        C('改口小孩', ['wan', 'yu'], 30, 'change', ['wan', 'hulu']),
        C('加班医生', ['leng', 'fen'], 28),
        C('催单连麦', ['chuan', 'chuan', 'xia'], 18, 'rush'),
        C('收红包的', ['mian', 'mei'], 28),
        C('压轴大单', ['xia', 'bing', 'chuan'], 28)
      ],
      cutIns: [
        { after: 11, customer: C('亲戚插队', ['hulu', 'bing'], 20, 'rush') }
      ]
    },
    {
      id: 10,
      title: '收摊前夜',
      tray: 3,
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'leng', 'mei', 'jian', 'yu', 'xia', 'bing', 'mian', 'wan'],
      customers: [
        C('清仓客人', ['yu', 'mei'], 28),
        C('催单老板', ['xia', 'xia', 'bing'], 18, 'rush'),
        C('改口回头', ['fen', 'tofu'], 28, 'change', ['fen', 'leng']),
        C('催单三刷', ['mian', 'chuan', 'chuan'], 16, 'rush'),
        C('摄影收工', ['wan', 'hulu', 'mei'], 26),
        C('改口再来', ['jian', 'bing'], 26, 'change', ['jian', 'yu']),
        C('关灯前', ['xia', 'leng', 'mei'], 24)
      ]
    },
    {
      id: 11,
      title: '夜市擂台',
      tray: 3,
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'leng', 'mei', 'jian', 'yu', 'xia', 'bing', 'mian', 'wan'],
      customers: [
        C('挑战者1', ['xia', 'mian'], 22, 'rush'),
        C('挑战者2', ['wan', 'bing', 'hulu'], 26, 'change', ['wan', 'yu', 'mei']),
        C('挑战者3', ['chuan', 'fen', 'jian'], 26),
        C('挑战者4', ['xia', 'xia', 'mei'], 16, 'rush'),
        C('挑战者5', ['leng', 'tofu'], 24),
        C('挑战者6', ['mian', 'chuan', 'bing'], 18, 'rush'),
        C('擂主加单', ['xia', 'leng', 'hulu'], 22)
      ],
      cutIns: [
        { after: 9, customer: C('踢馆插队', ['xia', 'mei'], 16, 'rush') }
      ]
    },
    {
      id: 12,
      title: '满街灯火',
      tray: 3,
      stall: ['chuan', 'fen', 'tofu', 'hulu', 'leng', 'mei', 'jian', 'yu', 'xia', 'bing', 'mian', 'wan'],
      customers: [
        C('开场催单', ['xia', 'chuan', 'mei'], 18, 'rush'),
        C('改口游客', ['jian', 'bing'], 24, 'change', ['jian', 'wan']),
        C('家庭大单', ['hulu', 'yu', 'mei'], 26),
        C('催单主播', ['xia', 'xia', 'bing'], 16, 'rush'),
        C('改口阿姨', ['tofu', 'fen'], 24, 'change', ['tofu', 'mian']),
        C('加班末班', ['leng', 'chuan'], 22),
        C('催单收尾', ['mian', 'mian', 'mei'], 15, 'rush'),
        C('关灯大单', ['xia', 'bing', 'chuan'], 24)
      ],
      cutIns: [
        { after: 8, customer: C('压轴插队', ['xia', 'chuan'], 16, 'rush') }
      ]
    }
  ];

  var api = { ITEMS: ITEMS, LEVELS: LEVELS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.NMS_LEVELS = api;
})(typeof GameGlobal !== 'undefined' ? GameGlobal : (typeof window !== 'undefined' ? window : this));
