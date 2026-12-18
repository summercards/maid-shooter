import * as T from 'three'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'
const {PI,sin,cos}=Math,TWOPI=PI*2
const V=(...v)=>new T.Vector3(...v),Y=V(0,1,0),Z=V(0,0,1)
const brass=0xedb949,polish=0xffdc86,silver=0xdfdbd3,deep=0xab5419,iron=0x4e3927
// The instrument library uses +Z as the bore axis. Colour and alloy vary
// per part. Each family has a single dynamic instance buffer.
function instrument(){
  const parts=[]
  function add(g,c,x=0,y=0,z=0,q){
    if(q)g.applyQuaternion(q)
    const a=g.index?g.toNonIndexed():g
    a.deleteAttribute('uv');a.translate(x,y,z)
    const color=new T.Color(c),rgb=new Float32Array(a.attributes.position.count*3)
    for(let i=0;i<rgb.length;i+=3)color.toArray(rgb,i)
    a.setAttribute('color',new T.BufferAttribute(rgb,3))
    parts.push(a)
  }
  function rod(a,b,r,c=brass,r1=r,s=6){
    const d=b.clone().sub(a),u=new T.Quaternion().setFromUnitVectors(Y,d.clone().normalize())
    add(new T.CylinderGeometry(r1,r,d.length(),s,1,true),c,...a.clone().lerp(b,.5).toArray(),u)
  }
  function elbow(points,r,c=brass,n=14){
    add(new T.TubeGeometry(new T.CatmullRomCurve3(points.map(p=>V(...p))),n,r,5,false),c)
  }
  function profile(data,c,n=14,x=0,y=0,z=0,axis=Y){
    add(new T.LatheGeometry(data.map(([x,y])=>new T.Vector2(x,y)),n),c,x,y,z,new T.Quaternion().setFromUnitVectors(Y,axis))
  }
  function bell(x,y,z,r,l){
    profile([[.116*r,-l],[.16*r,-l*.64],[.26*r,-l*.34],[.391*r,-l*.162],[.66*r,-l*.042],[.98*r,-.005],[1.02*r,-.001],[r,.006]],brass,16,x,y,z,Z)
    profile([[r,.006],[.65*r,-l*.01],[.41*r,-l*.123],[.22*r,-l*.37],[.112*r,-l*.62]],deep,16,x,y,z,Z)
    profile([[.11*r,-l*.622],[.001,-l*.62]],iron,12,x,y,z,Z)
  }
  function piston(x,z,r){
    rod(V(x,-.094,z),V(x,.089,z),r,polish)
    rod(V(x,.087,z),V(x,.119,z),.006,silver)
    profile([[.015,.115],[.018,.122],[.001,.122]],silver,7,x,0,z)
    rod(V(x,-.093,z),V(x,-.071,z),r+.002,deep)
  }
  function mouth(x,y,z){
    profile([[.007,.02],[.011,-.014],[.022,-.039],[.025,-.048],[.014,-.043],[.005,-.019]],silver,8,x,y,z,Z)
  }
  return {add,rod,elbow,piston,mouth,bell,profile,finish:()=>mergeGeometries(parts,false)}
}
function trumpet(){
  const b=instrument()
  b.bell(-.018,.041,.35,.098,.307)
  b.elbow([[.023,.041,-.284],[.023,.041,.132],[.023,.017,.184],[.023,-.029,.184],[.023,-.056,.132],[.023,-.056,-.169],[.023,-.022,-.219],[-.018,.016,-.212],[-.018,.041,-.121],[-.018,.041,.086]],.011,brass,28)
  b.mouth(.023,.041,-.284)
  for(let j=0;j<3;j++)b.piston(0,j*.041-.095,.018)
  b.elbow([[.018,.019,-.068],[.089,.019,-.068],[.096,-.013,-.068],[.018,-.017,-.068]],.009,polish,7)
  return b.finish()
}
function trombone(){
  const b=instrument()
  b.bell(-.067,.041,.274,.117,.383)
  b.elbow([[-.067,.041,-.085],[-.067,.041,-.43],[-.021,.039,-.497],[.032,.018,-.429],[.032,-.052,-.272],[.032,-.052,.609],[.032,-.032,.666],[.032,.012,.68],[.032,.042,.611],[.032,.041,-.261]],.011,brass,32)
  b.mouth(.032,.041,-.261)
  for(const h of [-.052,.041])b.rod(V(.032,h,-.066),V(.032,h,.416),.012,silver)
  for(const z of [-.17,.07])b.rod(V(.032,.046,z),V(.032,-.059,z),.012,polish)
  b.rod(V(-.067,.041,-.13),V(.032,.041,-.13),.012)
  b.rod(V(-.067,.041,-.385),V(.032,.006,-.385),.011)
  return b.finish()
}
function horn(){
  const b=instrument()
  b.bell(-.137,.116,.298,.146,.272)
  b.elbow([[-.137,.116,.044],[-.18,.147,.011],[-.24,.027,.004],[-.21,-.143,0],[0,-.223,0],[.211,-.106,0],[.213,.142,0],[.042,.212,0],[-.132,.181,0],[-.176,.14,0],[-.161,-.074,0],[.078,-.149,0],[.181,.079,0],[.071,.146,0],[.005,.16,0],[-.068,.117,0],[-.041,-.081,0]],.019,brass,36)
  b.elbow([[-.027,.012,0],[.091,.027,0],[.26,.229,0],[.256,.227,-.061]],.014,brass,12)
  b.mouth(.256,.227,-.061)
  for(let i=-1;i<2;i++){
    const x=i*.055
    b.rod(V(x,.016,-.057),V(x,.016,.028),.028,polish)
    b.rod(V(x,.021,-.053),V(x,.119,-.053),.009,silver)
    b.elbow([[x,.021,0],[x,-.118,0],[x,-.131,.038],[x,.021,.041]],.011,deep,7)
  }
  return b.finish()
}
function timpani(){
  const b=instrument()
  b.profile([[.045,-.68],[.19,-.618],[.31,-.51],[.381,-.38],[.434,-.19],[.45,-.039]],0xb25223,22)
  b.profile([[.43,-.091],[.459,-.064],[.462,-.02],[.45,.015],[.423,.015]],0x902316,22)
  b.profile([[.42,.016],[.436,.026],[.422,.035],[.412,.022]],polish,22)
  for(let i=0;i<12;i++){
    const a=i*TWOPI/12,x=sin(a),z=cos(a)
    b.rod(V(x*.39,-.355,z*.39),V(x*.467,-.019,z*.467),.012,silver)
    b.rod(V(x*.467,-.075,z*.467),V(x*.467,.031,z*.467),.021,iron)
    if(i%4===0)b.rod(V(x*.26,-.474,z*.26),V(x*.42,-.939,z*.42),.022,iron)
  }
  return b.finish()
}
function cymbals(){
  const b=instrument()
  b.profile([[.013,.053],[.044,.05],[.077,.008],[.126,.007],[.196,-.003],[.263,-.019],[.265,-.023],[.216,-.018]],brass,22)
  b.rod(V(0,.066,0),V(0,-.06,0),.021,iron)
  return b.finish()
}
function sticks(){
  const b=instrument()
  b.rod(V(0,0,.055),V(0,0,.436),.009,0xbc8c59)
  b.add(new T.IcosahedronGeometry(.036,0),0xebede8,0,0,.421)
  return b.finish()
}
export function makeBand(parent){
  const alloy=new T.MeshStandardMaterial({color:0xffffff,vertexColors:true,metalness:.85,roughness:.225,side:T.DoubleSide,envMapIntensity:1.84})
  const cotton=new T.MeshStandardMaterial({color:0xeacdb2,roughness:.68,metalness:.08})
  const skin=new T.CircleGeometry(.424,22)
  skin.rotateX(-PI/2);skin.translate(0,.024,0)
  const temp=new T.Object3D()
  const choir=[]
  function row(geometry,n,mat,animate){
    const mesh=new T.InstancedMesh(geometry,mat,n)
    mesh.name='Pavilion / airborne ensemble'
    mesh.castShadow=mesh.receiveShadow=true
    mesh.frustumCulled=false
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
    parent.add(mesh)
    choir.push(t=>{
      for(let i=0;i<n;i++){
        animate(t,i,i/(n-1)-.5)
        temp.updateMatrix()
        mesh.setMatrixAt(i,temp.matrix)
      }
      mesh.instanceMatrix.needsUpdate=true
    })
  }
  const place=(a,r,h,pitch=0,yaw=0,roll=0,size=1)=>{
    temp.position.set(sin(a)*r,h,-cos(a)*r)
    temp.rotation.set(pitch,-a+yaw,roll,'YXZ')
    temp.scale.setScalar(size)
  }
  const rhythm=t=>t*TWOPI*2
  const play=(t,i)=>Math.max(0,sin(rhythm(t)+i*.32))**3
  row(trumpet(),22,alloy,(t,i,x)=>{
    const a=x*1.01+.076,q=play(t,i)
    place(a,25+.132*q,2.115+.21*sin(i*.89+t*1.84)+.116*q,-.42-.151*q+.097*cos(i),.072*sin(i+t),.28*sin(i*4+t*.97),1.46)
  })
  row(trombone(),19,alloy,(t,i,x)=>{
    const q=play(t,i+2.6)
    place(x*1.026,23.997+.13*cos(3*t+i),1.05+.24*sin(i*.69+t*1.31)+.134*q,-.436-.17*q,.119*sin(i+t*.872),.09*sin(i*.678),1.192)
  })
  row(horn(),11,alloy,(t,i,x)=>{
    const q=play(t,i+4)
    place(.99*x-.068,26.27,2.89+.236*cos(i*1.204+t*.88)+.114*q,-.4-.193*q,.11*sin(i+t*.88),-.34+.25*sin(i*.85+t),1.19)
  })
  const drum=(t,i,x)=>place(x*.924,27.89,1.134+.07*sin(i*1.3+t)+.035*play(t,i),0,0,.028*cos(i+t))
  row(timpani(),10,alloy,drum)
  row(skin,10,cotton,drum)
  row(sticks(),20,alloy,(t,i,x)=>{
    const j=i>>1,d=i%2?1:-1
    drum(t,j,j/9-.5)
    temp.translateX(.19*d).translateY(.34).translateZ(-.39)
    temp.rotateY(-d*.18)
    temp.rotateX(.28+.44*Math.max(0,sin(rhythm(t)+j*.32+PI*d*.5))**2)
  })
  row(cymbals(),16,alloy,(t,i,x)=>{
    const j=i>>1,d=i%2?1:-1
    const k=play(t,j*2)
    place((j/7-.5)*.91+d*(.008-.007*k),26.16,1.49+.13*cos(i*.38+1.44*t),-.59,-.214+.111*sin(j),d*(PI/2-.084+.079*k),1.225)
  })
  return {update(t){for(const tick of choir)tick(t)}}
}
