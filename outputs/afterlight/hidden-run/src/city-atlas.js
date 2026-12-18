import { fleet } from './city-motors.js'
import * as T from 'three'

const pi=Math.PI
const coal=0x12171e,chrome=0xa8b0b7,steel=0x4c5258,dark=0x2a3035,pallid=0xb7c1c4

export function raceGrid(scene,factory,material,rand,rolling=false){
  const group=new T.Group()
  scene.add(group)
  const a=factory(group,material),{box,cyl,add,beam,sphere}=a
  const reflect=(v=.61)=>[0,0,0,-v]
  const road=7
  const blockers=[]
  const lamps=[]
  const gates=[]
  const paint=[0x1c282e,0x243039,0x343e49,0x242831,0x343638,0x213544]
  const pick=a=>a[Math.floor(rand()*a.length)]
  // Sealed tarmac with individual lane inlays, barriers and a wire catch fence.
  box(0,road-1.52,8,34.28,3.04,127,0x263038,-3)
  for(let s of [-1,1]){
    const x=s*16.2
    for(let j=0;j<32;j++){
      const z=69-j*4
      box(x,7.571,z,.77,1.14,3.99,j%2?0x762521:0xa19a90)
      box(x,7.234,z,1.134,.46,3.99,0x584d49)
      box(x,8.169,z,.821,.067,3.99,0x878789)
      box(s*16.35,9.1,z,.063,2.49,.074,steel)
      for(let k=0;k<6;k++)box(s*16.35,8.44+.32*k,z,.034,.043,4,steel)
      if(j%2===0){
        cyl(s*15.966,8.83,z,.088,3.62,.088,coal)
        sphere(s*15.966,10.56,z,.45,.42,.45,coal)
        sphere(s*15.966,10.463,z,.339,.241,.339,0xffedd5,3.35)
        lamps.push([s*15.966,10.463,z,.19,.91,.86,.75])
      }
    }
    for(let z=-48;z<49;z+=5.7){
      box(s*13.954,7.012,z,.066,.022,5.17,pallid)
      box(s*14.08,7.012,z,.029,.022,5.17,pallid)
      box(s*.083,7.013,z,.065,.021,4.98,pallid)
    }
    box(s*17.69,4.13,7,2.717,4.617,123,0x464546)
  }

  // Infield barriers, seam clips, lamp backs and the service entrance behind the grid.
  for(const s of [-1,1]){
    const x=s*15.197
    for(let k=0;k<21;k++){
      const z=-51+5.212*k
      for(const dz of [-2.47,2.47]){
        cyl(x,7.511,z+dz,.079,1.02,.079,steel)
        box(x,7.04,z+dz,.329,.073,.32,coal)
        box(x,7.941,z+dz,.154,.137,.174,chrome)
      }
      for(const y of [7.172,7.929])box(x,y,z,.064,.069,5.053,steel)
      for(let i=-8;i<=8;i++)box(x,7.542,z+i*.278,.029,.732,.022,steel)
      box(x-s*.073,7.912,z,.041,.027,4.993,0xf1efe8,.21)
    }
    for(let i=0;i<33;i++){
      const z=-49+3.47*i
      box(17.6*s,8.162,z,.287,2.4,.141,dark)
      for(let y=0;y<3;y++)box(17.6*s,8.418+.44*y,z,.066,.075,3.511,steel)
    }
  }
  box(0,12.26,58,34.4,10.56,2.36,0x343c41)
  for(let i=-2;i<=2;i++){
    const x=i*6.63
    box(x,10.127,56.621,5.631,6.182,.232,coal)
    for(let j=0;j<24;j++)box(x,7.12+.239*j,56.438,5.41,.221,.101,j%3?dark:steel)
    for(const s of [-1,1]){
      box(x+s*2.94,10.613,56.387,.239,7.322,.772,steel)
      for(let k=0;k<8;k++)box(x+s*2.94,7.379+k*.299,55.979,.239,.196,.051,0xef9d3c)
    }
    box(x,13.713,56.112,5.737,.179,.577,dark)
    box(x,13.624,55.974,4.431,.072,.311,0xa9e4ff,2.741)
    for(let k=-2;k<=2;k++)box(x+k*1.199,15.69,56.762,1.147,1.709,.332,0x678293,0,0,0,0,reflect(1))
  }
  function gate(z){
    const x=-1.09,y=15.94
    for(let s of [-1,1]){
      const p=x+s*16.1
      for(const side of [-1,1]){
        box(p+s*.21,11.29,z+side*.49,.19,9.739,.19,steel)
        box(p-s*.21,11.29,z+side*.49,.19,9.739,.19,steel)
        for(let j=0;j<8;j++){
          beam(p,7+j*1.12,z+side*.48,p,8.12+j*1.12,z-side*.48,.133,dark)
        }
        box(p,7.16,z,1.063,.326,1.39,coal)
        box(x,y+s*.738,z+side*.46,32.83,.124,.133,dark)
      }
    }
    for(let j=0;j<22;j++){
      const p=x-16.02+j*1.455
      for(let s of [-1,1])beam(p,y-.728*s,z+.394,p+1.456,y+.728*s,z+.394,.116,dark)
    }
    box(x,y,z+.558,23.95,1.573,.21,dark)
    for(let j=0;j<59;j++)for(let k=0;k<4;k++){
      const c=(j+k)%2?0xc5a3a6:0x79262b
      box(x+(j-29)*.399,y+(k-1.5)*.375,z+.67,.399,.375,.04,c,.37)
    }
    for(const s of [-1,1]){
      box(x,y+s*.781,z+.691,24.03,.093,.061,steel)
      for(let k=-10;k<=10;k++){
        cyl(x+k*1.141,y+s*.785,z+.737,.069,.051,.069,chrome,0,0,pi/2)
      }
    }
    box(x,14.662,z+.07,4.96,.986,.672,coal)
    for(let s of [-1,1]){
      box(x,14.539+s*.574,z,8.47,.091,.343,steel)
      for(let j=0;j<3;j++)box(x+s*(2.87+.69*j),14.61,z,.078,1.45,.117,steel)
    }
    for(let i=-2;i<=2;i++){
      cyl(x+i*.883,14.61,z+.472,.724,.434,.724,dark,0,0,pi/2)
      cyl(x+i*.883,14.61,z+.697,.579,.069,.579,0x65252b,.27,0,pi/2)
      add('ring',x+i*.883,14.61,z+.761,.609,.609,1.412,steel)
      for(let k=0;k<16;k++){
        const a=k*pi/8
        cyl(x+i*.883+.195*Math.cos(a),14.61+.195*Math.sin(a),z+.745,.07,.044,.07,0xff483b,.377,0,pi/2)
      }
    }
    // The gantry legend is built from bent luminous rods, with dark metal strips behind.
    const strokes=[
      [[0,0,0,1],[0,1,1,1],[1,1,1,.5],[1,.5,0,.5],[.44,.5,1,0]],
      [[0,0,0,1],[0,1,1,1],[0,.5,.93,.5],[0,0,1,0]],
      [[0,0,0,.89],[0,.89,.14,1],[.14,1,.875,1],[.875,1,1,.89],[1,.89,1,0],[0,.42,1,.42]],
      [[0,0,0,1],[0,1,.789,1],[.789,1,1,.83],[1,.83,1,.12],[1,.12,.8,0],[.8,0,0,0]],
      [[0,1,0,.51],[1,1,1,.51],[0,.51,1,.51],[.5,.51,.5,0]]
    ]
    const g=new T.Group()
    group.add(g)
    const sign=factory(g,material)
    for(let i=0;i<5;i++){
      const bx=x+(i-2.5)*1.53+.05
      for(const [ax,ay,dx,dy] of strokes[i]){
        for(const r of [0,1]){
          const q=z+.786+r*.089
          sign.beam(bx+ax*1.311,y-.56+ay*1.12,q,bx+dx*1.311,y-.56+dy*1.12,q,r?.078:.179,r?0xff4853:0x581d23,r?2.776:.156)
        }
      }
    }
    sign.finish();gates.push(g)
  }
  gate(-54)
  for(const s of [-1,1]){
    for(let j=0;j<4;j++){
      const z=-52+j*31,x=s*(j===0?20.2:17)
      const h=j===0?16.85:17.94,y=7+h
      for(let d of [-1,1]){
        cyl(x+d*.13,7+h*.5,z,.086,h,.086,steel)
        for(let k=0;k<12;k++)beam(x+.12*d,7+k*1.2,z,x-.12*d,8.15+k*1.2,z,.029,steel)
      }
      for(let k=0;k<3;k++){
        box(x,y+.81*k,z,2.52,.662,.31,dark)
        box(x,y+.81*k+.366,z+.089,2.56,.046,.688,steel)
        for(let l=0;l<6;l++){
          const q=x+(l-2.5)*.414,m=y+.811*k
          cyl(q,m,z+.16,.378,.197,.378,chrome,0,0,pi/2)
          cyl(q,m,z-.32,.309,.481,.309,coal,0,0,pi/2)
          add("ring",q,m,z+.303,.361,.361,.394,chrome)
          sphere(q,m,z+.281,.263,.298,.139,0xc8ebff,17.4)
        }
      }
      lamps.push([x,y+.81,z+.45,4.81,.31,.68,1],[x,y+.81,z+.45,1.76,.881,.931,1])
      // Strings of triangular race pennants on tensioned safety wire.
      const start=x+1.11*s
      for(let k=0;k<21;k++){
        const u=k/21,v=(k+1)/21
        const height=w=>18.87-2.38*Math.sin(w*pi)
        const dz=z+u*30.95
        beam(start,height(u),dz,start,height(v),z+v*30.95,.023,dark)
        add('pennant',start,height(u)-.28,dz,.57,.64,.68,pick([0xb0a79a,0x734543,0x354559,0x51534f]),0,.12)
      }
    }
    // Stepped stands with separate spectators and staggered aisle gaps.
    for(let row=0;row<12;row++){
      const x=s*(18.26+row*1.232),y=7.12+row*.593
      box(x,y,7,1.255,.591,121,0x3e4649)
      box(x,y+.32,7,1.27,.068,121,steel)
      if(row%4===1){
        box(x-.499*s,y+1.128,7,.057,.063,121,0x71848a)
        box(x-.49*s,y+.791,7,.036,.059,121,0x71848a)
        for(let j=0;j<40;j++)box(x-.496*s,y+.713,-51+j*3.01,.049,.99,.049,steel)
      }
      for(let j=0;j<148;j++){
        if(j%21<2||rand()<(Math.sin(Math.floor(j/6)*1.71+Math.floor(row/3)*3.71)>.32?.11:.52))continue
        const z=-52+j*.796+(rand()-.5)*.144
        const hue=pick([0x416270,0x836854,0x263039,0x867052,0x1a2344,0x913f3d,0x45556b,0x242332,0x2b4656,0x435559,0x365657])
        const height=.991+rand()*.547
        add(rand()<.27?'cheer':'fan',x,y+.33,z,.958+rand()*.161,height,.955+rand()*.263,hue,-2.11,(s<0?pi:0)+(rand()-.5)*.574,0,s*(rand()-.5)*.058)
        add('head',x-.06*s,y+.448+height,z,.218,.259,.247,pick([0x39302b,0x63594a,0x986b4f,0x271f20]))
        if(rand()<.44)add("head",x-.071*s,y+.529+height,z,.247,.165,.254,0x212935)
      }
    }
    for(let j=0;j<4;j++){
      const x=15.58*s,z=-24+j*13
      add('ring',x,8.997,z,1.998,3.928,2.44,0x4ec3ed,3.621,.55*s)
      add('ring',x,8.997,z-.32,2.087,4.107,2.86,0x226f92,1.89,.55*s)
      for(let k=0;k<16;k++){
        const v=k*pi/8
        beam(x+.91*Math.cos(v)*.851,8.997+1.86*Math.sin(v),z-.53*s*Math.cos(v),
          x+.91*Math.cos(v)*.851,8.997+1.86*Math.sin(v),z-.53*s*Math.cos(v)-.32,.039,chrome)
      }
      lamps.push([x,9,z,1.279,.149,.714,1])
    }
  }

  const glassMat=material.clone()
  glassMat.uniforms=material.uniforms
  glassMat.transparent=true;glassMat.depthWrite=false
  const glass=factory(group,glassMat)
  if(!rolling)fleet(a,glass,blockers,lamps,rand)
  function truck(x,z){
    const g=reflect(.864)
    for(let s of [-1,1]){
      for(let j of [-1,1]){
        const x0=x+1.684*s,q=z+j*2.01
        add('rubber',x0,8.297,q,4.94,3.429,3.429,0x0f1214,-2.34)
        cyl(x0,8.297,q,1.631,1.121,1.631,coal,0,0,0,pi/2)
        for(const r of [1.32,1.457,2.188]){
          add('ring',x0+s*.61,8.297,q,r,r,r,r>2?0x24272a:chrome,0,pi/2,0,0,g)
        }
        for(let j=0;j<12;j++){
          const r=j*pi/6
          cyl(x0+s*.782,8.297+.384*Math.cos(r),q+.384*Math.sin(r),.081,.182,.081,chrome,0,0,0,pi/2,g)
          cyl(x0+s*.687,8.297+.596*Math.cos(r),q+.596*Math.sin(r),.119,.083,.119,coal,0,0,0,pi/2)
        }
        cyl(x0+.61*s,8.297,q,1.484,.11,1.484,steel,0,0,0,pi/2,g)
        cyl(x0+.71*s,8.297,q,.93,.23,.93,coal,0,0,0,pi/2)
        for(let i=0;i<24;i++){
          const t=i*pi/12
          for(const k of [-1,1]){
            const a=t+.055*k,b=a+.104
            beam(x0+.097*k,8.297+1.237*Math.sin(a),q+1.237*Math.cos(a),x0+.529*k,8.297+1.179*Math.sin(b),q+1.179*Math.cos(b),.155,0x1b2023)
          }
        }
        beam(x,9.341,z,x0,8.297,q,.18,steel)
        beam(x,8.219,q,x0,8.297,q,.23,coal)
      }
      box(x+s*1.163,9.994,z,.129,.806,6.25,0x2e363e)
      box(x+s*1.182,9.953,z+3.121,.162,.341,.064,0xa01126,.632)
      beam(x+s*.974,10.177,z+1.307,x+s*.942,11.483,z+.632,.143,coal)
      cyl(x+s*.811,11.29,z+.886,.169,1.625,.169,steel)
    }
    add('hull',x,9.941,z,2.572,1.065,6.44,0x2e3942,0,0,0,0,g)
    glass.add('canopy',x,10.974,z-.526,2.319,1.313,2.996,0x101a21,-2,0,0,0,g)
    box(x,10.52,z-.641,2.043,.194,2.214,coal)
    box(x,10.697,z-1.632,1.793,.296,.271,steel)
    for(let s of [-1,1]){
      box(x+s*.451,10.911,z-.183,.694,.788,.168,coal,0,0,.16)
      box(x+s*.451,11.314,z-.133,.429,.262,.159,dark)
      box(x+s*.433,10.689,z-.591,.649,.173,.631,coal)
    }
    add('ring',x-.431,10.894,z-1.153,.481,.481,.723,chrome,0,0,-.613)
    box(x,11.831,z+.179,2.176,.059,.063,chrome)
    box(x,11.647,z-.462,2.178,.138,1.716,coal)
    box(x,10.094,z+3.174,2.304,.762,.145,0x536a72,0,0,0,0,g)
    box(x,9.638,z+3.238,2.411,.166,.24,chrome,0,0,0,0,g)
    // Raised tailgate lettering and the tubular roll cage.
    const bars=[[0,0,1,0],[0,.5,1,.5],[0,1,1,1],[0,0,0,.5],[0,.5,0,1],[1,0,1,.5],[1,.5,1,1],[.5,0,.5,1]]
    bars.push([.49,.5,1,.5],[0,0,.797,0],[0,.5,.797,.5],[0,1,.797,1],[.797,0,1,.168],[1,.168,1,.352],[1,.352,.797,.5],[.797,.5,1,.652],[1,.652,1,.873],[1,.873,.797,1])
    const glyphs={B:[3,4,9,10,11,12,13,14,15,16,17],I:[0,2,7],G:[0,8,2,3,4,5],F:[1,2,3,4],O:[0,2,3,4,5,6],T:[2,7]}
    Array.from('BIGFOOT').forEach((letter,i)=>{
      for(const j of glyphs[letter]){
        const [p,q,r,t]=bars[j]
        beam(x-.889+i*.262+.18*p,9.936+.287*q,z+3.263,x-.889+i*.262+.18*r,9.936+.287*t,z+3.263,.032,0x161e21,.396)
      }
    })
    box(x,9.632,z+3.407,.46,.167,.081,0xd6d6d3,.306)
    box(x,9.464,z+3.25,2.34,.093,.061,chrome)
    box(x,9.23,z+1.987,2.214,.377,.861,steel)
    beam(x-1.102,9.315,z+2.34,x+1.102,8.135,z+2.316,.16,coal)
    beam(x+1.102,9.315,z+2.34,x-1.102,8.135,z+2.316,.16,coal)
    for(let j=0;j<8;j++)for(let s of [-1,1]){
      const p=8.416+j*.112
      cyl(x+1.022*s,p,z+2.203,.184,.053,.184,0x813123)
    }
    for(let s of [-1,1]){
      beam(x+s*.977,10.571,z+1.501,x+s*1.149,10.481,z+2.91,.103,chrome)
      beam(x+s*.948,11.45,z+.526,x+s*1.149,10.481,z+2.91,.103,chrome)
      beam(x+s*1.081,11.53,z+.64,x+s*.998,10.37,z+1.028,.068,chrome)
      for(let k=0;k<4;k++)box(x+s*1.263,9.84+k*.104,z+3.174,.122,.084,.082,k===0?0xd1b9a1:0xad101c,.691)
      for(const k of [-1,1]){
        const a=x+s*1.081
        cyl(a,8.844,z+2.147*k,.146,1.073,.146,chrome,0,0,0,0,g)
        for(let j=0;j<11;j++)cyl(a,8.444+j*.079,z+2.147*k,.219,.039,.219,0xad3426)
        beam(x+s*.4,9.441,z,a,8.318,z+2.107*k,.07,chrome)
        sphere(x+s*.22,8.291,z+2.008*k,.747,.674,.591,steel)
      }
      box(x+s*1.239,9.547,z,.332,.108,1.829,steel)
      box(x+s*1.263,10.238,z,.065,.129,5.879,0x6d8385)
      beam(x+s*1.111,10.374,z+1.068,x+s*.929,11.641,z+.482,.132,steel)
      beam(x+s*1.144,10.391,z-2.031,x+s*.933,11.641,z-1.232,.114,steel)
      beam(x+s*1.115,10.471,z-.033,x+s*.928,11.557,z-.106,.11,coal)
      beam(x+s*1.21,10.57,z-.876,x+s*1.46,10.771,z-.823,.079,steel)
      box(x+s*1.47,10.831,z-.814,.236,.367,.122,steel)
      box(x+s*1.47,10.834,z-.743,.211,.313,.037,chrome,0,0,0,0,g)
      cyl(x+s*.924,11.19,z+1.264,.141,1.939,.141,coal)
      cyl(x+s*.924,12.116,z+1.264,.179,.158,.179,chrome,0,0,0,0,g)
      cyl(x+s*.924,12.192,z+1.264,.123,.024,.123,coal)
      box(x+s*1.05,10.554,z+2.18,.223,.152,2.212,steel)
      box(x+s*1.141,10.101,z+3.115,.104,.634,.114,steel)
      cyl(x+s*1.031,10.931,z+1.302,.092,2.216,.092,chrome,0,-.26*s,.29)
    }
    for(let j=0;j<6;j++){
      box(x,10.617+j*.171,z+1.031,1.714,.043,.069,steel,0,0,0,0,g)
      box(x,9.843+j*.076,z-3.188,1.674,.033,.107,chrome,0,0,0,0,g)
    }
    for(let j=-4;j<=4;j++)box(x+.203*j,10.472,z+1.934,.13,.122,2.08,dark)
    box(x,10.371,z+3.293,2.167,.076,.068,steel)
    box(x,10.467,z+3.223,.488,.069,.071,chrome)
    for(const s of [-1,1]){
      box(x+.88*s,9.795,z+3.307,.179,.082,.132,chrome)
      for(let k=0;k<2;k++)cyl(x+s*(.909+.189*k),10.053,z-3.152,.172,.27,.172,0xe5eeef,1.209,0,pi/2)
    }
    beam(x-1.12,11.709,z+.71,x+1.12,11.709,z+.71,.093,chrome)
    for(let k=-2;k<=2;k++)add('ring',x+k*.389,11.801,z+.279,.269,.269,.433,chrome,0,0,0,0,g)
    for(let i=-2;i<=2;i++)cyl(x+i*.389,11.801,z+.21,.251,.137,.251,0x1c2c31,0,0,pi/2)
    beam(x,11.714,z,x+.21,13.352,z+.29,.076,steel)
    add('cone',x+.156,12.831,z+.133,.167,1.219,.466,0x273042)
    blockers.push([x,z,2.61,3.76])
  }
  if(!rolling)truck(1.56,-28)
  glass.finish()
  a.finish()
  return {blockers,lamps,group,update(t,ready=true){
    group.visible=t>80.3
    for(const gate of gates)gate.visible=ready&&t>=83.374
  }}
}

