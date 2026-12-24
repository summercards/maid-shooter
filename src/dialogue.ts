import type { Run } from './game.ts'

// Lines alternate between the driver and the currently deployed gunner.
// The crew can change between chapters, including on saves from earlier builds.
function voice(r:Run) {
  return (rose:string, amber:string, rosalia:string) =>
    r.hero.id === 'amber' && r.stage !== 0 ? amber : r.hero.id === 'rosalia' ? rosalia : rose
}

export function exchange(r:Run) {
  const say = voice(r)
  const stage = r.stage + 1
  switch(stage) {
    case 1: return [
      '后面那只僵尸！<br><mark>爪子离她的腿远点</mark>！',
      say('砰！解决了。你盯着<br><mark>后视镜</mark>看多久了？',
          '砰！打飞啦！你盯着<br><mark>后视镜</mark>看多久啦？',
          '砰。您盯着<mark>后视镜</mark>，<br>有多久了呢？'),
      '僵尸？才两秒。<br><mark>你的腿</mark>？从上车起。',
      say('色狼！眼睛朝前！<br>把车<mark>对准红门</mark>！',
          '看够没？换我表演！<br><mark>对准红门</mark>，我来扫！',
          '那双眼睛还想留着，<br>就请<mark>对准红门</mark>。'),
      '坐稳了，油门到底！<br>咱们<mark>冲出僵尸群</mark>！',
      say('我把负数打成正数，<br>你就<mark>穿过蓝门</mark>！',
          '我把负数扫成正数！<br>门一变蓝就<mark>冲过去</mark>！',
          '我会把负数打成正数。<br>请您<mark>穿过蓝门</mark>。'),
    ]
    case 7: return [
      '你塞我兜里这张……<br>是<mark>双人早餐券</mark>？',
      say('店里最后一张。<br><mark>桥那头</mark>的分店能用。',
          '嘿嘿，压箱底的！<br><mark>过了桥</mark>就能用啦！',
          '请收好。<mark>桥对岸</mark><br>还有一家分店。'),
      '懂了。美女主动约我，<br>还特意挑了个<mark>清晨</mark>。',
      say('看清背面那行字。<br>带上司机，<mark>第二份免费</mark>。',
          '想得美！带上司机，<br>我那份就<mark>免费</mark>啦！',
          '您翻过来看看。<br>有车才能<mark>打折</mark>。'),
    ]
    case 13: return [
      '完了，路口那块广告牌<br>我都看见<mark>第三回</mark>了。',
      say('泳装那张？我就知道<br>你肯定<mark>记得它</mark>。',
          '比基尼那张？哈！<br>我就知道你<mark>记得</mark>！',
          '您倒是把那套泳装<br>记得<mark>一清二楚</mark>。'),
      '冤枉！头两回她旁边<br>可没站着<mark>这头巨人</mark>！',
      say('它冲过来就<mark>躲</mark>！<br>我来轰开下桥的路。',
          '它一蓄力就<mark>闪</mark>！<br>我把它轰下高架！',
          '瞧见红色预警就<mark>躲</mark>。<br>出口由我来清理。'),
    ]
    case 19: return [
      '隧道里这么黑，<br>要不要我<mark>握着你的手</mark>？',
      say('行啊。那你猜猜<br>刚才<mark>摸你脖子</mark>的是谁？',
          '我两手都在开枪呢！<br>谁在<mark>摸你脖子</mark>呀？',
          '我倒是很想知道，<br>谁在<mark>摸您的脖子</mark>？'),
      '我就说这指甲怎么<br>比<mark>上回</mark>长了半尺！',
      say('低头！……砰！<br>等下，什么<mark>上回</mark>？',
          '趴下！砰！好险……<br>等等，<mark>上回</mark>是谁呀？',
          '请低头。砰！<br><mark>上回</mark>的事，稍后再谈。'),
    ]
    case 25: return [
      '整个港口都断电了。<br>怎么就<mark>门还亮着</mark>？',
      say('听！每穿过一道门，<br><mark>收音机</mark>就响一下。',
          '你听你听！一过门，<br><mark>收音机</mark>就吱一声！',
          '您听。穿过门时，<br><mark>收音机</mark>有杂音。'),
      '三短，两长……<br>咱店里<mark>催单的铃声</mark>？',
      say('嘘。我再打一扇。<br><mark>别换台</mark>。',
          '再听一遍！我来开门，<br>你<mark>别换台</mark>！',
          '还差最后一声。<br>请您<mark>别换台</mark>。'),
    ]
    case 31:
      const contact = r.ranks[0] ? '琥珀' : '萝丝'
      if (!r.ranks[0] || !r.ranks[1]) return [
        '听！「我是<mark>'+contact+'</mark>，<br>我被困在电台了！」',
        r.hero.id==='rosalia'
          ? '这丫头。原来用店里的<br><mark>催单铃</mark>在求救。'
          : '果然是她！全店就她<br>这么按<mark>催单铃</mark>。',
        '去电台得绕远路啊。<br>……我已经<mark>拐过去</mark>了。',
        r.hero.id==='rosalia'
          ? '难得让人心动一次。<br>请看<mark>第三道门</mark>。'
          : '这次倒挺帅。<br>盯住<mark>第三道门</mark>！',
        '门上是<mark>她的头像</mark>！<br>还是老规矩？',
        '打成正数，<mark>穿蓝门</mark>！<br>把'+contact+'接上车！',
      ]
      return [
        '收音机里那阵催单铃，<br>怎么听着<mark>耳熟</mark>？',
        say('琥珀留的录音！<br>她把<mark>电台</mark>当点唱机了。',
            '我录的！让僵尸去电台<br>排队<mark>领早餐</mark>呀！',
            '是琥珀留的录音。<br>她把尸群引去了<mark>电台</mark>。'),
        '妙啊！哪个天才选的路<br>正好要<mark>经过电台</mark>？',
        say('你啊，<mark>天才</mark>。<br>开车！',
            '你呀！天才，<br><mark>快踩油门</mark>！',
            '很遗憾，<br>是<mark>您本人</mark>。'),
      ]
    case 37:
      if (!r.ranks[2]) return [
        '船坞在涨潮。电台里<br>谁还在念<mark>菜单</mark>？',
        r.hero.id==='amber'
          ? '是罗莎莉娅！她把<br>门牌号念成<mark>桌号</mark>啦！'
          : '罗莎莉娅！她在报<br><mark>桌号</mark>……不，门牌号！',
        '三号桌，一位。<br>她说<mark>水快到腰了</mark>。',
        r.hero.id==='amber'
          ? '快！我来扫<mark>第三道门</mark>！<br>看准她的头像！'
          : '看准<mark>第三道门</mark>！<br>有她的头像就别换道！',
        '三号桌，您的专车<br><mark>马上就到</mark>！',
        '打到正数，<mark>穿蓝门</mark>！<br>别让她再等了！',
      ]
      return [
        '船坞涨潮了。前头那座<br>桥怎么还在<mark>升高</mark>？',
        say('船闸没关！<br>得把那头<mark>大家伙</mark>挪开。',
            '有个大家伙卡住船闸啦！<br>该咱们<mark>开工</mark>了！',
            '有位客人卡住了船闸。<br>劳驾，<mark>送他一程</mark>。'),
        '咱这小车可拖不动<br><mark>那么大一坨</mark>。',
        say('谁说用车了？<br>我有<mark>枪</mark>啊。',
            '我有一梭子办法！<br><mark>开近点</mark>！',
            '谁说要用车呢？<br>请您<mark>捂好耳朵</mark>。'),
      ]
    case 43: return [
      '桥放下来了！对岸<br>那块<mark>粉招牌</mark>还亮着！',
      say('想吃早饭就开稳点。<br>桥面全是<mark>脚印</mark>。',
          '好耶！哎，桥面上<br>怎么全是<mark>脚印</mark>？',
          '请先看桥上。<br>这些<mark>脚印</mark>很新。'),
      '都朝着<mark>店里</mark>去的。<br>有人想抢咱们的桌。',
      say('那就超车。<br><mark>一只都别放过去</mark>！',
          '谁都别想插队！<br>咱们<mark>冲到最前面</mark>！',
          '客满了。<br>请它们<mark>原路返回</mark>。'),
    ]
    case 48: return [
      '桥头堵着个大家伙。<br>它在<mark>拦车</mark>？',
      say('末日车长。上次突围，<br>就栽在它的<mark>连冲</mark>上。',
          '末日车长！上次那下<br><mark>连冲</mark>差点把我撞飞！',
          '末日车长。上回那记<br><mark>连冲</mark>我还记得。'),
      '这回我先躲开。<br>它一露背，你就<mark>开火</mark>！',
      say('好。它掉到半血，<br>记得<mark>再躲一次</mark>！',
          '包在我身上！半血后<br>当心它<mark>连冲两次</mark>！',
          '好。半血之后，<br>请当心<mark>第二次冲锋</mark>。'),
      '过了桥，能不能把<br>那身<mark>女仆装</mark>穿来约会？',
      say('先冲出去！<br>待会儿<mark>当面问我</mark>！',
          '胆子挺大嘛！先冲！<br>待会儿<mark>当面问我</mark>！',
          '过了桥，请您<br><mark>当面再问一次</mark>。'),
    ]
  }
  return banter[stage]
}

export function ending(r:Run) {
  const say = voice(r)
  if (r.ranks.includes(0)) {
    const missing = !r.ranks[0] ? '萝丝' : !r.ranks[1] ? '琥珀' : '罗莎莉娅'
    return [
      '总算冲出僵尸镇了！<br>那……<mark>约会</mark>的事？',
      say('等一下。收音机里<br>还有<mark>催单铃</mark>。',
          '嘘！又是<mark>催单铃</mark>！<br>还有人没上车！',
          '请听。<mark>催单铃</mark>还在响，<br>有人没赶上车。'),
      '给<mark>'+missing+'</mark>留个座。<br>这趟我知道怎么走了。',
      say('钥匙给你。回去盯紧<br><mark>带头像的门</mark>！',
          '走，再跑一趟！<br>盯紧<mark>带头像的门</mark>！',
          '我替您留桌。请记得<br>找<mark>带头像的门</mark>。'),
    ]
  }
  return [
    '四个人，一张双人券。<br>谁跟我<mark>约会</mark>？',
    say('刚才不是挺敢问吗？<br>怎么不敢<mark>看着我</mark>说了？',
        '哎，刚才还敢点服装呢！<br>怎么不敢<mark>看我</mark>啦？',
        '说好当面问的。<br>您怎么还在看<mark>镜子</mark>？'),
    '偷看你？从上车起。<br><mark>喜欢你</mark>？更早。',
    say('傻子。下车，<mark>牵我的手</mark>。<br>这次让她俩看。',
        '嘿嘿，<mark>牵好我</mark>！<br>那张券给她俩，咱溜！',
        '那请牵好我的手。<br>这次，<mark>换我带路</mark>。'),
  ]
}

// Short exchanges for the stretches between chapter openers.
const banter: Record<number, [string,string]> = {
  2: ['露天电影，后排双座。<br>要不咱俩<mark>停一会儿</mark>？','左边那排观众站起来了。<br>他们想<mark>吃了你</mark>！'],
  3: ['这一路的金币……<br>算我的<mark>小费</mark>吗？','捡干净，<mark>跟着金币走</mark>。<br>油钱还没扣呢。'],
  4: ['禁止停车？<br>那能<mark>亲一下</mark>吗？','行。后面追得最快那只<br><mark>特别想亲你</mark>。'],
  5: ['这风再大点，<br>我可就要<mark>流鼻血</mark>了。','这么有空，先盯紧<br>那个<mark>火力门</mark>怎么样？'],
  6: ['那家伙一张嘴，<br>我怎么听见<mark>金属声</mark>？','铁颚专咬车头。<br>看见箭头就<mark>闪</mark>！'],
  8: ['红灯！<br>还剩<mark>九十九秒</mark>！','看看中间那群。<br>它们可<mark>没等绿灯</mark>。'],
  9: ['夜市里怎么全是<br>跑得飞快的<mark>饿鬼</mark>？','今晚的特供菜单上，<br>写着<mark>你的名字</mark>。'],
  10:['末班车都没了，<br>要不<mark>搭我的车</mark>？','等车的都追上来了。<br>看好<mark>最后那只</mark>！'],
  11:['右边那条街有点挤。<br>能<mark>绕路</mark>吗？','攒够<mark>攻速</mark>再看。<br>保证一路畅通！'],
  12:['那只红眼睛的，<br>怎么在<mark>压腿</mark>？','红线猎手起跑很快。<br><mark>别等它贴脸</mark>！'],
  14:['过路费能用<br><mark>早餐券</mark>抵吗？','那张券给我收好。<br>过路费，<mark>用子弹付</mark>。'],
  15:['应急车道。<br>咱这情况<mark>够急了吧</mark>？','左边挤了三拨。<br>它们好像<mark>更急</mark>。'],
  16:['前头那个大块头<br>怎么长了<mark>六条腿</mark>？','仔细看，后面藏着<br>两只<mark>快跑的</mark>！'],
  17:['这么多铁皮罐头，<br>带<mark>开罐器</mark>没？','带了。<br>听听这<mark>开罐声</mark>！'],
  18:['那身铁甲，<br>子弹打上去<mark>直冒火星</mark>！','躲过冲锋就<mark>追上去</mark>。<br>它转身时有破绽！'],
  20:['引擎有点响。<br>咱是不是该<mark>检修</mark>了？','熄了火才麻烦。<br><mark>先开出去</mark>！'],
  21:['听见没？<br>刚才那声有<mark>回音</mark>。','那是第二次冲锋！<br>闪完<mark>别松懈</mark>！'],
  22:['右边水浅。<br>弄湿裙子可<mark>不好办</mark>。','听起来，<br>你好像<mark>挺遗憾</mark>？'],
  23:['应急灯底下那一排<br>是<mark>水泥墩子</mark>吗？','会走路的那种。<br>多攒点<mark>火力</mark>！'],
  24:['终于看见出口了！<br>等等，那是<mark>两道影子</mark>？','双响雷，连冲两次。<br>等它<mark>喘气</mark>就反击！'],
  26:['码头上没几件货，<br>怎么全是<mark>空箱子</mark>？','箱子里的东西<br>都<mark>跑出来</mark>了！'],
  27:['好冷。<br>能<mark>抱我一下</mark>吗？','前头那个张着双臂。<br><mark>去问问它</mark>？'],
  28:['刚才停电那八秒，<br>有人<mark>亲了我一口</mark>。','那是<mark>安全气囊</mark>！<br>你差点撞上墙！'],
  29:['起重机也吊不动<br>这一整排<mark>大块头</mark>吧？','先拿下两道<mark>火力门</mark>。<br>试试谁的力气大！'],
  30:['断路者手里攥着的<br>是不是<mark>电缆</mark>？','小心，它伤到一半<br>会<mark>越冲越快</mark>！'],
  32:['这频道怎么全是<br>滋滋的<mark>电流声</mark>？','对准<mark>蓝门</mark>开过去。<br>再听听！'],
  33:['前面跑的是领队？<br>怎么还带着<mark>鼓点</mark>？','后排重甲的<mark>脚步声</mark>。<br>先解决跑得快的！'],
  34:['天线弯成这样，<br>还能<mark>收台</mark>吗？','撞弯它的家伙<br>还要<mark>再冲两次</mark>！'],
  35:['要是能上广播，<br>我就当众<mark>表白</mark>。','先把<mark>攻速</mark>叠起来。<br>台下观众要扑上来了！'],
  36:['静默之王来了。<br>要不我先<mark>闭嘴</mark>？','好主意。<br>等它冲完就<mark>追</mark>！'],
  38:['海水涨得这么快，<br>会不会得<mark>游过去</mark>？','游泳课改天补。<br>先躲开<mark>两次冲锋</mark>！'],
  39:['船坞底下那道门<br>怎么还在<mark>往下沉</mark>？','走中间那条干路。<br>把<mark>护盾</mark>收好！'],
  40:['这条锚链有多长？<br>怎么还<mark>没到头</mark>？','守好左道。<br>等这<mark>三波</mark>过去！'],
  41:['终于退潮了！<br>水底下全是<mark>脚印</mark>。','脚印的主人<br>正朝这边<mark>冲过来</mark>！'],
  42:['船闸开了条缝。<br>能<mark>挤过去</mark>吗？','深渊领主堵着呢。<br>打到半血就<mark>当心</mark>！'],
  44:['路障上写着<br>「<mark>行人止步</mark>」。','好消息。<br>咱们是<mark>开车的</mark>！'],
  45:['这风太大了！<br>我什么都<mark>听不清</mark>！','我说……<mark>看前面</mark>！<br>还有一整排重甲！'],
  46:['油表到底了！<br>有没有<mark>备用油</mark>？','早倒进去了。<br>你看的那是<mark>水温表</mark>！'],
  47:['全是重甲。<br>最后一段路，<mark>怕不怕</mark>？','怕。<br>怕早餐<mark>卖完了</mark>！'],
}
