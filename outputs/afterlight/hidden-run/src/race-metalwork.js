import * as T from 'three'

const {sin,cos,PI,abs}=Math
const steel=0x738391,satin=0x3d4958,alloy=0xc4cdd2,trim=0x232932,black=0x090d13
const sides=[-1,1],clamp=T.MathUtils.clamp
// The outer edge of each stamping turns underneath the panel. A rolled
// edge and a second smaller crown give a continuous grazing highlight.
function contour(x,y,z,w,h,r,k=2){
  const points=[]
  r=Math.min(w*.49,h*.49,r)
  for(let i=0;i<4;i++)for(let j=0;j<=k;j++){
    const a=(i+j/k)*PI*.5
    points.push([x+(i===1||i===2?-1:1)*(.5*w-r)+r*cos(a),
      y+(i>1?-1:1)*(.5*h-r)+r*sin(a),z])
  }
  return points
}
function sweep(d,col,rings,coat,light=0,caps=true){
  const p=[],ids=[],n=rings[0].length
  rings.forEach((ring,j)=>ring.forEach((point,i)=>{
    p.push(...point)
    const a=n*j+i,b=n*j+(i+1)%n
    if(j)ids.push(a-n,b-n,a,b-n,b,a)
    if(!caps||i<1||i>=n-1)return
    if(j===0)ids.push(0,b,a)
    if(j===rings.length-1)ids.push(j*n,a,b)
  }))
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(ids);g.computeVertexNormals()
  d.add(g,col,0,0,0,1,1,1,0,0,0,coat,light)
}
export function mould(d,col,x,y,z,w,h,l,r,coat=.6,bow=0,light=0){
  const bevel=Math.min(r*.49,l*.286,w*.132,h*.13)
  const ring=(a,b)=>contour(x,y,z+a,w-2*b,h-2*b,r-b).map(([u,v,f])=>
    [u,v,f-Math.sign(z)*bow*clamp(abs(2*(u-x)/w),0,1)**6])
  sweep(d,col,[ring(-l/2,bevel),ring(-l/2+bevel,0),ring(l/2-bevel,0),ring(l/2,bevel)],coat,light)
}

export function roofSkin(d,paint,bar,front,rear,lo,hi,hero){
  const slice=(z,height,margin)=>{
    const edge=[]
    for(let j=0;j<=8;j++){
      const x=T.MathUtils.lerp(lo,hi,j/8)*(1-margin)
      edge.push([x,bar+height-.038*(x/.7)**2,z])
    }
    return edge
  }
  const cap=hero?.064:.078
  const skirt=[slice(front-.053,-.012,.032),slice(front-.021,cap*.57,.012),
    slice(front+.057,cap*.88,0),slice((front+rear)*.5,cap,0),slice(rear-.062,cap*.86,0),
    slice(rear+.009,.024,.014),slice(rear+.036,-.032,.037)]
  const inner=skirt.map(row=>row.map(([x,y,z])=>[x,y-.035,z]))
  for(let j=1;j<skirt.length;j++){
    d.band(paint,skirt[j-1],skirt[j],.74)
    if(hero)d.band(trim,inner[j],inner[j-1],.18)
  }
  for(const i of [0,8]){
    const line=skirt.map(v=>v[i])
    d.band(trim,line,inner.map(v=>v[i]),.52)
    if(hero)d.tube(black,line,.007,.43,0,13,5)
  }
  d.band(trim,skirt[0],inner[0],.51)
  d.band(steel,skirt.at(-1),inner.at(-1),.64)
}

export function visor(d,paint,s,y,hero,classic){
  const x=1.054*s,z=-.56,h=y+.111
  d.link(trim,[s*.859,y+.011,-.674],[x,h-.035,z],.032,.28)
  d.link(black,[s*.882,y+.048,-.658],[x,h-.014,z-.012],.021,.19)
  mould(d,classic?alloy:hero?satin:paint,x,h,z,.236,.132,.151,.053,.71,.018)
  mould(d,black,x,h,z+.058,.215,.114,.033,.041,.34)
  const ring=contour(x,h,z+.079,.19,.095,.038,3)
  sweep(d,0x7e9fad,[ring,ring.map(([u,v,w])=>[x+.61*(u-x),h+.62*(v-h),w+.009])],.99)
  if(hero){
    d.link(steel,[s*.881,y+.008,-.647],[x,h-.051,z+.046],.009,.65)
    d.link(0xdfc09a,[x+.074*s,h-.011,z-.067],[x+.093*s,h-.011,z+.021],.007,.36,0,.641)
  }
}

export function headOptics(d,x,z,hero,outer){
  mould(d,alloy,x,.544,z-.073,.209,.155,.042,.024,.74)
  mould(d,0xd3dce3,x,.544,z-.095,.183,.132,.038,.021,.825,0,outer?.84:.51)
  d.egg(0xfff2db,x,.547,z-.111,.071,.047,.013,.73,0,0,0,hero?12:6,outer?4.9:2.38)
  if(!hero)return
  for(let j=-4;j<=4;j++){
    const s=1-abs(j)*.042
    d.box(0xaec5d7,x+.019*j,.544,z-.112-.016*s,.004,.119*s,.006,0,0,0,.57,1.18)
  }
  for(let i=0;i<3;i++)d.box(0xf6f1df,x,.514+.029*i,z-.125,.163,.005,.006,0,0,0,.81,1.42)
}

export function exhaust(d,x,y,z,r,hero){
  // Build the aperture from an annular return, leaving an open bore.
  const n=hero?24:12
  const tube=(f,w)=>Array.from({length:n},(_,i)=>{
    const q=2*PI*i/n
    return [x+r*w*cos(q),y+r*w*sin(q),z+f+.011*sin(q)]
  })
  sweep(d,steel,[tube(-.265,.91),tube(-.077,1),tube(-.019,1)],.63,0,false)
  sweep(d,alloy,[tube(-.019,1),tube(-.002,.986),tube(.001,.89),tube(-.009,.837)],.97,0,false)
  sweep(d,black,[tube(-.009,.837),tube(-.057,.778),tube(-.164,.76)],.14,0,false)
  d.link(black,[x,y,z-.189],[x,y,z-.163],r*.783,.13,0,0,n)
  if(hero){
    for(const q of [-.046,-.064])d.hoop(0xbba58f,x,y,z+q,r,.003,.84,0,'z',24)
    d.hoop(0x9bc7ef,x,y,z-.043,.687*r,.007,.33,-2,'z',24)
  }
}

export function tailOptics(d,s){
  const x=s*.567
  mould(d,satin,x,.74,2.292,.596,.267,.072,.033,.72)
  mould(d,black,x,.74,2.322,.574,.244,.033,.021,.26)
  for(let i=0;i<4;i++)for(let j=0;j<2;j++){
    const u=s*(.363+i*.136),y=.683+j*.11
    const lamp=i===3||!j
    const deep=lamp?0x961015:i===0?0x7b8691:i===1?0x421a24:0xc54212
    const c=lamp?0xff1623:i===0?0xc4d6df:i===1?0x662424:0xff8b22
    mould(d,deep,u,y,2.337,.126,.099,.027,.012,.78,0,lamp?-.99:.49)
    mould(d,c,u,y,2.352,.111,.082,.019,.011,.84,0,lamp?-1:.71)
    for(let k=-3;k<=3;k++){
      const w=.017*k
      d.box(k%2?deep:c,u+w,y,2.364,.005,.078,.006,0,0,0,.58,lamp?(k%2?.62:-1):.67)
    }
    d.box(lamp?0xffb27c:0xffe5ac,u,y+.033,2.368,.096,.004,.004,0,0,0,.64,lamp?1.27:.53)
    d.box(deep,u,y-.019,2.368,.104,.004,.004,0,0,0,.44,.48)
  }
  for(const sign of sides)for(const i of sides){
    const k=x+sign*.28,y=.739+i*.111
    d.link(steel,[k,y,2.318],[k,y,2.338],.007,.76,0,0,6)
  }
}

export function airbox(d,x,s){
  const slice=(y,z,w,h,r)=>contour(x,y,z,w,h,r,3)
  const throat=slice(1.066,1.302,.301,.168,.027)
  const first=slice(1.132,1.676,.352,.33,.04)
  const main=slice(1.18,2.24,.393,.545,.029)
  const lip=slice(1.186,2.325,.398,.554,.027)
  const opening=slice(1.184,2.342,.366,.524,.023)
  sweep(d,0x343e4a,[throat,first,main,lip],.694,0,false)
  sweep(d,steel,[lip,slice(1.186,2.337,.393,.551,.03),opening],.85,0,false)
  sweep(d,black,[opening,slice(1.183,2.23,.354,.505,.024),throat],.23,0,false)
  for(let j=0;j<2;j++)for(const k of sides){
    const y=.963+.43*j,p=x+k*.173
    d.link(alloy,[p,y,2.33],[p,y,2.351],.009,.86,0,0,7)
    d.box(black,p,y,2.352,.009,.002,.002)
  }
  for(let i=0;i<2;i++){
    const a=x+s*(.048+i*.077)
    d.tube(satin,[[a,1.186,1.431],[a,1.293,1.675],[a,1.413,2.081],[a,1.454,2.296]],.009,.72,0,13,5)
  }
  d.tube(steel,[[x+s*.178,1.017,1.739],[x+s*.201,1.142,1.976],[x+s*.198,1.394,2.277]],.011,.67,0,12,5)
}

export function deckTrim(d,s){
  // Clamped oil lines and coaxial conduit wrap around the heat exchanger.
  for(const [ink,width,j] of [[0x765035,.018,0],[0x31373e,.022,1],[0xa09b82,.012,2]]){
    const p=s*(.103+.049*j)
    d.tube(ink,[[p,1.17,1.38],[p,1.289,1.599],[p+s*.046,1.246,1.739],[s*.249,1.172,2.036],
      [s*.309,1.106,2.239],[s*.374,.882,2.273]],width,.611,0,23,7)
  }
  for(let i=0;i<3;i++){
    const y=1.278-i*.052,z=1.614+.19*i
    d.link(steel,[s*.097,y,z],[s*.245,y,z],.008,.73,0,0,6)
  }
  mould(d,0x323941,s*.908,.436,2.081,.124,.223,.391,.034,.413)
  d.tube(0x8496a1,[[s*.752,.556,2.327],[s*.887,.558,2.289],[s*.959,.559,2.155],[s*.961,.557,1.951]],.011,.646,0,12)
  d.box(0x681611,s*.972,.431,2.087,.011,.059,.126,0,0,0,.59,.79)
  d.box(0xd8231c,s*.981,.438,2.087,.007,.022,.111,0,0,0,.59,.77)
}

export function fin(d,z,paint){
  const row=(y,offset)=>{
    const points=[]
    for(let i=-7;i<=7;i++){
      const u=i/7
      points.push([u*.994,y+.041*u*u,z+.06*u*u+offset])
    }
    return points
  }
  const ribs=[row(1.265,-.176),row(1.297,-.049),row(1.293,.113),row(1.319,.151),row(1.269,.148),row(1.233,-.025),row(1.265,-.176)]
  for(let k=1;k<ribs.length;k++)d.band(k===3?steel:trim,ribs[k-1],ribs[k],.71)
  for(const s of sides){
    const ends=[[s*.984,1.255,z-.16],[s*.984,1.327,z-.119],[s*.984,1.383,z+.228],
      [s*.984,1.203,z+.213],[s*.984,1.206,z-.108],[s*.984,1.255,z-.16]]
    sweep(d,paint,[ends.slice(0,5),ends.slice(0,5).map(([x,y,z])=>[x+s*.037,y,z])],.76)
    d.line(alloy,ends.slice(0,3),.009,.74,.009)
  }
}
