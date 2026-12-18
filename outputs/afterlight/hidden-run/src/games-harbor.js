import {pi,sin,cos} from './games-core.js'
import {randomStream} from './gaussian.js'
const timber=0x733f28,mahogany=0x421c13,tar=0x251619,linen=0xece6cc,gilt=0xf4be57,red=0xb1322f,
  pale=0xe3ded1,stone=0xa1a2a1,slate=0x63656f,black=0x232633,glass=0x4f93af
export function frigate(b,X,Z,s){
  const rng=randomStream(135*Z+127)
  const box=(c,x,y,z,w,h,d)=>b.box(c,X+x*s,y*s,Z+z*s,w*s,h*s,d*s)
  const beam=(c,u,v,w)=>b.beam(c,[X+u[0]*s,u[1]*s,Z+u[2]*s],[X+v[0]*s,v[1]*s,Z+v[2]*s],w*s)
  for(let i=-10;i<=10;i++){
    const z=i*.746,flare=Math.abs(i/10)**3,w=2.428-flare*1.914,deck=1.946+Math.floor(flare*4)*.27
    for(let j=0;j<6;j++)box([mahogany,mahogany,timber,mahogany,0x98472d,0xc8894b][j],0,(j+.5)*deck/6,z,w*(1.58+.081*j),deck/6+.005,.75)
    for(const side of [-1,1]){
      box(gilt,w*side,deck-.53,z,.118,.091,.754)
      box(mahogany,w*side,deck+.218,z,.119,.541,.138)
      box(timber,w*side,deck+.486,z,.156,.148,.754)
      if(i%2===0){
        box(tar,w*.977*side,deck-.924,z,.224,.454,.414)
        box(gilt,w*1.037*side,deck-.621,z,.168,.12,.513)
      }
    }
    if(!flare||Math.abs(i)<=7)box(0xe1ab74,0,deck+.021,z,.11,.119,.735)
  }
  box(0x70351c,0,2.833,-5.363,2.724,1.5,2.293)
  box(mahogany,0,3.63,-5.363,3.072,.223,2.52)
  for(let j=0;j<4;j++)box(0xfec779,-.924+j*.612,3.032,-4.193,.414,.481,.151)
  for(let j=-1;j<=1;j++){
    const z=j*4.08,top=11.83-j*j*1.93
    box(mahogany,0,top*.5,z,.27,top,.292)
    box(gilt,0,top-.224,z,.365,.166,.343)
    box(timber,0,top-1.18,z,1.242,.165,1.091)
    for(let q=0;q<3;q++){
      const y=3.253+q*(top-4.09)/3,span=(top-4.64)/3,w=3.35-.662*q-j*j*.391
      box(mahogany,0,y+span,z,2*w+.481,.123,.15)
      for(let n=-5;n<=5;n++)for(let p=0;p<5;p++){
        const f=p/5,t=n/5,d=(1-t*t)*sin((f+.08)*pi)*.564
        box(n===-5||p===4?0xcbb89c:linen,t*w,y+span*(f+.1)+.317*(1-t*t)*(1-f),z+d+.118,w*.208,span/5+.037,.19)
      }
      for(const u of [-1,1])beam(tar,[0,top-.62,z],[w*u,y+span,z],.041)
    }
    for(let i=0;i<7;i++)box(i<2?gilt:red,.164+i*.249,top-.29+i*.021,z+((i>>1)%2)*.119,.258,.695-i*.077,.131)
    for(const side of [-1,1]){
      for(let m=-2;m<=2;m++)beam(tar,[side*2,2.03,z+m*.513],[0,top-1.14,z],.042)
      for(let m=1;m<10;m++)box(tar,side*2*(1-m*.069),2.2+(top-3.52)*m*.069,z,.059,.059,2.116*(1-.069*m))
      if(j===0)for(let i=0;i<3;i++)box(i===0?mahogany:timber,side*(.77+rng()*.783),2.36,z-1.39+i*.852,.57,.668,.58)
    }
  }
  beam(mahogany,[0,2.357,6.24],[0,4.764,10.51],.184)
  beam(tar,[0,4.764,10.51],[0,9.541,4.18],.051)
}
export function harbor(b){
  const {box,beam}=b,rng=randomStream(8173)
  // Fortified sea wall, projecting gallery, projecting embrasures and banners.
  for(let j=0;j<21;j++){
    const z=41-j*4.1
    box(slate,19.131,6.273,z,1.92,12.54,4.137)
    box(stone,18.241,6.32,z,.871,13.57,.694)
    for(let i=0;i<5;i++)box(i%2?stone:pale,18.239,i*3.16,z,1.38,.387,1.13)
    for(let i=0;i<4;i++){
      box(black,18.147,9.173+i*.59,z-2.07,.126,.62,1.51-i*.226)
      box(glass,18.084,9.21+i*.572,z-2.07,.095,.567,.914-.144*i)
    }
    for(let i=0;i<3;i++)box(pale,18.334,13.55,z-1.37*i,.811,1.073,.812)
    if(j%3===0){
      box(red,17.486,9.71,z, .183,4.827,1.215)
      box(gilt,17.372,10.422,z,.112,1.713,.238)
      box(gilt,17.378,10.726,z,.118,.33,.991)
      box(black,17.726,12.432,z,.872,.14,1.755)
    }
    for(let i=0;i<13;i++)box(i%3?0x29741c:0x6a922b,17.55-rng()*2.79,rng()*1.98,z-4*rng(),1,1.546,1.086)
  }
  // Cathedral tracery: recessed lancets, a circular rose and projecting ribs.
  for(let bay=0;bay<8;bay++){
    const x=-6-bay*7
    for(let j=0;j<26;j++){
      const a=j*2*pi/26
      box(j%2?pale:stone,x+1.43*cos(a),14.67+1.43*sin(a),-39.648,.213,.369,.343,0,0,a)
      if(j%3===0)beam(pale,[x,14.67,-39.6],[x+1.379*cos(a),14.67+1.379*sin(a),-39.6],.105)
    }
    for(const s of [-1,1]){
      box(pale,x+2.146*s,9.899,-39.637,.467,11.933,.557)
      for(let j=0;j<9;j++)box(pale,x+s*(2.166-j*.245),15.988+.317*j,-39.679,.412,.479,.62)
    }
    box(slate,x,4.674,-39.313,6.983,1.478,.713)
    box(pale,x,5.311,-39.233,7,.362,1.03)
    box(stone,x-3.22,6,-37.991,1.12,12,3.86)
    beam(pale,[x-3.22,12,-36.225],[x-3.22,17,-39.574],.799)
    for(let i=0;i<3;i++)box(red,x-3.22,22.537+i*.612,-39.892,1.518-i*.388,.79,1.28-i*.378)
  }
  // Market stalls with striped canopies and baskets. The interior quay is busy.
  for(let j=0;j<10;j++){
    const z=53.2-j*5.818,x=-9.4
    for(const s of [-1,1])for(const t of [-1,1])box(timber,x+1.033*s,2.471,z+1.81*t,.088,2.864,.092)
    for(let i=0;i<9;i++)box(i%2?linen:j%3?red:0x238c72,x,3.866,z-1.974+i*.496,2.658,.143,.49,0,0,-.209)
    box(timber,x+.834,1.642,z,.609,1.137,3.92)
    for(let i=0;i<24;i++)box([0xf1d56d,0xec5939,0x53ba34][j%3],x+.65+rng()*.568,2.22+rng()*.133,z-1.758+rng()*3.51,.173,.193,.161)
    box(mahogany,-6,1.234,z,.236,1.971,.24)
    box(gilt,-6,2.24,z,.35,.133,.345)
  }
  for(let j=0;j<7;j++){
    const z=4+j*8
    for(const s of [-1,1])for(let i=0;i<=4;i++){
      box(mahogany,-6.83+i*1.429,.573,z+s*.972,.222,1.522,.196)
      box(linen,-6.83+i*1.429,1.24,z+s*.972,.261,.211,.229)
    }
    for(let i=0;i<13;i++)box(i%3?0xad7241:0x985d35,-6.818+i*.468,.784,z,.415,.103,1.928)
  }
}
export function gate(b,x,z,w,y,d){
  const {box}=b
  for(let i=0;i<44;i++){
    const a=pi*(i+.5)/44,X=cos(a),Y=sin(a)
    box(i%2?pale:stone,x+(w-.34)*X,y+(w-.34)*Y,z+d*.487,.484,w*.074,.477,0,0,a)
    if(i%2===0){
      box(slate,x+(w-.271)*X,y+(w-.271)*Y,z,.314,.283,d,0,0,a)
      box(gilt,x+(w+1.836)*X,y+(w+1.836)*Y,z+d*.606,.341,.411,.516,0,0,a)
    }
    box(i%3?slate:black,x+(w+2.197)*X,y+(w+2.197)*Y,z+d*.551,.222,.665,.423,0,0,a)
  }
  for(const s of [-1,1]){
    const X=x+s*(w+1.857)
    for(let j=0;j<8;j++){
      box(pale,X,y*1.041+j*.558,z,3.285-j*.375,.612,3.15-j*.365)
      box(slate,X-s*1.723,1.4+j*1.378,z,1.243,.58,d+.42)
      box(gilt,X,1.43+j*1.37,z+d*.643,.361,.361,.234,0,0,.758)
    }
  }
}
