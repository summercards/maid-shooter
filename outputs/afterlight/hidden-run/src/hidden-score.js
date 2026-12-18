import * as T from 'three'
import {randomStream} from './gaussian.js'
import {batch} from './hidden-world.js'
const {PI,sin,cos}=Math,{smoothstep:ss}=T.MathUtils,TAU=PI*2
const V=(...a)=>new T.Vector3(...a)
function mesh(g,geo,mat,x=0,y=0,z=0){
 const m=new T.Mesh(geo,mat);g.add(m);m.position.set(x,y,z);return m
}
const steel=(color,r=.32,m=.74)=>new T.MeshStandardMaterial({color,roughness:r,metalness:m})
const lit=(color,k)=>new T.MeshBasicMaterial({color:new T.Color(color).multiplyScalar(k)})
function rim(g,material,r,w,y){
 const m=mesh(g,new T.TorusGeometry(r,w,8,96),material,0,y,0);m.rotation.x=PI*.5;return m
}
function rockets(group){
 const r=randomStream(494),hot=[0xffc7a0,0xff6e3b,0xffebc7,0xff8e75],bursts=[]
 for(let j=0;j<12;j++){
  const n=120,positions=new Float32Array(n*6),colors=new Float32Array(n*6),seeds=[]
  for(let i=0;i<n;i++){
    const a=r()*TAU,y=2*r()-1,m=Math.sqrt(1-y*y)
    seeds.push(V(m*cos(a),y,m*sin(a)).multiplyScalar(6+11*r()))
    const c=new T.Color(hot[j%4]).multiplyScalar(.32+r()*4)
    c.toArray(colors,i*6);c.clone().multiplyScalar(.04).toArray(colors,i*6+3)
  }
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.BufferAttribute(positions,3));geo.setAttribute('color',new T.BufferAttribute(colors,3))
  const mat=new T.LineBasicMaterial({vertexColors:true,transparent:true,depthWrite:false,blending:T.AdditiveBlending})
  const obj=new T.LineSegments(geo,mat)
  obj.position.set((j%2?1:-1)*(14+r()*13),21+r()*29,30+r()*22)
  obj.frustumCulled=false;group.add(obj)
  bursts.push(t=>{
    const dt=t-123.58-j*.435
    obj.visible=dt>0&&dt<2.65
    if(!obj.visible)return
    const travel=u=>1.55*(1-Math.exp(-u*1.55)),a=travel(dt),b=travel(dt*.76)
    seeds.forEach(({x,y,z},i)=>{
      const k=6*i
      positions[k]=x*a;positions[k+1]=y*a-dt*dt*2;positions[k+2]=z*a
      positions[k+3]=x*b;positions[k+4]=y*b-dt*dt*1.84;positions[k+5]=z*b
    })
    geo.attributes.position.needsUpdate=true
    mat.opacity=(1-ss(dt,.42,2.65))*(.9+.1*sin(dt*49))
  })
 }
 return t=>bursts.forEach(f=>f(t))
}
export function floatingTable(parent){
 const root=new T.Group(),table=new T.Group()
 parent.add(root);root.add(table)
 const flash=rockets(root),b=batch(table)
 const iron=steel(0x303637),chrome=steel(0x839396,.21),emerald=lit(0x25ff94,2),lamp=lit(0xc8eeff,3.1)
 mesh(table,new T.CylinderGeometry(7.3,6.57,1.56,96),iron,0,-4.8)
 for(const [r,y,w] of [[7.24,-4.16,.18],[6.97,-5.05,.08],[6.55,-5.58,.11],[5.72,-5.59,.043],[5.51,-5.73,.027],[8.92,4.05,.11],[8.84,4.64,.14],[8.43,4.31,.045],[8.47,3.96,.045]])rim(table,w<.044?emerald:chrome,r,w,y)
 mesh(table,new T.CylinderGeometry(8.99,8.92,.55,96,1,true),iron,0,4.37)
 mesh(table,new T.CylinderGeometry(4.7,4.18,.8,80),chrome,0,-5.89)
 mesh(table,new T.CylinderGeometry(3.97,1.2,.79,64),iron,0,-6.42)
 mesh(table,new T.SphereGeometry(.74,32,12),lamp,0,-6.61).scale.y=.46
 const cyl=(i,y,r,n=64)=>V(r*sin(i*TAU/n),y,r*cos(i*TAU/n))
 for(let i=0;i<96;i++){
   b.box(0xbcdef8,cyl(i,-5.92,4.47,96),.18,.45,.19,TAU*i/96,true)
   if(!(i%2))b.beam(0x505969,cyl(i,4,8.82,96),cyl(i+2,4.65,8.49,96),.045)
   b.box(0x627072,cyl(i,-4.88,7.013,96),.036,1.21,.23,TAU*i/96)
 }
 // Each face is a bank of LED cells on an inclined steel case.
 const canvas=document.createElement('canvas');canvas.width=1024;canvas.height=640
 const ctx=canvas.getContext('2d'),map=new T.CanvasTexture(canvas)
 map.colorSpace=T.SRGBColorSpace;map.anisotropy=4
 const screen=new T.MeshBasicMaterial({map,color:new T.Color(2.18,2.18,2.18)})
 for(let i=0;i<4;i++){
    const a=i*PI/2,side=new T.Group();table.add(side);side.rotation.y=a
    const board=new T.Group();side.add(board);board.position.set(0,-.05,6.05);board.rotation.x=.365
    mesh(board,new T.BoxGeometry(12.13,7.63,.31),iron)
    mesh(board,new T.BoxGeometry(11.82,7.38,.048),screen,0,0,.159)
    for(const x of [-1,1]){
      let prev
      for(let k=0;k<=12;k++){
        const y=k*.67-3.98,r=4.99+k*.153
        const edge=V((5.98+(k%2)*.42)*x,y,r).applyAxisAngle(V(0,1,0),a)
        if(prev)b.beam(0x748185,edge,prev,.052)
        prev=edge
      }
    }
 }
 b.finish()
 let last=-1
 return t=>{
    root.visible=t>118.2
    if(!root.visible)return
    table.position.set(0,29.4+.18*cos(t*2)+8*(1-ss(t,118,121.6)),24)
    table.rotation.y=PI-.26+.23*ss(t,120,128)
    flash(t)
    const frame=Math.floor(t*14)
    if(last===frame)return
    last=frame
    ctx.fillStyle='#050b0e';ctx.fillRect(0,0,1024,640)
    ctx.font='bold 48px Consolas,monospace';ctx.textBaseline='middle'
    function words(s,x,y,c){
      ctx.fillStyle=ctx.shadowColor=c;ctx.shadowBlur=9;ctx.fillText(s,x,y);ctx.shadowBlur=0
    }
    words('RANK',46,55,'#4ef7a4');words('PLAYER NAME',299,55,'#4ef7a4');words('SCORE',825,55,'#4ef7a4')
    for(let j=0;j<10;j++){
       const y=113+53*j,c=['#ff577b','#ff9058','#f4d889','#ceac76','#a9ab6e'][j]||'#36779a'
       ctx.fillStyle='#182228';ctx.fillRect(28,y-29,968,1.5)
       if(t<121.35+.093*j)continue
       const amount=ss(t,123.8,126.45)
       const done=!j&&t>=126.45
       const roll=(n,off)=>Array.from({length:n},(_,k)=>String.fromCharCode(65+(k*7+off+frame*5)%26)).join('')
       const noise=t>122.12+j*.11&&t<125+j*.28
       words((j+1)+(['ST','ND','RD'][j]||'TH'),55,y,c)
       words(done?'PARZIVAL':(!j&&amount>0?'PARZIVAL'.slice(0,Math.floor(amount*8))+roll(8-Math.floor(amount*8),2):noise?roll(8,j):''),238,y,c)
       words(!j&&amount>0?String(Math.round(amount*5432)):noise?String((frame*71+j*1541)%9999):'0',851,y,c)
    }
    ctx.fillStyle='rgba(1,5,7,.44)'
    for(let x=0;x<=1024;x+=5)ctx.fillRect(x,0,1.2,640)
    for(let y=0;y<=640;y+=5)ctx.fillRect(0,y,1024,1.32)
    map.needsUpdate=true
 }
}
export function capsule(parent){
 const group=new T.Group(),casework=new T.Group(),body=new T.Group()
 parent.add(group);group.position.set(4.6,.052,-5.22);group.add(casework,body)
 const bronze=steel(0xaa5029,.29,.71),gilt=steel(0xf6a05a,.21,.77),stained=steel(0x4b180d,.7,.16)
 const profile=[[.26,0],[.27,.22],[.28,.24],[.27,.28],[.22,.29],[.22,.32],[.19,.34],[.17,.35],[.17,.37],[.136,.389],[.096,.394],[.09,.41],[.08,.42],[.08,.46],[.02,.47],[0,.48]]
 mesh(casework,new T.LatheGeometry(profile.map(p=>new T.Vector2(...p)),64),bronze)
 mesh(body,new T.CylinderGeometry(.038,.038,.398,40),stained)
 for(const j of [-1,1]){
   mesh(body,new T.CylinderGeometry(.044,.044,.075,36),bronze,0,.184*j)
   for(const y of [.146,.194,.204,.218,.226,.245])rim(body,gilt,y>.23?.033:.045,.003,j*y)
   mesh(body,new T.SphereGeometry(.043,28,16),bronze,0,.223*j)
   mesh(body,new T.SphereGeometry(.017,20,12),gilt,0,.269*j)
 }
 const pts=Array.from({length:160},(_,j)=>V(.0385*cos(j*.24),-.145+j*.00182,.0385*sin(j*.24)))
 mesh(body,new T.TubeGeometry(new T.CatmullRomCurve3(pts),160,.0027,5),gilt)
 return t=>{
    group.visible=t>114.68
    casework.position.y=-.48+.53*ss(t,114.8,115.58)
    body.position.y=.287+.22*ss(t,115.37,115.96)+.44*ss(t,115.96,117.36)
    body.visible=t>115.51;body.rotation.set(-.31*ss(t,115.7,116.8),t*2.4,.36*sin((t-115.5)*4)*ss(t,115.5,116.6))
 }
}