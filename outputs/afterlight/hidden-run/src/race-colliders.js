import R from '@dimforge/rapier3d-compat'
import * as T from 'three'
import {approachGuards,riverGuide,gates,barriers,deckHeight,gateLift,rampHeight,bridgeBend,bridgePoint,bridgeLift,railBends,brokenRise} from './race-decks.js'
import {truckBodies} from './race-truck-motion.js'
import {jumps,rampProfile} from './race-rules.js'
const {smoothstep:ss}=T.MathUtils
const rot=(heading,pitch=0)=>new T.Quaternion().setFromEuler(new T.Euler(pitch,-heading,0,'YXZ'))
const groups=member=>(member<<16)|0xffff
export const roadMask=(8<<16)|2
export const carGroup=groups(8)

// Build contact surfaces from the same sampled cross-sections as the visible decks.
// There is never a collision floor in a gap. Guard rails include the vertical
// front face of a divider, so a square hit and a grazing hit behave differently.
export function collisionWorld(world,track,game){
  const {at,width,angle}=track,updates=[],colliders=new Map()
  function add(desc,label,body,road=false){
    const collider=world.createCollider(desc.setFriction(road?.48:.24).setRestitution(.08)
      .setCollisionGroups(groups(road?2:4)),body)
    colliders.set(collider.handle,label)
    return collider
  }
  function solid(s,x,y,w,h,d,name){
    return add(R.ColliderDesc.cuboid(w/2,h/2,d/2).setTranslation(...at(s,x,y).toArray())
      .setRotation(rot(angle(s))),name)
  }
  function batch(){
    const v=[],f=[]
    const face=(a,b,c,d)=>{
      const i=v.length/3
      v.push(...a,...b,...c,...d)
      f.push(i,i+1,i+2,i+2,i+1,i+3)
    }
    return {face,shape:(flags=0)=>v.length?new R.TriMesh(new Float32Array(v),new Uint32Array(f),flags):null}
  }
  function submit(data,road,name,weld=false){
    const shape=data.shape(weld?R.TriMeshFlags.FIX_INTERNAL_EDGES:0)
    if(shape)return add(new R.ColliderDesc(shape),name,null,road)
  }
  const ribbon=(road,wall,s,e,left,right,y,u,ls=0,rs=0,deform=null)=>{
    const a=typeof left==='number'?left:left(s),b=typeof right==='number'?right:right(s)
    const c=typeof left==='number'?left:left(e),d=typeof right==='number'?right:right(e)
    const p=(x,h=0)=>(deform?deform(s,x,h):at(s,x,y+h)).toArray()
    const q=(x,h=0)=>(deform?deform(e,x,h):at(e,x,u+h)).toArray()
    if(road)road.face(p(a),p(b),q(c),q(d))
    const edge=(x,z,k,side)=>{
      if(!k)return
      const rad=k===2?.267:.295,hh=k===2?.81:1.01
      const l=x-rad,r=x+rad,ll=z-rad,rr=z+rad
      wall.face(p(l,-.32),p(r,-.32),p(l,hh),p(r,hh))
      wall.face(q(ll,hh),q(rr,hh),q(ll,-.32),q(rr,-.32))
      wall.face(p(l,-.32),p(l,hh),q(ll,-.32),q(ll,hh))
      wall.face(p(r,hh),p(r,-.32),q(rr,hh),q(rr,-.32))
      wall.face(p(l,hh),p(r,hh),q(ll,hh),q(rr,hh))
    }
    edge(a,c,ls,-1);edge(b,d,rs,1)
  }
  const moving=(from,to,left,right,height,phase,ls=0,rs=0,deform=null)=>{
    let last=NaN,floor,rail
    const cook=()=>{
      const value=phase()
      if(value===last)return
      last=value
      const deck=batch(),edge=batch()
      const step=deform?1:2
      for(let s=from;s<to;s+=step){
        const z=Math.min(s+step,to)
        ribbon(deck,edge,s,z,left,right,height(s),height(z),ls,rs,deform)
      }
      if(!floor){floor=submit(deck,true,'deck');rail=submit(edge,false,'rail')}
      else{floor.setShape(deck.shape());if(rail)rail.setShape(edge.shape())}
    }
    cook();updates.push(cook)
  }
  // Static strips and removable surfaces are separate collision objects.
  const cuts=new Set([-42,145,330,1470,1590,1702,1747,1940,2060,2480,2580,3084,5369,5420,5510])
  for(let s=-40;s<5510;s+=2)cuts.add(s)
  for(const q of [...gates,...game.events]){cuts.add(q.s);cuts.add(q.end)}
  for(const j of railBends)cuts.add(j.from)
  for(const guard of approachGuards)cuts.add(guard.start)
  for(const q of game.balls){cuts.add(q.s-5);cuts.add(q.s+5)}
  const holes=game.events.map(batch),end=batch()
  let road=batch(),wall=batch(),chunk=-1
  const marks=[...cuts].sort((a,b)=>a-b)
  const L=s=>-width(s)
  for(let i=1;i<marks.length;i++){
    const s=marks[i-1],e=marks[i],m=.5*(s+e)
    if(Math.floor(m/128)!==chunk){
      submit(road,true,'deck',chunk>=13&&chunk<=20);submit(wall,false,'rail')
      road=batch();wall=batch();chunk=Math.floor(m/128)
    }
    if(m>=1590&&m<1747)continue
    if(m>=5369&&m<5420){ribbon(end,wall,s,e,L,width,0,0);continue}
    const strip=(l,r,level,ls,rs,buf=road)=>ribbon(buf,wall,s,e,l,r,deckHeight(s,level),deckHeight(e,level),ls,rs)
    const taper=approachGuards.find(q=>m>=q.start&&m<q.end)
    if(taper)ribbon(null,wall,s,e,0,taper.edge,deckHeight(s,taper.level),deckHeight(e,taper.level),0,2)
    const gate=gates.find(q=>m>=q.s&&m<q.end)
    if(gate){
      strip(L,gate.x,0,1,2)
      if(gate.x>0)strip(L,gate.x,1,1,2)
      continue
    }
    if(m>=145&&m<330||m>=1470&&m<1590||m>=2480&&m<2580){
      strip(L,0,0,1,2);strip(0,width,1,2,1);continue
    }
    if(m>=330&&m<1470||m>=2060&&m<2480){
      const side=game.trucks.some(a=>Math.abs(m-a.s)<8)?0:1
      strip(L,width,1,side,side)
      if(m>=2060){strip(L,0,0,1,1);continue}
    }
    const bend=railBends.find(j=>m>=j.from&&m<j.s)
    if(bend){if(bend.side<0)strip(0,width,0,0,1);else strip(L,0,0,1,0);continue}
    if(m>=3084&&m<3145){
      strip(L,-4.5,0,1,0);strip(4.5,width,0,0,1)
      if(m<3110)ribbon(road,wall,s,e,-4.5,4.5,rampProfile(jumps[1],s),rampProfile(jumps[1],e))
      continue
    }
    const h=game.events.findIndex(a=>m>=a.s&&m<a.end)
    if(h>=0){
      const sign=game.events[h].side
      strip(L,0,0,sign>0?1:0,0,sign>0?road:holes[h])
      strip(0,width,0,0,sign<0?1:0,sign<0?road:holes[h])
      continue
    }
    const dent=game.balls.find(a=>Math.abs(m-a.s)<5)
    if(dent){strip(L,dent.x-5,0,1,0);strip(dent.x+5,width,0,0,1);continue}
    strip(L,width,0,1,1)
  }
  submit(road,true,'deck');submit(wall,false,'rail')
  const finish=submit(end,true,'park')
  const gaps=holes.map(b=>submit(b,true,'bridge'))
  updates.push(()=>{
    gaps.forEach((c,i)=>{if(c&&c.isEnabled()!==(game.events[i].age<.075))c.setEnabled(!c.isEnabled())})
    if(finish.isEnabled()===game.finalStrike)finish.setEnabled(!game.finalStrike)
  })
  for(const [i,q] of gates.entries()){
    moving(q.s,q.end,q.x+.18,width,s=>rampHeight(q,s,game.leaves[i]),()=>game.leaves[i],2,1)
  }
  for(let j=0;j<4;j++){
    const x=j*7-14,phase=()=>bridgeLift(j,game.open)
    const margin=s=>.025+.11*ss(s,1590,1695)
    moving(bridgeBend.from,bridgeBend.s,s=>x+margin(s),s=>x+7-margin(s),()=>0,phase,j===0?1:0,j===3?1:0,
      (s,u,h)=>bridgePoint(track,s,u,h,j,phase()))
  }
  for(const j of railBends){
    const rise=s=>brokenRise(s,j.side*6,game),left=j.side===-1
    moving(j.from,j.s,left?L:0,left?0:width,rise,()=>rise(j.s),left?1:0,left?0:1)
  }
  // Local depressions use a tessellated bed with a raised rim.
  for(const [index,b] of game.balls.entries()){
    let crater,prev=-1
    updates.push(()=>{
      const cut=+(game.balls[index].hits>0)
      if(prev===cut)return
      prev=cut
      const bed=batch()
      const pt=(x,z)=>{
        const r=Math.hypot(x,z)
        return at(b.s+z,b.x+x,cut*(.18*Math.exp(-((r-2.88)**2)*5)-1.56*(1-ss(r,.1,2.96)))).toArray()
      }
      for(let x=-5;x<5;x+=.5)for(let z=-5;z<5;z+=.5)bed.face(pt(x,z),pt(x+.5,z),pt(x,z+.5),pt(x+.5,z+.5))
      if(!crater)crater=submit(bed,true,'dent')
      else crater.setShape(bed.shape())
    })
  }
  // Sign faces, exposed beams and the lip of each landing deck.
  for(const s of [111,1519,riverGuide])for(const side of [-1,1])solid(s,side*6.58,8.94,11.24,4.02,.62,'sign')
  for(const s of [742,1107,2900,3340,3677,4034,4215,5017])solid(s,0,10,20,3.37,.88,'sign')
  for(const q of game.events){
    if(!q.side)continue
    const w=width(q.end)
    solid(q.end,q.side*w/2,-.82,w,1.61,.43,'beam')
  }
  solid(1747,0,-.72,28,1.43,.52,'beam')
  for(const b of barriers)solid(b.s,b.x,-7.8,b.w,2.2,2,'barrier')
  solid(-39,0,1,29,2,.6,'rail')
  for(const s of [3110,3145])solid(s,0,-3.7,9,7.38,.36,'pit')
  // Kinematic bodies feed a real relative velocity into the contact solver.
  function movingBody(label,pieces,get){
    const body=world.createRigidBody(R.RigidBodyDesc.kinematicPositionBased().setEnabled(false))
    for(const d of pieces)add(d,label,body)
    let last=null
    updates.push(()=>{
      const pose=get()
      if(!pose){if(last)body.setEnabled(false);last=null;return}
      const {p,q}=pose
      if(!last||last.distanceToSquared(p)>6.25){
        body.setEnabled(true);body.setTranslation(p,true);body.setRotation(q,true)
      }
      body.setNextKinematicTranslation(p);body.setNextKinematicRotation(q);last=p
    })
  }
  const shape=(w,h,d,x,y)=>R.ColliderDesc.cuboid(w*.5,h*.5,d*.5).setTranslation(x,y,0)
  // Detached bridge sections keep their steel underside while falling.
  for(const [index,w] of game.events.entries()){
    if(w.s>1600)continue
    const size=width(w.s),length=w.end-w.s
    movingBody('beam',[R.ColliderDesc.cuboid(size*.5,.53,length*.5).setTranslation(w.side*size*.5,-.61,-length*.5)],()=>{
      const age=game.events[index].age
      if(age<.075||age>2.41)return null
      const p=at(w.s,0,-Math.min(55,age*age*6))
      const q=new T.Quaternion().setFromEuler(new T.Euler(-Math.min(1.49,age*age*1.98),-angle(w.s),w.side*Math.min(.49,age*.44),'YXZ'))
      return {p,q}
    })
  }
  truckBodies(game,track,movingBody,shape)
  game.trams.forEach((_,i)=>{
    for(let j=0;j<4;j++)movingBody('tram',[shape(3.38,4.1,18.8,0,2.11)],()=>{
      const a=game.trams[i],s=a.s+19.95*j
      if(!a.active||s<a.lo||s>a.hi)return null
      return {p:at(s,a.x,deckHeight(s,a.level)+.13),q:rot(angle(s),Math.atan((track.height(s+9)-track.height(s-9))/18))}
    })
  })
  game.balls.forEach((_,i)=>movingBody('ball',[R.ColliderDesc.ball(2.51)],()=>{
    const b=game.balls[i]
    return b.at>=0&&{p:at(b.s,b.cx,b.y),q:rot(0)}
  }))
  const step=()=>{
    for(let i=0;i<gates.length;i++){
      let u=0
      for(const c of game.field)if(!c.out)u=Math.max(u,gateLift(gates[i],c.s))
      game.leaves[i]=u
    }
    for(const tick of updates)tick()
  }
  step()
  return {step,colliders}
}
