// Each row specifies six encounters, six gates and a route ending at the boss.
// L/C/R are adjacent lanes. A repeated letter gives a long uninterrupted hold.
const chapters = [
  ['灰雾大道','暴走巨人','铁颚'], ['霓虹长街','疾行巨人','红线猎手'],
  ['高架环线','重甲巨人','铸铁暴君'], ['逆流隧道','回声巨人','双响雷'],
  ['断电港区','狂怒巨人','断路者'], ['失联电台','啸叫巨人','静默之王'],
  ['潮汐船坞','巨锚屠夫','深渊领主'], ['黎明大桥','破阵巨人','末日车长'],
]

// Formations reuse the four existing infected. Every group stays in one lane.
const formations = {
  A: [[0,3,0],[3,0,1],[0,3,0,1],[3,0,2]],                  // warm up
  B: [[3,3,0],[0,3,3,3],[3,0,3],[3,3,1,3]],                // runners
  C: [[1,0,1],[0,1,3],[1,3,0,1],[1,0,1,3]],                // guards
  D: [[2,3,0],[0,1,3],[3,0,2],[0,3,1,3]],                  // heavy escort
  E: [[0,3,0,3],[3,0,3,0],[3,3,3,3],[0,3,3,1]],            // dense stream
  F: [[1,2,3],[1,0,3],[2,3,3],[2,3,0,1]],                  // armored column
  G: [[3,0,3],[3,3,3],[0,3,3],[3,0,3]],                    // recovery
  H: [[2,3,3],[0,3,3,3],[3,2,3],[1,0,3,3]],                // heavy + sprinters
}
type Pattern = keyof typeof formations
export const bosses = {
  chase: '追击', sprint: '急袭', shell: '破甲', double: '双冲', rage: '狂暴', final: '决战',
}
type Mission = [name:string, focus:string, seconds:number, lanes:string, packs:string, doors:string, style:keyof typeof bosses]
const missions: Mission[] = [
  ['灰雾大道','对准数字门，变蓝后穿过',12,'LCRCLCR','AABABA','PRPRPR','chase'],
  ['露天影院','留在左道连打两波',13,'LLCRRCL','ABAGBA','PPRRPR','chase'],
  ['枯树街口','跟着金币去下一条车道',14,'LCRRCLC','ABCBGA','RPPRPR','chase'],
  ['停车禁区','守住中道，迎击快跑者',14,'LCCLCRC','ABBACB','PRRPPR','chase'],
  ['断楼拐角','重型压阵，先打火力门',15,'LCLLCRC','ACDGBD','PPRPRR','chase'],
  ['封锁哨卡','铁颚冲锋，跟着箭头闪避',16,'LCRCCLC','BCDABD','PRPRPR','sprint'],

  ['霓虹长街','攻速起手，扫清快跑者',14,'LCRRCRC','BBEAGB','RPPRPR','sprint'],
  ['红灯路口','中道连战，守到金币出现',15,'LCCCRCL','AEBCGB','PRRPRP','chase'],
  ['夜市后巷','小怪成群，别错过攻速门',15,'LLCCRRC','BEBEGB','RPRPPR','sprint'],
  ['末班电车','快慢交替，注意末排重型',16,'LCLCRRC','BACDBE','PRPRRP','chase'],
  ['飞驰街区','右道尸潮，优先叠加攻速',16,'LCRRRCL','BBEECD','RPPRRP','sprint'],
  ['红线尽头','猎手提前冲锋，盯紧预警',17,'LCRCLLC','DEBDEB','PPRRPR','sprint'],

  ['高架环线','重甲首领冲锋后露出弱点',15,'LLCRCLC','CADGDC','PPRRPR','shell'],
  ['收费广场','两道火力门，压住重型',16,'LCCRRCL','CDCBEF','PPRPRR','chase'],
  ['应急车道','左道三连战，注意补给',16,'LLLCRCL','BDBGEF','PRPRPR','shell'],
  ['盘山匝道','前排重型掩护快跑者',17,'LCRCLCC','ADHBDH','PRPPRR','sprint'],
  ['钢索弯','重型纵队，留在同道连射',17,'LCRRCLC','CDFGDF','RPPRPR','shell'],
  ['铸铁出口','避开冲锋，立刻追射破甲',18,'LCLLCRC','CDHFDF','PRRPPR','shell'],

  ['逆流隧道','首领两次连冲，看准箭头',16,'LCRCLCR','BEAGEH','PRRPRP','double'],
  ['检修口','中段快跑者，后段重型',17,'LLCRRCL','ABEBDH','RPPRPR','sprint'],
  ['岔道回声','第一次闪避后准备再闪',17,'LCCLCRC','CHBGHE','PRPRRP','double'],
  ['地下水道','留在右道连打三波',18,'LCRRRCL','BCEFGB','PPRRPR','shell'],
  ['紧急照明','末段重型，提前叠火力',16,'LCLCCRC','BHCEDF','PRPPRR','double'],
  ['双响出口','连冲之后，抓住长间隔',19,'LLCRCLC','EHFGEF','RPRPPR','double'],

  ['断电港区','半血后首领加快冲锋',16,'LCCCRCL','CDEGHD','PPRPRR','rage'],
  ['散货码头','左右各守两波，收齐补给',17,'LLCRRCL','FGBEHF','PRRPPR','shell'],
  ['冷库外环','重型开路，快跑者跟进',18,'LCRCCLC','DHFEGB','PRPRPR','sprint'],
  ['断电街区','密集快跑者，保持连射',17,'LCLLCRC','BEHBEH','RPPRRP','double'],
  ['起重机下','重型纵队连续压进',18,'LCRRCRC','CDFGFF','PPRRPR','rage'],
  ['最后电闸','断路者半血后连续冲锋',19,'LCCRCLC','HEFCFH','PRRPRP','rage'],

  ['失联电台','留意第三道门上的信号',17,'LCRRCLC','BCDGEB','PRPRPR','chase'],
  ['短波频道','中道连射，别漏掉蓝门',18,'LCCCRCL','DCHEGB','RPPRPR','sprint'],
  ['杂音街口','前半段快跑，后半段重甲',17,'LLCRCLC','BEBDFH','PRRPPR','shell'],
  ['天线阵列','连冲后追击，顶住重型',18,'LCRCLLC','CFGEFH','PRPRRP','double'],
  ['广播塔下','密集尸潮，先加攻速',19,'LCLCCRC','EEGBHF','RPPRPR','rage'],
  ['静默频段','冲锋后集中火力破甲',19,'LCRRCCL','FDHFEF','PPRRPR','shell'],

  ['潮汐船坞','第三道门，收听新频道',17,'LLCRRCL','ACDHGB','PRPRPR','sprint'],
  ['涨潮警报','两轮重型夹着疾跑尸潮',18,'LCRCLCC','FEEGDF','PRPPRR','double'],
  ['干船坞','中道守三波，攒足护盾',19,'LCCCRCL','DEBHGF','RPPRPR','shell'],
  ['锚链长坡','重型顶前，连续压制',18,'LLLCRCL','FDFGEH','PPRRPR','rage'],
  ['退潮通道','密集冲刺后留意连冲',19,'LCRRCRC','EEHBEF','PRRPRP','double'],
  ['深渊船闸','领主半血后冲锋加速',20,'LCLCRRC','HFEFHF','PRPRRP','rage'],

  ['黎明大桥','三段长守，接连穿门',18,'LLCCRRC','BDGEHF','RPPRPR','shell'],
  ['封桥路障','首领连冲，跟车道追射',19,'LCRCCLC','FHDBEH','PRPRPR','double'],
  ['桥心风暴','成群快跑者接重甲纵队',20,'LCCLCRC','BEEHFF','RPRPPR','rage'],
  ['最后加油站','攒足护盾，提防高速冲锋',18,'LCRRRCL','GEHBDF','PRPRRP','sprint'],
  ['破晓封锁线','重型六连阵，火力压制',20,'LLCRCLC','DFHDFH','PPRRPR','shell'],
  ['冲出僵尸镇','冲锋后破甲，半血后连冲',21,'LCRCLCR','EHFFHF','PRRPPR','final'],
]

export const supplySeconds = 5
export const chapterSize = 6
export const stages = missions.map(([name,focus,seconds,lanes,patterns,doors,style],i)=>{
  const chapter = Math.floor(i/chapterSize)
  const [title,regular,captain] = chapters[chapter]
  const finale = (i+1)%chapterSize===0
  const pressure = i/(missions.length-1)
  const route = [...lanes].map(c=>'LCR'.indexOf(c)-1)
  const waves = patterns.length
  const groups = Math.round((seconds-4)/(2.75-.65*pressure))+1
  const packs = [...patterns].map((key,w)=>{
    const formation = formations[key as Pattern]
    return Array.from({length:groups},(_,j)=>formation[(i+w+j)%formation.length])
  })
  const count = packs.flat(2).length
  const gates = [...doors].map((kind,w)=>({
    kind: kind==='P' ? 'power' as const : 'rate' as const,
    value: -[12,18,24,20,26,28][w] - Math.round(pressure*13) - (finale?2:0),
  }))
  return {
    title,chapter,name,focus,style,finale,route,waves,packs,gates,
    recommend:Math.max(1, Math.round(1 + 18*pressure**.58)),
    duration: seconds + supplySeconds, speed:6.35, approach:1.25+1.95*pressure,
    scale:1+2.17*pressure+(finale ? .06 : 0), impact:Math.round(pressure*14),
    goal:Math.floor(count*(.75+.12*pressure)),
    boss: finale ? captain : regular,
    bossHP:Math.round((2980+pressure*8230)*(style==='final' ? 1.48 : finale ? 1.17 : 1)/10)*10,
    warningTime:1.65-.5*pressure,
  }
})
