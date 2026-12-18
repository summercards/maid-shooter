import * as T from 'three'
import {coach,shadows} from './race-coach.js'
import {drivingControls} from './race-cockpit.js'
import {SplatBuilder} from './gaussian.js'
import {sample} from './sample.js'
import {stampings} from './race-stampings.js'
import {mould,visor,roofSkin,exhaust,tailOptics,headOptics,deckTrim,fin,airbox} from './race-metalwork.js'

const {sin,cos,PI,sqrt}=Math,TAU=2*PI
const iron=0x485159,steel=0x768493,alloy=0xbfcad0,bronze=0xa47344,trim=0x242c37,black=0x0a0f17,carbon=0x1a1e23,tire=0x191b1f,
  white=0xeff8ff,ruby=0xe10916,amber=0xff7427,glass=0x1c343f,electric=0x23cfff
const sides=[-1,1]
const chars={P:'11111010111110001000',A:'01101001111110011001',R:'11101001111010101001',Z:'11110010010010001111',I:'11100100010001001110',V:'10011001100110010110',L:'10001000100010001111',0:'11111001100110011111',1:'01100010001000100111',2:'11100001111010001111',3:'11100001111000011110',4:'10101010111100100010',5:'11111000111000011110',6:'01101000111010010110',7:'11110001001001000100',8:'01101001011010010110',9:'01101001011100011110'}
function badge(d,str,x,y,z,s,c,p=.75,side=0){
  for(let i=0;i<str.length;i++){
    const cells=chars[str[i]]
    if(!cells)continue
    for(let j=0;j<20;j++){
      if(cells[j]!=='1')continue
      let n=1
      while(j%4+n<4&&cells[j+n]==='1')n++
      const X=(i*5+j%4+(n-1)/2-(str.length*5-2)/2)*s,Y=y+(2-Math.floor(j/4))*s
      if(side)d.box(c,x,Y,z-side*X,.005,s*1.04,s*(n+.026),0,0,0,.14,p)
      else d.box(c,x+X,Y,z,s*(n+.026),s*1.04,.005,0,0,0,.14,p)
      j+=n-1
    }
  }
}
const tireShapes=new Map()
function wheel(d,x,z,r,w,style,quality=true){
  const side=x>=0?1:-1,bike=style==='bike',truck=style==='truck',detail=style==='hero'
  const sections=detail?46:quality?26:15,hub=truck?.512:bike?.716:.667
  const tag=[style,sections].join(':')
  if(!tireShapes.has(tag)){
    const channels=detail?[-.233,-.088,.088,.233].flatMap(k=>[[1,k-.02],[.978,k-.014],[.978,k+.014],[1,k+.02]]):[]
    const profile=[[hub,-.46],[.844,-.493],[.924,-.461],[.987,-.351],[1,-.264],...channels,[1,.264],[.987,.351],[.924,.461],[.844,.493],[hub,.46],[hub,-.46]]
    const g=new T.LatheGeometry(profile.map(p=>new T.Vector2(...p)),sections)
    g.rotateZ(PI/2);tireShapes.set(tag,g)
  }
  d.joint(x,r,z,r)
  d.add(tireShapes.get(tag),tire,x,r,z,w,r,r,0,0,0,.024)
  const spindle=(col,x1,x2,radius,coat=.48,count=sections)=>d.link(col,[x+x1*w,r,z],[x+x2*w,r,z],radius*r,coat,0,0,count)
  const disc=detail?.32:.407
  spindle(black,-disc,disc,hub+.004)
  if(detail||truck){
    const blocks=truck?21:54
    for(let k=0;k<blocks;k++){
      const a=k*TAU/blocks
      for(const s of sides){
        const X=x+w*s*.22,Y=r*(1+(truck?.98:.979)*cos(a)),Z=z+r*(truck?.98:.979)*sin(a)
        if(truck){
          const span=w*.421
          d.link(0x101214,[X-span*s*.5,Y+.058*sin(a),Z-.058*cos(a)],[X+span*s*.5,Y-.058*sin(a),Z+.058*cos(a)],.117,.051,.129)
        }else d.box(k%2?0x15181b:carbon,X,Y+r*.013*cos(a),Z+r*.013*sin(a),w*.364,.008,r*.061,a,0,s*.132,.034)
      }
    }
  }
  for(const s of (bike?sides:[side])){
    const X=x+s*w*.465,R=hub*r
    d.hoop(bike?0x7aff35:truck?trim:alloy,X,r,z,R,detail?.014:truck?.028:.012,.81,bike?2.1:0,'x',sections)
    if(!detail&&!truck&&!bike){
      spindle(0x36373a,s*.423,s*.442,hub*.731,.46,15)
      spindle(0x262c33,s*.526,s*.534,hub*.157,.54,8)
      d.hoop(trim,X+s*.002,r,z,R+.031,.004,.23,0,'x',16)
      for(let i=0;i<5;i++){
        const a=TAU*i/5
        d.box(alloy,X+s*w*.07,r+R*.293*cos(a),z+R*.293*sin(a),.012,.017,.017,a,0,0,.81)
      }
    }
    if(detail){
      d.hoop(0x4d4a47,X+s*.008,r,z,R+.052,.002,.12)
      d.hoop(trim,X+s*.007,r,z,R+.037,.003,.15)
      d.hoop(steel,X,r,z,R*.85,.008,.85)
      spindle(0x626e74,s*.323,s*.344,hub*.814,.69)
      d.hoop(0x838a86,X-s*w*.112,r,z,R*.681,.005,.71,0,'x',24)
      d.hoop(0xa3adb7,X+s*.007,r,z,R*.962,.004,.87,0,'x',40)
      d.hoop(black,X-s*.016,r,z,R*.881,.007,.28,0,'x',32)
      spindle(trim,s*.34,s*.415,hub*.452,.53)
    }
    const count=detail?31:truck?8:bike?6:style==='classic'?14:7
    for(let i=0;i<count;i++){
      const a=i*TAU/count,c=cos(a),f=sin(a),a1=a+(detail?.062:truck?.016:.211)
      d.link(detail?0xacb6bb:truck?steel:alloy,[X+s*.008,r+R*.278*c,z+R*.278*f],
        [X-s*.009,r+R*.972*cos(a1),z+R*.972*sin(a1)],detail?.009:.026,.76,detail?.015:.039)
      if(detail){
        d.link(black,[X-s*w*.122,r+R*.744*c,z+R*.744*f],[X-s*w*.117,r+R*.744*c,z+R*.744*f],.007,.15,0,0,5)
        if(i%2===0)d.link(trim,[X+s*.001,r+R*.213*c,z+R*.213*f],[X-s*.017,r+R*.927*cos(a1),z+R*.927*sin(a1)],.011,.36,.012)
      }
    }
    spindle(truck?bronze:steel,s*.409,s*.527,hub*.342,.54)
    spindle(black,s*.527,s*.536,hub*.242,.68,12)
    if(detail||truck){
      d.hoop(alloy,X+s*w*.066,r,z,R*.326,.006,.8,0,'x',16)
      for(let i=0;i<5;i++){
        const a=i*TAU/5
        d.egg(alloy,X+s*w*.083,r+R*.267*cos(a),z+R*.267*sin(a),.009,.008,.008,.87,0,0,0,6)
      }
    }
  }
  d.joint()
  if(detail){
    // The fixed caliper straddles the ventilated rotor behind the spokes.
    const X=x+side*w*.381
    d.egg(0x9e321a,X,r+.052,z+.138,.012,.096,.048,.43,-.32,0,0,10)
    for(let k=-1;k<=1;k++)d.box(steel,X+side*.009,r+.056+k*.021,z+.139-k*.007,.005,.006,.044,-.32,0,0,.63)
  }
}

function chassis(d,glasswork,kind,paint,footprint,seed){
  const hero=kind==='hero',police=kind==='black',classic=kind==='classic'
  const wing=kind==='sports',sides=[-1,1]
  const L=hero?2.239:classic?2.57:police?2.47:2.23
  const axle=hero?1.308:classic?1.576:police?1.47:1.342
  const W=hero?.962:classic?1.019:police?.994:.993
  const F=hero?.343:.344,R=hero?.374:.353
  if(hero&&sample){
    stampings(d,glasswork,paint,L,axle,F,R)
    for(const s of sides)for(const a of sides){
      const x=s*(W-.147)
      wheel(d,x,a*axle,a<0?F:R,a>0?.283:.238,kind,true)
      footprint.push([x,a*axle,.297,.504])
    }
    d.box(black,0,.239,0,W*1.47,.136,L*1.854,0,0,0,.067)
    frontFascia(d,L,true,false)
    return
  }
  const arch=r=>r+.054
  const stations=[-L,-L+.046,-L+.147]
  for(const s of sides){
    const r=s<0?F:R,u=arch(r)
    stations.push(s*axle-u-.025)
    for(let i=0;i<=22;i++)stations.push(s*axle-u*cos(i*PI/22))
    stations.push(s*axle+u+.025)
    if(s===-1)stations.push(-.824,-.336,.223,.776)
  }
  stations.push(L-.155,L-.048,L)
  const low=hero?.795:classic?.872:police?.912:.791
  const high=hero?.898:classic?.965:police?.978:.907
  const deck=z=>T.MathUtils.lerp(low,high,z*.5+.5)-(z<-.91?(hero?.092:.109)*(-.91-z)**2:0)+
    (z>1.42?.02*(z-1.42):0)
  const contour=z=>{
    const r=z<0?F:R,rel=Math.abs(Math.abs(z)-axle)
    const aperture=rel<=arch(r)+.00001
    const flare=aperture?sqrt(Math.max(0,arch(r)**2-rel*rel)):0
    const y=aperture?r+flare:.191
    const hip=wing?.053:hero?.019:.028
    const w=W+.065*flare+hip*Math.exp(-((z-axle)**2)*2.8)-.025*Math.max(0,Math.abs(z)-1.768)-.69*Math.max(0,Math.abs(z)-L+.111)
    const top=Math.max(y+.048,deck(z))
    return [[w-.064,y,z],[w-.027,y+.016,z],[w,y+.6*(top-y),z],[w-.013,top-.044,z],
      [w-.064,top,z],[w-.214,top+.022,z],[0,top+.039,z]]
  }
  const rows=stations.map(contour)
  const flip=(p,s)=>[p[0]*s,p[1],p[2]]
  for(const s of sides){
    for(let j=0;j<6;j++){
      const strips=hero?[rows.filter(p=>p[0][2]<=-.824),rows.filter(p=>p[0][2]>=.776)]:[rows]
      for(const strip of strips)d.band(j===0?trim:paint,strip.map(p=>flip(p[j],s)),strip.map(p=>flip(p[j+1],s)),.735)
    }
    for(const edge of [rows[0],rows.at(-1)]){
      const contour=edge.slice(0,5).map(p=>flip(p,s))
      d.band(paint,contour,contour.map(([x,y,z])=>[0,y,z]),.64)
    }
    for(const a of sides){
      const r=a<0?F:R
      const lips=Array.from({length:23},(_,i)=>{
        const z=axle*a-arch(r)*cos(i*PI/22)
        const u=contour(z)
        return [s*(u[2][0]+.004),r+arch(r)*sin(i*PI/22)+.008,z]
      })
      d.band(black,lips,lips.map(([x,y,z])=>[x*.714,y-.015,z]),.07)
      if(hero||classic)d.tube(hero?trim:alloy,lips,.014,.46,0,26)
      if(hero){
        const shoulder=lips.map(([x,y,z],i)=>[x+.003*s,y+.016*sin(i*PI/22),z-.016*cos(i*PI/22)])
        d.tube(steel,shoulder,.0055,.84,0,28)
        for(const j of [0,22]){
          const [x,y,z]=lips[j]
          d.link(trim,[x,y,z],[x-.025*s,.191,z-.029*(j? -1:1)],.026,.43,.032)
        }
      }
      if(!hero){
        const edge=lips.map(([x,y,z])=>[x+s*.028,y+.014,z])
        const crown=lips.map(([x,y,z],idx)=>[x+s*.007,y+.041+.008*sin(idx*PI/22),z-.035*cos(idx*PI/22)])
        d.band(classic?alloy:carbon,lips,edge,.31)
        d.band(police?trim:paint,edge,crown,.68)
        d.band(paint,crown,crown.map(([x,y,z])=>[x-s*.092,y-.009,z]),.71)
        if(a===1){
          d.box(black,s*(W-.139),.224,axle+r+.103,.233,.277,.026,.095,0,0,.15)
          d.box(carbon,s*(W-.01),.396,L-.221,.061,.171,.402,-.008,s*-.098,0,.39)
          d.box(0x8f1c1d,s*(W+.021),.412,L-.241,.021,.048,.135,.014,s*-.098,0,.45,.77)
        }
      }
      const x=s*(W-.147)
      wheel(d,x,a*axle,r,hero&&a>0?.283:.238,kind,hero||classic)
      footprint.push([x,a*axle,.297,.504])
    }
    const x=s*(W-.012)
    d.box(trim,x,.203,0,.082,.068,1.782)
    d.box(steel,x,.226,0,.073,.015,1.747,0,0,0,.76)
    if(!hero){
      d.box(classic?0xffe5c5:carbon,x,police?.318:.488,0,.067,classic?.099:.045,1.771,0,0,0,.49)
      if(classic){
        d.link(alloy,[s*.949,.786,-1.203],[s*.954,.846,.746],.014,.66,.022)
        d.link(alloy,[s*.959,.846,.746],[s*.953,.977,2.173],.019,.66,.032)
      }
      if(wing){
        const pin=seed%2?0xe4dfd2:trim
        d.box(pin,x,.31,-.042,.076,.064,1.639,0,0,0,.54)
        for(let i=0;i<4;i++){
          const z=.545+i*.071,x=contour(z)[2][0]
          d.box(carbon,s*x,.597,z,.032,.197,.042,-.181,0,0,.53)
          d.box(steel,s*(x+.017),.597,z+.016,.007,.183,.008,-.181,0,0,.78)
        }
        for(let i=0;i<2;i++)d.box(pin,s*(.477+i*.136),1.267,.138,.071,.009,.909,0,0,0,.63)
      }
      d.box(steel,x,police?.824:.678,.322,.062,.042,.161)
      for(const u of [-.794,.719])d.box(black,x,.505,u,.041,.473,.012)
    }
  }
  d.box(black,0,.239,0,W*1.47,.136,L*1.854,0,0,0,.067)
  // Thin pillars and a curved windshield leave the cockpit visible.
  const bar=hero?1.277:classic?1.41:police?1.435:1.221
  const windStart=hero?-.886:-1.051,windEnd=hero?-.255:classic?-.565:police?-.546:-.315
  const roofEnd=hero?.659:classic?1.151:police?.891:.591
  const glass=glasswork||d
  const color=hero?0x263347:0x172731
  const front=[],rear=[]
  for(let j=0;j<=20;j++){
    const u=(j-10)/10
    front.push([u*.831,deck(windStart)+.013+.019*(1-u*u),windStart-.101*(1-u*u)])
    rear.push([u*.667,bar+.011*(1-u*u),windEnd-.053*(1-u*u)])
  }
  glass.band(color,front,rear,.91)
  d.line(black,front,.023,.28,.021);d.line(paint,rear,.024,.611,.021)
  if(hero){
    roofSkin(d,paint,bar,windEnd,roofEnd,-.213,.213,true)
    d.box(carbon,0,1.094,.739,1.589,.423,.187,.252,0,0,.21)
  }else{
    roofSkin(d,paint,bar,windEnd,roofEnd,-.689,.689,false)
    d.quad(color,[-.661,bar,roofEnd],[.661,bar,roofEnd],[.838,high,1.52],[-.838,high,1.52],.85)
    for(let i=0;i<5;i++)d.box(carbon,0,T.MathUtils.lerp(bar,high,.15+i*.153),T.MathUtils.lerp(roofEnd,1.52,.15+i*.153)+.011,1.39,.012,.017)
  }
  for(const s of sides){
    const x=s*.862
    const a=[s*.841,deck(windStart)+.006,windStart],b=[s*.667,bar,windEnd],c=[s*.665,bar,roofEnd],e=[s*.854,high+.013,1.53]
    const f=[s*.873,deck(.776)+.011,.776]
    d.link(paint,a,b,.059,.714,.079)
    d.link(black,[a[0]-.013*s,a[1],a[2]],b,.025,.16,.028)
    d.link(paint,c,e,.118,.688,.091)
    d.quad(paint,c,e,[s*.871,deck(1.7),1.72],f,.65)
    if(hero){
      d.quad(black,[s*.701,1.214,.778],[s*.757,1.094,1.058],[s*.868,.946,1.38],[s*.877,.926,.808],.603)
      d.box(black,s*.807,.627,.72,.111,.602,.096,.038,0,0,.12)
    }
    if(hero&&s<0){
      d.joint(-.212,bar+.016,.29,-1);glass.joint(-.212,bar+.016,.29,-1)
    }
    d.link(paint,b,c,.061,.66,.074)
    d.link(black,c,f,.063,.21,.066)
    glass.quad(color,a,b,c,f,.865)
    d.link(trim,a,f,.047,.211,.042)
    // Fixed quarterlight and roll-down window channel.
    const lo=[s*.842,a[1]+.129,a[2]+.214],hi=[s*.824,f[1]+.119,f[2]-.052]
    d.link(black,lo,hi,.019,.52,.016)
    d.link(trim,[x,a[1]+.013,a[2]+.309],[s*.716,bar-.021,windEnd+.265],.02,.34,.019)
    if(hero){
      roofSkin(d,paint,bar,windEnd,roofEnd,s*.224,s*.683,true)
      const r1=contour(-.822),r2=contour(.771)
      for(let i=0;i<=3;i++)d.quad(paint,flip(r1[i],s),flip(r2[i],s),flip(r2[i+1],s),flip(r1[i+1],s),.707)
      d.quad(paint,flip(r1[4],s),flip(r2[4],s),f,a,.647)
      d.box(0x1e232b,x*1.023,.543,-.027,.109,.553,1.564,0,0,.009,.14)
      d.box(carbon,s*.961,.491,-.027,.021,.038,1.594,.023,0,0,.436)
      d.box(trim,s*.966,.667,.46,.031,.055,.243,0,0,0,.36)
      d.box(steel,s*.977,.692,.46,.014,.014,.183,0,0,0,.72)
      for(const u of [-.821,.77])d.box(trim,s*.953,.503,u,.021,.589,.009)
      for(let i=0;i<4;i++)d.box(amber,s*.903,.178,i*.389-.616,.033,.016,.092,0,0,0,.12,-3)
    }
    visor(d,paint,s,deck(-.591),hero,classic)
    if(hero&&s<0){d.joint();glass.joint()}
  }
  frontFascia(d,L,hero,classic)
  if(!hero)rivalTail(d,kind,L,W,paint,seed)
}

function frontFascia(d,L,hero,classic){
  mould(d,classic?alloy:trim,0,.332,-L,1.842,.219,.145,.035,.615,.066)
  mould(d,black,0,.231,-L-.026,1.842,.061,.123,.017,.471,.066)
  mould(d,black,0,.541,-L-.018,1.776,.214,.124,.028,.431,.044)
  for(let j=0;j<4;j++)d.box(steel,0,.476+.047*j,-L-.082,.842,.012,.017)
  for(const s of sides){
    for(let i=0;i<2;i++){
      const x=s*(.519+.219*i)
      if(classic)d.link(white,[x,.592,-L-.049],[x,.592,-L-.093],.093,.74,0,2.15,16)
      else{
        headOptics(d,x,-L,hero,i)
      }
    }
    mould(d,0x9d3817,.722*s,.371,-L-.066,.227,.079,.045,.014,.73)
    d.box(amber,.722*s,.371,-L-.089,.201,.061,.015,0,0,0,.73,.897)
    if(hero){
      for(let i=-4;i<=4;i++)d.box(0xda5118,.722*s+i*.022,.371,-L-.099,.006,.064,.008,0,0,0,.61,.55)
      // A recessed air inlet with folded metal fins and a rubber splitter.
      mould(d,black,s*.281,.323,-L-.075,.536,.103,.032,.016,.16)
      for(let i=-1;i<=1;i++)d.box(0x3a424b,s*.281,.323+.027*i,-L-.092,.51,.008,.012,.203,0,0,.46)
      for(let i=1;i<=6;i++)d.box(black,s*i*.068,.541,-L-.086,.011,.169,.008,.013,0,0,.21)
      d.link(steel,[0,.653,-L-.047],[s*.837,.654,-L-.041],.008,.76)
      if(sample)continue // The swept cowl, wipers and lower lip now follow the skins.
      d.link(trim,[s*.883,.258,-L-.061],[s*.943,.237,-L+.32],.034,.41,.029)
      d.tube(trim,[[s*.712,.814,-.923],[s*.329,.863,-.946],[s*.129,.873,-.964]],.008,.34)
      d.link(black,[s*.626,.87,-.843],[s*.311,.896,-.817],.016,.39)
      d.link(trim,[s*.49,.888,-.829],[s*.081,.912,-.826],.017,.53,.021)
      d.line(black,[[s*.567,.69,-2.19],[s*.645,.781,-1.564],[s*.735,.826,-.939]],.009,.2,.011)
      d.link(trim,[s*.76,.844,-.873],[0,.885,-.882],.013,.17,.016)
    }
  }
}

// A shallow plate recess on the rear apron sits between the two launch ducts.
function heroTail(d,root){
  const jets=new SplatBuilder(),lights=new SplatBuilder()
  mould(d,black,0,.745,2.239,1.819,.449,.089,.029,.28,.041)
  mould(d,carbon,0,.423,2.25,1.914,.258,.162,.047,.46,.097)
  mould(d,trim,0,.305,2.228,1.842,.065,.184,.024,.5,.077)
  mould(d,black,0,.559,2.254,1.851,.084,.15,.026,.16,.077)
  mould(d,steel,0,.606,2.282,1.84,.018,.036,.008,.59,.069)
  mould(d,steel,0,.753,2.292,.489,.218,.019,.017,.68)
  mould(d,0xf2e8c4,0,.753,2.303,.462,.193,.011,.012,.5,0,.79)
  badge(d,'PARZIVAL',0,.745,2.313,.0106,0x172d52,.29)
  for(const s of sides){
    d.box(0x8b1c19,0,.754+s*.079,2.31,.45,.012,.008)
    d.box(white,s*.169,.868,2.312,.062,.014,.019,0,0,0,.33,2.1)
    tailOptics(d,s)
    deckTrim(d,s)
    lights.add(s*.57,.69,2.392,.213,.063,.041,[0,0,0],3.6,.03,.01,.39)
    lights.add(s*.76,.77,2.388,.067,.069,.049,[0,0,0],3.1,.04,.01,.34)
    if(!sample)lights.add(s*.54,.075,2.66,.32,.021,.486,[0,0,0],1.9,.008,.002,.132)
    const p=s*.641
    exhaust(d,p,.211,2.37,.084,true)
    d.box(black,s*.47,.236,2.036,.113,.21,.432)
    d.box(0xb12c1a,s*.789,.441,2.321,.163,.048,.012,0,0,0,.51,.46)
    // Splayed sheet-metal vent. Three nested baffles expose the lit core.
    const x=.592*s
    airbox(d,x,s)
    d.box(black,x,1.161,1.977,.36,.433,.035)
    for(let j=0;j<7;j++){
      const k=j/6
      d.link(steel,[x+s*(.154+.046*k),1.146+.282*k,1.35+.946*k],[x+s*(.154+.046*k),1.112+.289*k,1.35+.946*k],.009,.82,0,0,6)
    }
    d.box(trim,x+s*.169,1.201,1.674,.025,.212,.049,.105,s*.046,0,.58)
    for(let i=-1;i<2;i++){
      d.box(0x1a2228,x,1.186+i*.125,2.214,.352,.026,.286,-.099,0,0,.68)
      d.box(0x578cb9,x,1.17+i*.125,2.151,.325,.046,.039,0,0,0,.31,-2)
    }
    for(let i=0;i<6;i++)d.box(steel,x,1.186+(i-2.5)*.094,2.19,.373,.012,.081,.066,0,0,.52)
    for(let k=0;k<12;k++){
      const u=k/12
      jets.add(x,1.176+.027*sin(6*u),2.379+u*.471,.084+.031*u,.101+.028*u,.123,[0,0,0],.063+.74*(1-u)**6,.712+.81*(1-u)**4,2.37,.131*(1-u)**2)
      jets.add(p,.211,2.4+u*.48,.04,.04,.061,[0,0,0],.77*(1-u),1.32*(1-u),3.54,.34*(1-u)**2)
    }
    d.tube(trim,[[s*.857,.625,2.229],[s*.924,.687,2.141],[s*.942,.841,1.969],[s*.923,.943,1.689]],.021,.47,0,14)
    d.box(steel,s*.912,.623,2.216,.105,.061,.148,.176,s*-.41,.108,.69)
    d.box(amber,s*.959,.773,1.907,.024,.045,.113,.142,0,0,.65,.84)
    const chase=[[1.73,.567,2.273],[1.924,.62,2.211],[1.968,.725,2.075],[1.954,.919,1.811],[1.923,.939,1.423],[1.878,.947,.877],[1.578,1.087,.81],[1.068,1.261,.859],[.618,1.288,1.461]]
    for(let k=0;k<4;k++){
      const path=chase.map(([x,y,z])=>[s*(x*.5+k*.017),y+.017*k,z])
      d.tube([carbon,0x6a3524,steel,black][k],path,k===2?.014:.019,.46,0,29)
    }
    for(const z of [1.02,1.32,1.721])d.box(steel,s*.976,.979,z,.134,.082,.047,0,0,.746*s,.78)
    // Triple voltage leads and ceramic insulators on the turbine housing.
    for(let i=0;i<3;i++){
      const b=.183+i*.089
      d.link(steel,[s*b,.989,1.084],[s*b,1.209,1.084],.036,.72)
      for(let j=0;j<4;j++)d.hoop(alloy,s*b,1.081+j*.025,1.084,.036,.008,.54,0,'y',8)
      d.tube([0x863719,0xcdb24c,carbon][i],[[s*b,1.211,1.084],[s*b,1.261,1.164],[s*(b+.08),1.292,1.43],[s*.348,1.194,1.588]],.014,.38)
    }
    d.tube(steel,[[x,1.031,1.844],[x,1.225,1.249],[s*.533,1.327,.91],[s*.402,1.312,.776]],.037,.79)
  }
  for(let i=-4;i<=4;i++)d.box(trim,i*.115,.235,2.15,.019,.117,.325,.111)
  d.box(carbon,0,1.014,1.479,.802,.101,1.367,.061,0,0,.481)
  for(let i=0;i<10;i++){
    const y=1.13-i*.009,z=1.417+i*.081
    d.box(0x292d32,0,y,z,.754,.043,.065,.364,0,0,.53)
    d.box(0x5c6060,0,y+.016,z+.023,.752,.008,.011,.364,0,0,.59)
  }
  for(const s of sides){
    d.box(carbon,s*.308,1.137,1.791,.103,.065,.834,.109,0,0,.55)
    d.box(steel,s*.313,1.181,1.766,.061,.024,.591,.109,0,0,.68)
    for(const z of [1.562,1.682,1.802,1.922,2.042]){
      const y=1.257-.109*(z-1.3)
      d.link(black,[s*.314,y-.045,z],[s*.314,y-.023,z],.019,.31,0,0,8)
      d.hoop(steel,s*.314,y-.024,z,.013,.003,.77,0,'y',8)
    }
    d.tube(0x733926,[[s*.096,1.238,1.332],[s*.173,1.248,1.473],[s*.199,1.18,1.643],[s*.214,1.132,2.102],[s*.333,1.07,2.196]],.025,.58,0,20)
    d.tube(0xbd9364,[[s*.114,1.241,1.334],[s*.192,1.233,1.475],[s*.227,1.192,1.648],[s*.251,1.143,2.103],[s*.379,1.094,2.197]],.013,.63,0,20)
    for(const z of [1.683,1.872,2.017])d.box(steel,s*.223,1.244-(z-1.32)*.104,z,.098,.022,.021,.055,0,0,.7)
    mould(d,black,s*.416,.422,2.331,.251,.134,.025,.011,.32)
    for(let i=0;i<5;i++)d.box(trim,s*.416,.376+i*.023,2.345,.233,.009,.022,.299,0,0,.43)
    d.box(steel,s*.108,.456,2.337,.184,.012,.016,0,0,0,.51)
    d.box(steel,s*.108,.417,2.337,.184,.012,.016,0,0,0,.51)
    for(const v of [-1,1])d.link(steel,[s*.203,.753+v*.066,2.309],[s*.203,.753+v*.066,2.32],.007,.81,0,0,6)
  }
  d.box(0x3d4142,0,1.159,1.615,.253,.067,.265,.086,0,0,.56)
  for(let i=-4;i<=4;i++)d.box(steel,i*.025,1.192,1.614,.014,.039,.238,.086,0,0,.75)
  d.box(black,0,1.121,1.993,.219,.112,.322,.094,0,0,.53)
  for(let i=-2;i<=2;i++)d.box(0x82563f,i*.04,1.157,2.025,.021,.094,.265,.092,0,0,.57)
  d.link(steel,[0,1.076,1.241],[0,1.334,1.241],.132,.72,0,0,24)
  for(let i=0;i<5;i++)d.hoop(carbon,0,1.194+i*.033,1.241,i===4?.156:.129,.013,.29,0,'y',24)
  d.link(alloy,[0,1.323,1.241],[0,1.384,1.241],.146,.64,0,0,24)
  d.box(black,0,1.39,1.241,.201,.039,.061,0,0,0,.49)
  const brakeGlow=lights.finish(root),jetGlow=jets.finish(root)
  return (time,brake,boost)=>{brakeGlow(time,.21+.79*brake);jetGlow(time,boost*(.93+.07*sin(time*41)))}
}

function cockpit(d){
  d.box(black,0,.617,-.641,1.624,.338,.483,0,0,0,.22)
  d.box(trim,0,.682,-.548,1.606,.198,.313,.159)
  d.box(carbon,0,.423,.093,.27,.351,1.034)
  d.box(steel,0,.625,.029,.177,.053,.221)
  d.link(steel,[0,.637,.031],[0,.805,-.021],.012,.73)
  d.egg(black,0,.818,-.023,.043,.044,.043)
  d.box(black,0,.65,.029,.157,.029,.199,.019)
  for(let i=0;i<5;i++)d.egg(carbon,0,.661+i*.017,.021-i*.006,.071-.011*i,.021,.081-.011*i,.31,.026)
  d.box(trim,0,.603,.332,.229,.063,.245,.016)
  d.box(black,0,.614,.191,.207,.051,.108)
  for(let i=-2;i<=2;i++)d.box(steel,i*.037,.636,.191,.024,.027,.065,-.117,0,0,.56)
  d.box(0x2e2a25,.833,.542,-.057,.028,.317,1.421)
  d.box(0x191918,.812,.652,.151,.056,.145,.452)
  d.box(steel,.771,.668,.117,.028,.037,.27)
  for(let i=-4;i<=4;i++)d.box(0x17191a,.806,.552,-.442+i*.026,.046,.087,.012,.311)
  d.link(0x514843,[-.781,.383,-.507],[-.089,.383,-.507],.061,.16,.089)
  for(let i=-1;i<=1;i++){
    const x=-.435+i*.112
    d.link(steel,[x,.568,-.492],[x,.424,-.388],.019,.31,.017)
    d.box(black,x,.393,-.392,.076,.088,.023,-.49)
    for(let j=0;j<4;j++)d.box(trim,x,.369+j*.016,-.37-j*.008,.069,.006,.009,-.49)
  }
  for(const s of sides){
    const x=s*.456
    d.box(black,x,.365,.212,.471,.149,.542)
    d.egg(0x231f20,x,.432,.196,.257,.059,.288,.039)
    for(let i=0;i<7;i++){
      const y=.484+.009*cos(i*.879)
      d.egg(i%2?0x393536:0x363434,x,y,.014+i*.055,.181,.041,.049,.053,.117,0,0,9)
      d.egg(0x323033,x,.566+i*.064,.355+i*.012,.186,.049,.043,.054,.162,0,0,8)
    }
    for(const m of sides){
      const side=x+m*.163
      d.tube(0x544d4a,[[side,.513,-.026],[side,.517,.317],[side,.627,.338],[side,.96,.397]],.005,.057,0,15)
      d.link(steel,[x+m*.061,.931,.509],[x+m*.061,1.096,.53],.011,.69)
    }
    d.box(carbon,s*.752,.514,.227,.061,.118,.106,-.065)
    d.box(ruby,s*.752,.573,.227,.049,.022,.052,-.067,0,0,.14,.38)
    d.box(0x17181a,x,.331,-.266,.437,.034,.297,.043,0,0,.11)
    for(let j=-6;j<=6;j++)d.box(0x353233,x+.028*j,.349,-.269,.009,.011,.25,.041,0,0,.08)
    d.box(carbon,x,.737,.492,.501,.563,.127,.19)
    d.egg(0x36302e,x,1.054,.544,.164,.115,.096,.084,.177)
    d.egg(0x322d2d,x,1.048,.536,.158,.088,.113,.077,.177)
    for(let j=0;j<7;j++)d.box(0x303039,x,.536+j*.065,.373+j*.013,.318,.059,.083,.19)
    for(const j of sides){
      d.egg(0x202324,x+j*.194,.74,.399,.076,.302,.099,.23,.201)
      d.egg(trim,x+j*.211,.49,.163,.058,.057,.247,.14)
    }
    d.box(steel,s*.891,.243,0,.113,.028,1.657,0,0,0,.72)
    d.link(black,[s*.65,.452,.379],[s*.805,1.128,.612],.048,.13,.013)
  }
  for(const p of [-.74,.319,.652]){
    d.box(0x12151a,p,.754,-.376,.141,.089,.085,.104)
    for(let i=-3;i<=3;i++)d.box(steel,p+i*.017,.75,-.332,.004,.078,.009,.093,0,0,.46)
  }
  d.box(black,.516,.597,-.392,.494,.168,.029)
  d.box(steel,.512,.625,-.37,.102,.023,.021)
  d.box(trim,-.393,.597,-.385,.466,.14,.062)
  for(let i=-2;i<=2;i++)d.box(black,-.381+i*.044,.592,-.347,.029,.051,.029,.145)
  mould(d,trim,0,.771,-.37,.318,.237,.108,.021,.22)
  mould(d,iron,0,.774,-.31,.302,.195,.024,.015,.47)
  mould(d,black,0,.774,-.298,.292,.188,.02,.011,.14)
  for(let i=-1;i<=1;i++){
    const x=i*.083
    d.box(iron,x,.893,-.383,.073,.012,.097,0,0,0,.39)
    for(let y=-2;y<=2;y++)d.box(black,x+y*.011,.899,-.383,.006,.005,.073)
  }
  d.box(0x161619,0,.607,-.28,.255,.147,.303,-.361,0,0,.21)
  d.box(steel,0,.668,-.199,.197,.011,.146,.378,0,0,.55)
  for(let i=-1;i<=1;i++){
    d.link(trim,[i*.064,.67,-.231],[i*.064,.699,-.212],.028,.32)
    for(let j=0;j<3;j++)d.box(0x5d6265,i*.063,.675-j*.014,-.17+.022*j,.043,.033,.017,-.301,0,0,.48)
  }
  for(const side of sides){
    for(let i=0;i<3;i++)d.tube([0x68411a,0xeeb733,0x723729][i],[[side*.144,.877-i*.042,-.407],[side*(.167+i*.013),.764,-.291],[side*.135,.632,-.139]],.008,.24)
  }
  for(let j=0;j<3;j++){
    const y=.83-j*.055,z=-.277+j*.006
    const c=[0xff6337,0x69ff57,amber][j]
    mould(d,carbon,0,y,z-.006,.283,.054,.039,.008,.28)
    mould(d,0x06090b,0,y,z+.013,.257,.045,.007,.007,.22)
    badge(d,['2045','1985','1955'][j],0,y,z+.018,.00494,c,2.41)
    for(const s of sides){
      badge(d,['27','26','12'][j],s*.091,y,z+.018,.0036,c,1.44)
      d.box(c,s*.046,y,z+.018,.003,.003,.002,0,0,0,.17,1.4)
      d.link(iron,[s*.136,y,z+.012],[s*.136,y,z+.017],.0032,.71,0,0,6)
      d.box(c,s*.118,y,z+.018,.002,.012,.002,0,0,0,.2,.67)
    }
  }
  d.link(carbon,[0,1.193,-.423],[0,1.266,-.292],.015)
  mould(d,black,0,1.191,-.444,.274,.084,.03,.017,.31)
  mould(d,0x88999c,0,1.191,-.430,.262,.071,.023,.016,.75)
  mould(d,0x1b2937,0,1.192,-.425,.254,.064,.016,.012,.98)
  d.box(carbon,0,1.146,-.423,.061,.009,.031,-.125)
  for(const s of sides){
    const a=[s*.807,.816,-.851],b=[s*.634,1.244,-.24]
    d.link(carbon,a,b,.053,.18,.066)
    d.link(trim,[a[0]-.026*s,.818,-.85],[b[0]-.022*s,1.238,-.237],.012,.18)
    d.link(black,[a[0]-.035*s,.82,-.842],[b[0]-.028*s,1.229,-.229],.005,.26)
    d.link(black,[s*.676,1.259,-.248],[0,1.261,-.313],.021,.18)
    d.tube(trim,[[s*.746,.797,-.863],[s*.627,.817,-.916],[s*.306,.831,-.939],[0,.837,-.963]],.017,.117)
  }
  d.joint(-.212,1.293,.29,-1)
  d.box(trim,-.444,1.255,.186,.442,.039,.864)
  d.box(steel,-.413,1.227,.231,.119,.022,.279,0,0,0,.65)
  d.box(0xffe5b1,-.413,1.215,.231,.094,.015,.258,0,0,0,.13,-3)
  for(let i=-4;i<=4;i++)d.box(0xf8e2a8,-.413,1.204,.231+.026*i,.091,.004,.004,0,0,0,.32,.59)
  d.link(carbon,[-.802,.629,.458],[-.802,.629,.143],.035,.21,.049)
  d.box(carbon,-.81,.545,-.049,.038,.253,1.437,.027)
  d.box(trim,-.782,.517,-.051,.027,.047,1.251,.027)
  d.box(black,-.782,.598,.295,.018,.078,.381)
  d.box(alloy,-.767,.607,.295,.019,.026,.291)
  d.box(0x111821,-.775,.576,-.471,.021,.171,.245,.145)
  for(let i=0;i<7;i++)d.box(steel,-.759,.576,-.543+.024*i,.008,.136,.009,.145)
  for(const z of [-.177,.536]){
    d.link(steel,[-.213,1.289,z-.081],[-.213,1.289,z+.078],.027,.71)
    d.box(black,-.297,1.247,z,.137,.043,.113)
    d.box(steel,-.287,1.221,z,.102,.023,.084)
  }
  d.tube(black,[[-.806,.491,-.166],[-.744,.422,.021],[-.801,.587,.097]],.018,.122)
  d.joint()
}

function rivalTail(d,kind,L,W,paint,seed){
  const classic=kind==='classic',police=kind==='black'
  mould(d,classic?alloy:carbon,0,.367,L,W*1.94,.192,.183,.039,.69,.078)
  mould(d,black,0,.737,L,1.84,.361,.068,.034,.53,.024)
  d.box(steel,0,.648,L+.039,.403,.183,.04,0,0,0,.61)
  d.box(seed%3===1?0xe49d22:0xd6d3c7,0,.65,L+.063,.369,.144,.016,0,0,0,.37,.71)
  badge(d,String(327+seed*31),0,.644,L+.076,.016,0x102030,.41)
  d.box(white,0,.743,L+.051,.156,.016,.027,0,0,0,.63,1.35)
  mould(d,carbon,0,.46,L+.033,W*1.941,.064,.133,.018,.37,.081)
  mould(d,classic?alloy:steel,0,.271,L+.014,W*1.905,.037,.131,.012,.55,.086)
  d.box(trim,0,.212,L-.016,1.101,.088,.173)
  for(let i=-3;i<=3;i++)d.box(carbon,i*.153,.211,L+.031,.038,.154,.202,.216)
  d.box(steel,0,.836,L+.045,.107,.063,.037,.04,0,0,.79)
  d.box(classic?alloy:trim,0,.936,L+.016,1.821,.021,.073,0,0,0,.72)
  for(const j of sides){
    d.box(trim,j*.914,.669,L-.014,.071,.398,.061,.046,j*.171,0,.49)
    d.box(0xb61a11,j*.771,.371,L+.099,.166,.049,.013,0,0,0,.47,.611)
    d.box(black,j*.523,.359,L+.101,.219,.066,.017)
    d.box(steel,j*.523,.357,L+.112,.202,.014,.015,0,0,0,.61)
  }
  for(const s of sides){
    const x=s*W
    if(classic){
      const fin=[[x*.925,.954,.702],[x*.941,1.225,L-.07],[x*.85,1.209,L-.062],[x*.829,.973,.702]]
      d.band(paint,fin,fin.map(([x,y,z])=>[x,.905,z]),.69)
      d.link(alloy,fin[0],fin[1],.034,.88)
      for(let i=0;i<2;i++){
        const p=.815-i*.221
        d.link(alloy,[s*p,.776,L],[s*p,.776,L+.081],.113,.88,0,0,15)
        d.link(ruby,[s*p,.776,L+.081],[s*p,.776,L+.13],.09,.37,0,-1,15)
        d.link(0x5f1a16,[s*p,.776,L+.131],[s*p,.776,L+.141],.066,.51,0,.616,13)
        d.link(i?amber:ruby,[s*p,.776,L+.141],[s*p,.776,L+.16],.051,.39,0,i?.654:-1,12)
      }
      d.box(alloy,s*.601,.355,L+.096,.124,.326,.084,.064,0,0,.711)
    }else{
      for(let j=0;j<2;j++)d.box(0xff1a20,s*.579,.737+.065*j,L+.041,.558,.035,.035,0,0,0,.38,-1)
      d.box(amber,s*.876,.771,L+.046,.044,.108,.032,0,0,0,.43,1.06)
      if(police){
        d.box(0xeae9e4,x*.967,.596,-.035,.074,.474,1.512,0,0,0,.42)
        badge(d,'101',x*1.009,.597,-.021,.061,black,.63,s)
        d.box(steel,s*.573,.842,L+.041,.593,.021,.021,0,0,0,.73)
        d.box(white,s*.337,.669,L+.049,.103,.067,.037,0,0,0,.38,.46)
        for(let i=0;i<5;i++)d.box(0xbb1220,s*(.471+.084*i),.667,L+.049,.067,.055,.023,0,0,0,.36,.83)
      }else{
        d.box(carbon,s*.549,1.128,L-.379,.048,.281,.183,.338)
        d.box(black,s*.579,.643,L+.047,.583,.087,.047)
        for(let i=0;i<7;i++)d.box(steel,s*(.334+.081*i),.641,L+.073,.014,.065,.016,.033,0,0,.58)
        d.box(0xff2835,s*.579,.7,L+.059,.557,.013,.019,0,0,0,.41,-1)
        d.box(seed%2?0xe4dfd2:trim,s*.828,.856,L+.044,.038,.121,.023,.046,0,0,.69)
      }
    }
    exhaust(d,s*.676,.216,L+.09,.083,false)
    if(kind==='sports')exhaust(d,s*.834,.216,L+.11,.072,false)
  }
  if(kind==='sports')fin(d,L-.31,paint)
}


// Sculpt one uninterrupted shell from elliptical section rings. Each row is
// [z,y,half-width,half-height,offset-x] in chassis coordinates.
function shell(d,c,rows,power=.72,coat=.56,k=14){
  const xyz=[],ids=[]
  const powerSin=t=>Math.sign(t)*Math.abs(t)**power
  for(let j=0;j<rows.length;j++){
    const [z,y,w,h,x=0]=rows[j]
    for(let i=0;i<k;i++){
      const t=i*TAU/k,m=j*k+i,n=j*k+((i+1)%k)
      xyz.push(x+w*powerSin(cos(t)),y+h*powerSin(sin(t)),z)
      if(j)ids.push(m-k,n-k,m,m,n-k,n)
      if(j===0&&i>0&&i<k-1)ids.push(0,n,m)
      if(j===rows.length-1&&i>0&&i<k-1)ids.push(j*k,m,n)
    }
  }
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(xyz,3))
  g.setIndex(ids);g.computeVertexNormals()
  d.add(g,c,0,0,0,1,1,1,0,0,0,coat)
}

function cycle(d,footprint,paint){
  footprint.push([0,.031,.541,1.472])
  const suit=0x28212a,plum=0x4a1c25,pale=0xe0d0b6
  // Monocoque, pearled fairing, rising seat, twin rear diffuser shells.
  shell(d,carbon,[[-.594,.622,.099,.133],[-.488,.559,.222,.213],[-.201,.477,.239,.201],[.226,.569,.241,.246],[.532,.765,.181,.064]],.49,.51)
  shell(d,paint,[[-1.142,.879,.129,.041],[-1.08,.915,.223,.09],[-.93,.916,.282,.129],[-.706,.814,.302,.189],[-.557,.718,.314,.227],[-.33,.664,.302,.331],[-.187,.619,.289,.369],[.073,.532,.252,.232],[.336,.421,.168,.068]],.67,.75)
  shell(d,paint,[[-.29,.747,.14,.087],[-.089,.797,.216,.124],[.237,.774,.178,.081],[.534,.814,.262,.114],[.876,.911,.238,.096],[1.14,.984,.125,.055]],.64,.77)
  shell(d,black,[[.029,.806,.178,.051],[.342,.863,.228,.069],[.65,.946,.201,.036],[.924,1.008,.167,.026]],.56,.16)
  shell(d,0x202532,[[-1.054,.982,.087,.019],[-.903,1.043,.152,.047],[-.773,1.09,.169,.057],[-.633,1.153,.158,.022]],.82,.95)
  d.egg(trim,0,.898,-1.119,.146,.091,.054,.58)
  d.egg(white,0,.907,-1.145,.12,.067,.043,.7,0,0,0,12,3.47)
  d.egg(ruby,0,.991,1.136,.131,.042,.031,.67,0,0,0,12,-1)
  for(const s of sides){
    wheel(d,0,.953*s,.368,s>0?.288:.205,'bike')
    footprint.push([0,.953*s,.238,.379])
    const x=.149*s
    d.link(steel,[x,.359,-.954],[x,.997,-.742],.037,.68)
    d.link(bronze,[x,.382,-.947],[x,.612,-.865],.051,.69)
    d.link(steel,[s*.176,.351,.949],[s*.208,.41,.21],.053,.68)
    d.link(trim,[s*.176,.351,.949],[s*.199,.586,.307],.043,.47)
    d.hoop(steel,x,.362,-.947,.157,.016,.56,0,'x',17)
    d.egg(0x993020,x,.401,-.843,.037,.077,.064,.54)
    d.line(trim,[[x,.603,.318],[x,.337,-.281],[x,.911,-.618],[x,.759,.69]],.05,.54)
    // Inset air channels underneath the aerodynamic red shoulders.
    const path=[[s*.24,.826,-1.029],[s*.306,.816,-.788],[s*.32,.628,-.489],[s*.298,.361,-.233],[s*.255,.286,.015],[s*.207,.387,.266]]
    d.band(suit,path,path.map(([x,y,z])=>[x*1.007,y+.02,z+.093]),.57)
    d.line(pale,path,.012,.66,.01)
    for(let i=0;i<4;i++)d.link(trim,[s*.296,.741-.047*i,-.341],[s*.304,.769-.043*i,-.156],.026,.46,.024)
    d.link(trim,[0,.958,-.659],[s*.351,1.033,-.638],.034)
    d.link(steel,[x,.371,.018],[s*.221,.529,.41],.045,.76)
    d.link(carbon,[s*.22,.53,.395],[s*.271,.756,.872],.077,.49)
    d.link(steel,[s*.271,.756,.872],[s*.277,.779,.923],.068,.71)
    d.link(black,[s*.277,.779,.923],[s*.278,.782,.931],.056)
    d.line(pale,[[s*.272,.851,.555],[s*.255,.913,.793],[s*.132,.99,1.11]],.014,.65,.016)
    d.link(0xd0c6ad,[s*.306,.711,-.641],[s*.316,.883,-.79],.023,.61,.029)
  }
  // Tucked rider in a reinforced suit, separate jacket panels and helmet.
  shell(d,suit,[[-.359,1.312,.09,.091],[-.244,1.254,.206,.156],[-.15,1.218,.239,.191],[.076,1.089,.177,.189],[.16,.972,.161,.146],[.279,.95,.195,.149],[.451,.928,.15,.038]],.89,.27)
  shell(d,plum,[[-.252,1.396,.099,.052],[-.14,1.363,.181,.066],[.022,1.274,.161,.087],[.19,1.107,.145,.054],[.274,1.056,.117,.033]],.63,.39)
  shell(d,black,[[-.278,1.314,.138,.117],[-.193,1.328,.152,.117],[-.131,1.31,.122,.062]],.94,.23)
  shell(d,0x231e25,[[-.599,1.44,.062,.091],[-.548,1.458,.141,.157],[-.427,1.485,.186,.188],[-.287,1.502,.166,.142],[-.224,1.517,.096,.085],[-.201,1.527,.043,.035]],.86,.55,20)
  shell(d,0x283747,[[-.603,1.47,.097,.041],[-.566,1.473,.163,.07],[-.493,1.492,.188,.087],[-.415,1.501,.19,.047],[-.379,1.502,.176,.011]],.78,.98,18)
  shell(d,0x561620,[[-.594,1.379,.072,.032],[-.552,1.375,.14,.047],[-.462,1.399,.163,.042],[-.326,1.448,.167,.039]],.81,.55)
  for(const s of sides){
    const H=[s*.137,.943,.235],K=[s*.302,.667,-.08],F=[s*.282,.419,.282]
    const A=[s*.221,1.259,-.186],B=[s*.326,1.053,-.289],C=[s*.321,1.034,-.633]
    d.link(suit,H,K,.104,.22);d.link(black,K,F,.081,.24)
    d.egg(plum,...K,.101,.113,.112,.44,-.096)
    d.egg(trim,s*.298,.488,.24,.081,.096,.153,.32,-.59)
    d.egg(black,...F,.082,.071,.156,.37)
    d.link(suit,A,B,.083,.29);d.link(suit,B,C,.068,.23)
    d.egg(plum,...A,.102,.099,.107,.39)
    d.egg(trim,...B,.088,.091,.095)
    d.egg(black,...C,.081,.067,.087,.37)
    d.line(0xaa4039,[[s*.17,1.389,-.158],[s*.281,1.298,-.185],[s*.401,1.064,-.292],[s*.388,1.054,-.561]],.018,.37,.015)
    d.line(0xad4543,[[s*.154,1.097,.212],[s*.241,.964,.198],[s*.387,.695,-.079],[s*.367,.562,.014]],.021,.37,.022)
    d.line(0xd48d71,[[s*.209,1.302,-.06],[s*.17,1.231,.071],[s*.091,1.129,.19]],.011,.56,.014)
    d.line(0xb8b1a7,[[s*.044,1.562,-.553],[s*.058,1.674,-.437],[s*.058,1.632,-.286],[s*.044,1.549,-.211]],.023,.64,.014)
    d.link(steel,[s*.151,1.51,-.391],[s*.194,1.51,-.391],.04,.69)
  }
}

function monster(d,footprint,paint){
  footprint.push([0,0,2.195,3.46])
  for(const s of sides){
    const Z=s*1.764
    d.link(trim,[-1.47,.792,Z],[1.47,.792,Z],.149,.52)
    d.egg(carbon,0,.793,Z,.359,.292,.283,.53)
    for(const t of sides){
      const x=1.442*t
      wheel(d,x,Z,.794,.871,'truck')
      footprint.push([x,Z,.706,.904])
      d.link(steel,[t*.924,.79,Z],[t*.597,1.652,Z*.919],.113,.65)
      for(let i=0;i<7;i++)d.hoop(amber,t*(.9-.039*i),.966+i*.091,Z*(.984-i*.009),.142,.02,.61,0,'y',10)
      d.line(alloy,[[t*.88,.73,Z],[t*.66,1.41,0],[t*.81,.91,Z]],.061,.57)
      d.link(trim,[t*.638,1.076,Z],[t*.383,.78,0],.061,.31)
      d.link(bronze,[t*.83,.983,Z*.818],[t*.409,.876,0],.041,.49)
      d.link(steel,[t*.838,1.517,0],[t*.904,.712,Z],.044,.61)
      // Stamped arches with an inner wheel recess, outer flared lip and bolts.
      const edge=[],outer=[],inside=[]
      for(let i=0;i<=15;i++){
        const a=i*PI/15
        const y=1.183+.683*sin(a),z=Z+.911*cos(a)
        edge.push([t*1.334,y,z]);outer.push([t*1.282,y+.105,z+.037*cos(a)]);inside.push([t*1.05,y+.127,z+.037*cos(a)])
        if(i%2===1)d.link(steel,[t*1.292,y+.055,z],[t*1.336,y+.055,z],.022,.67,0,0,6)
      }
      d.band(trim,edge,outer,.276);d.band(paint,outer,inside,.68)
      d.line(black,edge,.027,.23,.033)
    }
  }
  d.box(trim,0,1.461,0,2.026,.29,5.013)
  shell(d,paint,[[-2.611,1.882,.981,.244],[-2.51,1.867,1.1,.307],[-1.91,1.888,1.114,.329],[-1.221,1.878,1.121,.352],[.734,1.871,1.114,.339],[2.409,1.868,1.107,.323],[2.574,1.86,1.067,.314]],.25,.66,20)
  d.box(carbon,0,2.199,1.594,1.901,.084,1.844)
  d.box(black,0,1.89,-2.601,1.571,.437,.107)
  d.box(steel,0,1.494,-2.638,2.39,.246,.192,0,0,0,.66)
  for(let i=0;i<6;i++)d.box(steel,0,1.726+i*.067,-2.666,1.419,.021,.024)
  d.quad(glass,[-.989,2.18,-1.451],[.989,2.18,-1.451],[.951,2.793,-1.153],[-.951,2.793,-1.153],.96)
  d.quad(glass,[-1.01,2.182,.648],[1.01,2.182,.648],[.964,2.818,.638],[-.964,2.818,.638],.937)
  d.box(trim,0,2.501,.659,.041,.631,.019)
  d.box(trim,0,2.492,-1.29,.047,.691,.035,.455)
  d.box(black,0,1.17,0,1.461,.448,1.912)
  for(let j=0;j<6;j++)d.box(steel,0,.925,j*.181-.48,1.289,.057,.064,.03,0,0,.69)
  d.box(black,0,1.864,2.587,1.449,.373,.067)
  for(let j=0;j<5;j++)d.box(steel,0,1.727+j*.068,2.624,1.368,.023,.027,.104,0,0,.56)
  d.box(black,0,1.872,2.65,.433,.221,.058)
  badge(d,'07',0,1.871,2.691,.029,0xf7ad49,1.46)
  d.box(black,0,1.276,2.454,1.103,.288,.239)
  d.hoop(bronze,0,1.161,2.564,.153,.037,.69,0,'z',14)
  d.box(black,0,2.224,-1.917,.862,.067,1.184)
  for(let i=0;i<7;i++)d.box(steel,0,2.271,-2.332+i*.084,.745,.036,.041,.36,0,0,.56)
  d.link(steel,[-.886,2.619,.969],[.87,2.213,1.585],.051,.69)
  d.link(steel,[.886,2.619,.969],[-.87,2.213,1.585],.051,.69)
  d.box(black,0,2.966,-.732,1.799,.203,.219)
  d.box(paint,0,2.811,-.232,2.097,.138,1.996,0,0,0,.72)
  for(const s of sides){
    const x=s*1.031
    d.line(paint,[[x,2.144,-1.473],[x,2.811,-1.176],[x,2.813,.669],[x,2.11,.677]],.091,.69,.103)
    d.box(paint,x,2.459,.071,.128,.669,.095)
    d.quad(glass,[x,2.176,-1.429],[x,2.777,-1.169],[x,2.766,.657],[x,2.159,.659],.9)
    d.line(black,[[x*1.09,2.17,-1.235],[x*1.1,1.583,-1.061],[x*1.091,1.549,.634],[x*1.09,2.171,.659]],.021,.21,.018)
    d.box(steel,x*1.092,2.003,.427,.068,.062,.236,0,0,0,.69)
    d.box(0xd29b3c,x*1.087,1.793,.023,.031,.096,2.004,.057,0,0,.41)
    d.box(black,x*1.089,1.819,-.039,.071,.457,.593)
    badge(d,'07',x*1.129,1.821,-.043,.049,0xe4cfa1,.91,s)
    d.link(trim,[x,2.251,-1.19],[s*1.392,2.344,-1.119],.057)
    d.box(trim,s*1.42,2.387,-1.136,.217,.31,.151,.061,s*.16)
    d.box(steel,s*1.406,2.383,-1.051,.167,.244,.03,.061,s*.16,0,.92)
    d.line(steel,[[x,1.164,-.817],[1.233*s,1.129,-.653],[s*1.233,1.129,.672],[x,1.164,.856]],.051,.62)
    d.box(black,s*1.109,1.119,0,.216,.038,1.416)
    d.box(steel,s*.926,1.895,2.599,.285,.517,.106)
    d.box(amber,s*.928,1.992,2.668,.198,.09,.022,0,0,0,.56,.91)
    d.box(white,s*.928,1.738,2.668,.198,.066,.022,0,0,0,.56,.49)
    d.box(black,s*.78,1.463,2.726,.147,.255,.119,.091)
    d.line(steel,[[s*.717,1.43,-2.717],[s*.617,1.821,-2.806],[s*.57,2.11,-2.787],[0,2.11,-2.787]],.054,.638)
    d.line(black,[[s*.739,1.514,-2.691],[s*1.15,1.496,-2.75],[s*1.258,1.883,-2.725],[s*.662,1.882,-2.786]],.05,.47)
    d.line(steel,[[x,2.026,1.928],[x,2.831,.769],[x,2.056,.768]],.067,.69)
    d.box(ruby,x*.906,1.871,2.655,.21,.127,.041,0,0,0,.47,-1)
    d.box(white,x*.887,1.913,-2.631,.257,.219,.088,0,0,0,.61,2.64)
    d.link(carbon,[x,1.793,1.946],[x,2.576,2.194],.098,.51)
    d.link(steel,[x,2.266,2.096],[x,2.561,2.19],.109,.68)
    d.link(black,[x,2.558,2.185],[x,2.577,2.198],.088,.26)
    for(let i=0;i<3;i++){
      const X=s*(.143+.289*i)
      d.link(trim,[X,2.956,-.651],[X,2.956,-.909],.132)
      d.link(white,[X,2.956,-.918],[X,2.956,-.954],.107,.35,0,3.016)
    }
  }
  d.box(steel,0,1.497,2.64,2.376,.184,.215)
  d.link(steel,[-1.021,2.838,.769],[1.021,2.838,.769],.066,.76)
}

const colors=[0xc45b20,0x8a181f,0x0f5253,0xf4b133,0x506883,0xcd2f2d,0x273e68,0xbcb9a8,0x352642,0xc1c7c3,0x395140]
export function makeVehicle(kind,seed=1){
  const root=new T.Group(),control=new T.Vector4(0,0,0,0),burn=new T.Vector2(),footprint=[]
  root.name=kind+' '+seed
  if(kind==='hero')root.userData.damage={value:0}
  const d=coach(root,control,burn),hero=kind==='hero',glasswork=hero?coach(root,control,burn,true):null
  const paint=hero?0xadb5ba:kind==='black'?0x0d141f:kind==='truck'?0x263445:kind==='bike'?0xbe1622:colors[(Math.abs(seed)*3+Math.floor(Math.abs(seed)/5))%colors.length]
  let tail=null,controls=null
  if(kind==='bike')cycle(d,footprint,paint)
  else if(kind==='truck')monster(d,footprint,paint)
  else{
    chassis(d,glasswork,kind,paint,footprint,seed)
    footprint.push([0,0,1.571,3.097])
    if(hero){cockpit(d);controls=drivingControls(root,d,control,burn,badge);tail=heroTail(d,root)}
  }
  d.finish();glasswork?.finish();shadows(root,footprint)
  root.userData.drive=(distance=0,steer=0,brake=0,boost=0,door=0,time=0,entry=0,speed=0,rpm=0)=>{
    if(root.userData.damage?.value>.22){brake=0;boost=0}
    control.set(distance,steer,brake,door)
    burn.set(boost,time)
    controls?.(steer,time,entry,speed,rpm)
    tail?.(time,brake,boost)
  }
  root.userData.drive()
  return root
}








