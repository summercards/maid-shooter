import {lettering} from './race-canal.js'
import {randomStream} from './gaussian.js'
const {sin,cos,PI}=Math
const iron=0x171e1c,green=0x21372d,copper=0x8d6a34,rock=0x6e6051
const sample=(r,colors)=>colors[Math.floor(r()*colors.length)]
// The arch, letters, scrolling filigree, bars and flags are separate solids.
// Letter segments are warped directly around the elliptical band.
const font={
 F:['0888','0800','0464'],I:['0888','4840','0080'],
 N:['00088088'],S:['88180705147483817000'],
 H:['0008','8088','0484'],L:['080080'],E:['88080080','0484']
}
function gate(b,mat){
  b.set(mat)
  const point=(a,t,z=0)=>[(8.21+t*2.55)*sin(a),10.8+(6.68+t*2.5)*cos(a),z]
  b.mist(0,9.7,-21,18.7,11.37,12.42,1.24,.68,.28,.29)
  for(const t of [0,1]){
    for(let j=0;j<54;j++){
      const a=(j/54-.5)*PI
      b.beam(point(a,t),point(a+PI/54,t),.186,iron,0,.256)
      if(j%3===0)b.emit('cap',copper,...point(a,t,.135),.093,.093,.086)
    }
  }
  const word='FINISH LINE',step=.211
  for(let j=0;j<word.length;j++){
    const code=font[word[j]],a=(j-5)*step
    if(!code)continue
    for(const path of code){
      const pos=i=>point(a+(Number(path[i])-4)*.0192,.126+Number(path[i+1])*.093,.037)
      for(let i=2;i<path.length;i+=2)b.beam(pos(i-2),pos(i),.123,iron,0,.151)
    }
  }
  for(const d of [-1,1]){
    const r=9.47*d
    for(const x of [8.21,8.65,9.07,9.47,9.94,10.34,10.76]){
      b.pole(x*d,5.39,0,x===8.21||x===10.76?.103:.061,10.79,iron)
      if(x>8.21&&x<10.76)b.emit('tip',copper,x*d,11.21,0,.149,.76,.148)
    }
    for(const y of [.44,2.46,7.46,10.77])b.cube(r,y,0,2.62,.151,.238,iron)
    for(let i=0;i<7;i++){
      const x=d*(.58+i*.99),y=20.072-.041*x*x
      for(let k=0;k<12;k++){
        const q=j=>[x+.526*sin(j*PI/6),y+.403*cos(j*PI/6),0]
        b.beam(q(k),q(k+1),.047,iron)
      }
    }
    b.beam([-d*1.31,20.27,.06],[d*1.992,24.87,.08],.136,iron)
    for(let u=0;u<8;u++)for(let v=0;v<6;v++){
      const x=d*(1.8+u*.435-v*.235),y=24.442-v*.421-u*.231
      b.cube(x,y,.34*sin(u*.87),.503,.504,.104,(u+v)%2?iron:0xeadfcd,0,-d*.34*cos(u*.87),-d*.487)
    }
    for(let j=0;j<8;j++){
      const x=d*(13.07+4.27*j),h=j===0?11.14:j<2?8.36:6.41
      b.cube(x,h*.46,-.5,4.29,h*1.13,3.05,rock)
      for(let k=0;k<6;k++)b.cube(x+(k-2.5)*.679,h*.5,.997,.616,h,.39,k%2?0x635749:0x786958)
      b.cube(x,h+.157,-.5,4.47,.49,3.382,0x3c382e)
      b.cube(x,h+.49,-.5,4.54,.19,3.47,0xa9987e)
      b.cube(x,h+.05,-.5,4.34,.221,3.223,copper)
      if(j%2===0){
        b.pole(x,h+.902,0,.092,.631,iron)
        b.emit('orb',0xffb258,x,h+1.61,0,.312,.543,.312,0,0,0,3.72)
        b.emit('tip',iron,x,h+2.237,0,.41,.466,.41)
        b.mist(x,h+1.67,0,1.22,1.45,1.01,1.86,.818,.25,.36)
      }
    }
    b.cube(23.3*d,4.43,1.26,10.1,1.54,.234,green)
    lettering(b,'CENTRAL PARK',23.3*d,4.43,1.433,.837,0xd1b273,.94)
    b.pole(8.86*d,3.18,4.9,.121,6.36,iron)
    b.cube(8.86*d,5.72,4.9,.849,2.02,.67,green)
    for(let n=0;n<3;n++)b.emit('orb',n===2?0x44f691:0x381b15,8.86*d,6.329-n*.61,5.262,.22,.22,.146,0,0,0,n===2?3.74:1)
  }
}
export function parkEntrance(group,basis,track,tree,palette){
  const s=5442,mat=basis(s,0,track.height(s))
  const b=group(s,4),rng=randomStream(637413),q=group(s,1)
  gate(b,mat)
  for(const d of [-1,1]){
    for(let i=0;i<12;i++){
      const x=(10.75+rng()*8.83)*d,y=rng()*9.27,z=.894+rng()*.381
      b.emit('grove',0x374126,x,y,z,.62,2.91,.63)
    }
    for(let n=0;n<5;n++){
      const m=s+15*n
      const u=Math.max(4,track.height(m)-1.74)
      b.set(basis(m,0,u))
      b.cube(d*48.18,-18,0,68.41,36.6,16.321,0x544a34)
      for(let i=0;i<7;i++){
        const x=d*(17.2+8.8*i),j=m+rng()*12.1
        const g=group(j,4)
        g.set(basis(j,x,u))
        tree(g,rng,1.41+rng()*.55,sample(rng,palette),i>3)
      }
    }
  }
  // Recessed skyline across the park, behind the tree line and the gate.
  // The railway's axis remains open until the final strike.
  const back=randomStream(19129)
  for(let i=0;i<42;i++){
    const x=(i-21)*18.7+(back()-.5)*14,z=5820+back()*222
    const floors=12+Math.floor(back()**1.64*39),w=12+back()*17,h=3.72*floors
    const stone=sample(back,[0x584f49,0x887765,0x655c59,0x774c35,0x3f4d5d])
    b.set(basis(z,x))
    b.shell(0,h/2,0,w,h,26,stone,Math.round(w/3),floors,i%3,back())
    b.cube(0,h+.28,0,w+1.3,.68,27.2,0x736c61)
    if(i%3!==0){
      b.shell(0,h+6.1,0,w*.68,12,21,stone,5,3,0,back())
      b.cube(0,h+13.5,0,w*.39,3,14,0x685748)
      b.pole(0,h+20,0,.42,10.53,iron)
    }
  }
  q.set(mat)
  for(let i=0;i<570;i++){
    const x=(rng()-.5)*21.8,z=-16+rng()*22,y=.075+z*.174
    const r=.027+.074*rng()
    q.emit('drift',sample(rng,palette),x,y,z,r,.34*r,1.6*r,rng()*PI,rng()*PI)
  }
  // Far gold canopy through the gate. Offset rows keep a corridor down
  // the park path while creating the autumn band above the arch.
  for(let i=0;i<180;i++){
    const x=(rng()-.5)*428,z=s+68+rng()*192
    if(Math.abs(x)<19.61)continue
    const g=group(s,4),rise=19+13*rng()
    g.set(basis(z,x,rise))
    const foliage=sample(rng,palette)
    for(let n=0;n<9;n++){
      const a=n*2.4,radius=3+6*back(),dy=back()*8
      g.emit('leaf',foliage,cos(a)*radius,10+dy,sin(a)*radius,4.5+back()*4,4+back()*5,5+back()*3,.15,a,0,.65+.69*back())
    }
    if(i%6===0)g.mist(0,7,0,11+back()*14,2.91,12.5,1.31,.61,.174,.126)
    g.pole(0,-rise*.5,0,1.37,rise+4.67,0x3c3022)
  }
}
export function works(group,basis){
  const rand=randomStream(46831)
  const oxide=0x854930,steel=0x594e45,soot=0x322d2b,amber=0xff7725
  for(const d of [-1,1]){
    for(let s=2995;s<3260;s+=12){
      const b=group(s,0),detail=group(s,1),mat=basis(s,15.07*d,3.1,d)
      b.set(mat);detail.set(mat)
      const floors=Math.floor(rand()*3)+2
      for(let j=-1;j<=1;j++){
        const x=j*4
        b.cube(x,1.489,0,3.97,3.12,.198,0x33463f)
        b.cube(x,2.595,.133,4.014,.106,.147,soot)
        b.cube(x-1.882,1.611,.16,.189,3.237,.252,0x746151)
        b.lit(x,3.148,.13,.312,.27,.331,amber,1.59)
        for(const e of [-1,1]){
          b.cube(x+1.661*e,.279,.91,.42,.456,.467,soot)
          b.emit('tip',0xe65e28,x+1.661*e,.944,.91,.226,.976,.235)
          b.pole(x+1.661*e,.944,.91,.136,.116,0xffeac2)
        }
      }
      for(let k=0;k<=floors;k++){
        const h=k*6.109
        b.cube(0,h+.158,-10.23,12.14,.447,18.26,0x918475)
        for(const x of [-5.719,.0,5.719]){
          b.cube(x,h+3.09,-1.89,.422,6.11,.163,oxide)
          for(const q of [-1,1])b.cube(x,h+3.08,-1.89+q*.241,.553,6.11,.112,oxide)
          if(k===floors){
            for(let j=-2;j<=2;j++)detail.pole(x+.071*j,h+6.471,-1.89,.026,1.837-j*.082,soot)
          }
        }
        for(const q of [-1,1]){
          b.beam([-5.72*q,h+.44,-1.67],[5.72*q,h+6.01,-1.67],.213,steel)
          detail.cube(0,h+1.36+q*.29,-1.63,12.13,.083,.092,0xeea457)
        }
        b.cube(0,h+5.9,-1.917,12.15,.623,.251,steel)
        b.cube(0,h+5.541,-1.917,12.19,.128,.642,oxide)
        if(rand()<.35){
          b.lit(0,h+5.106,-2.67,2.161,.212,.434,0xffc36a,2.41)
          b.mist(0,h+4.96,-2.37,2.24,.861,1.24,1.21,.69,.252,.14)
        }
      }
      if((s-2995)%36===0){
        b.cube(0,1.739,.196,7.612,1.071,.184,0x1c201f)
        lettering(detail,'NATIONAL',0,1.73,.317,.812,0xf2bc67,1.03)
      }
    }
  }
}
