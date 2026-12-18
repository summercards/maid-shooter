import {lettering} from './race-canal.js'

const iron=0x343739,trim=0x966f48,wood=0x77452d
const coats=[0x293842,0xbd512b,0x3e5154,0x736349,0x156370,0x584747,0xc0934c,0x333039,0x676575,0xc5443d,0x2c434e]
const faces=[0xa16246,0xd8a482,0x835946,0xc28661,0xe0ae89,0x714739]
const signs=['GRAND','AVENUE','PALACE','RADIO','METRO','DINER','BAKERY','HOTEL','CITY','RIALTO']
const ink=[0xffbc6c,0x90dffd,0xfff1d5,0xff4434]
const pick=(r,a)=>a[Math.floor(a.length*r())]

export function spectator(b,rand,x,z,festival){
  const jacket=pick(rand,coats),skin=pick(rand,faces),hair=pick(rand,[0x2c221f,0x68462c,0x373334,0x946248])
  const rise=rand()*.194,hip=.88+rise*.52,neck=1.43+rise
  const lean=(rand()-.5)*.19,head=x+lean
  const clap=rand()<(festival?.84:.32)
  const step=(rand()-.41)*.187
  for(const side of [-1,1]){
    const foot=x+side*(.172+step*.31),dz=z+step*side
    const knee=[foot,.475+rise*.29,dz+.068]
    b.beam([foot,.086,dz],knee,.119,iron,0,.142)
    b.beam(knee,[x+.086*side,hip,z],.15,iron,0,.164)
    b.cube(foot,.071,dz+.05,.158,.14,.278,0x2a2220)
    const waving=clap&&(side>0||rand()<.41)
    const elbow=[head+side*(waving?.397:.275),neck+(waving?.06:-.364),z+.048]
    b.beam([head+.134*side,neck-.073,z],elbow,.131,jacket)
    if(waving){
      b.beam(elbow,[head+side*.399,neck+.504,z+.17],.105,skin,0,.106,'wave')
    }else{
      b.beam(elbow,[head+.165*side,hip+.069,z+.154],.108,jacket)
      b.emit('cap',skin,head+.165*side,hip+.032,z+.153,.062,.086,.066)
    }
  }
  b.beam([x,hip-.053,z],[head,neck-.039,z],.401,jacket,0,.252)
  b.emit('cap',jacket,head,neck-.124,z,.245,.14,.126)
  b.pole(head,neck,z,.067,.179,skin)
  b.emit('cap',skin,head,neck+.178,z+.019,.112,.15,.132)
  b.emit('cap',hair,head,neck+.257,z-.011,.124,.109,.138)
  if(rand()<.31)b.cube(head,neck+.235,z+.13,.213,.036,.189,jacket)
  if(rand()<.45)b.cube(head,neck-.095,z+.126,.239,.063,.014,0xf5dcae)
  b.emit('cap',0x353434,x,.004,z,.334,.018,.201)
}
export function streetLamp(b,park){
  const h=park?4.98:4.16
  b.pole(0,h*.47,0,.075,h*.941,iron)
  b.pole(0,.387,0,.158,.777,iron)
  for(const [y,r] of [[.089,.228],[.728,.188],[.906,.131],[h-.473,.12],[h-.25,.214]])
    b.pole(0,y,0,r,.114,trim)
  if(park){
    b.emit('orb',0xffdb96,0,h+.07,0,.298,.442,.302,0,0,0,2.03)
    b.emit('tip',iron,0,h+.604,0,.391,.289,.391)
    b.pole(0,h+.732,0,.059,.296,iron)
    for(let k=0;k<4;k++){
      const dx=Math.cos(k*1.571),dz=Math.sin(k*1.571)
      b.beam([dx*.19,h-.273,dz*.19],[dx*.304,h+.436,dz*.304],.038,iron)
    }
  }else{
    for(const sign of [-1,1]){
      b.beam([0,h-.568,0],[.467*sign,h-.218,0],.074,iron)
      b.emit('orb',0xffd79c,.47*sign,h,0,.183,.274,.189,0,0,0,2.19)
      b.pole(.461*sign,h-.228,0,.162,.091,trim)
      b.emit('tip',iron,.468*sign,h+.266,0,.266,.182,.266)
    }
  }
  b.mist(0,h,0,.778,.543,.59,1,.59,.25,.122)
}
export function bench(b){
  for(let i=0;i<4;i++){
    b.cube(0,.51,i*.137-.173,2.03,.073,.117,wood)
    b.cube(0,.66+i*.124,-.25-i*.035,2.03,.108,.069,wood,-.254)
  }
  for(const side of [-1,1]){
    for(const z of [-.219,.224])b.cube(.822*side,.257,z,.08,.518,.077,iron)
    b.cube(.822*side,.746,-.314,.086,.772,.084,iron,-.254)
    b.cube(.822*side,.625,.227,.071,.237,.073,iron)
    b.cube(.822*side,.731,-.011,.086,.074,.531,iron)
  }
}
export function vendor(b,rand){
  const canopy=pick(rand,[0x972c2d,0xc78b33,0x31443e,0x145066])
  b.cube(0,.631,0,2.119,.929,1.083,0x5b5d5a)
  b.cube(0,1.074,0,2.3,.094,1.159,0x92938d)
  for(const side of [-1,1]){
    b.pole(.984*side,1.574,0,.047,1.931,iron)
    b.emit('pole',iron,.756*side,.273,.53,.256,.126,.256,1.571)
    b.emit('pole',trim,.756*side,.273,.589,.157,.148,.157,1.571)
    for(let j=0;j<13;j++){
      const x=(j-6)*.188,col=j%2?canopy:0xd8c2a3
      b.cube(x,2.504,.42*side,.189,.071,.932,col,side*.365)
      b.cube(x,2.237,side*.85,.189,.186,.064,col)
    }
  }
  for(let i=0;i<5;i++){
    const x=(i-2)*.407
    b.cube(x,1.183,.259,.388,.19,.492,0x966037)
    for(let j=0;j<3;j++)b.emit('cap',pick(rand,[0xe89f21,0xbb3822,0x6b932c]),x+(j-1)*.12,1.31,.315,.096,.131,.121)
  }
}
export function theatre(b,basis,side,rand,w){
  const name=pick(rand,signs),color=pick(rand,ink)
  const h=name.length*1.67+1.13,x=side*(w*.5-1.38)
  const sign=basis.clone()
  const hinge=basis.clone().makeRotationY(side*Math.PI*.5).setPosition(x,5.49+h*.5,1.67)
  b.set(sign.multiply(hinge))
  b.cube(0,0,0,2.44,h,.56,0x242a2e)
  for(const dir of [-1,1]){
    b.cube(dir*1.14,0,.304,.091,h,.142,trim)
    b.lit(dir*.973,0,.32,.061,h-.35,.075,color,2.1)
    b.lit(0,dir*(h*.5-.21),.32,2.11,.06,.073,color,2.15)
    b.cube(0,h*.4*dir,0,3.61,.123,.113,iron)
  }
  for(let i=0;i<name.length;i++)lettering(b,name[i],.061,(name.length*.5-i-.5)*1.647,.375,1.244,color,2.67)
  b.set(basis)
  b.cube(0,4.42,1.72,w*.91,1.628,3.53,0x363333)
  b.lit(0,4.41,3.516,w*.89,1.219,.107,0xffdcc1,.82)
  b.lit(0,3.578,1.64,w*.884,.063,3.323,0xffc577,1.73)
  for(const side of [-1,1]){
    b.cube(side*(w*.455-.31),3.644,1.931,.193,.152,3.51,trim)
    b.beam([side*w*.376,7.47,.092],[side*w*.376,5.174,3.29],.125,iron)
    b.lit(0,4.41+.709*side,3.531,w*.91,.091,.087,color,2.14)
  }
  lettering(b,name+'  42',0,4.414,3.615,.768,0x812127,.72)
}
