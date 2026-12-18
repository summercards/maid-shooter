import * as T from 'three'
import {kit,node} from './games-core.js'
import {SplatBuilder} from './gaussian.js'
import {makeFreight} from './race-freight.js'
import {truckTrail} from './race-truck-trail.js'
import {deckHeight} from './race-decks.js'

const steel=0x7e7873,nickel=0xb2ada0,black=0x1b1b21,blue=0x334657,deck=0x524742
const tau=Math.PI*2
function coach(locomotive){
  const unit=new T.Group(),k=kit(unit)
  k.box(black,0,1.09,0,3.07,1.09,18.6)
  k.box(steel,0,2.61,0,3.38,2.96,18.14)
  k.box(nickel,0,4.035,0,3.28,.32,18)
  for(let i=0;i<6;i++){
    const z=i*2.84-7.1
    k.box(deck,0,4.17,z,1.58,.29,2.01)
    for(let j=0;j<12;j++)k.box(black,0,4.336,z-.78+j*.14,1.3,.038,.08)
  }
  for(const sign of [-1,1]){
    const x=sign*1.7
    for(let j=0;j<9;j++)k.box(j%2?steel:nickel,x,1.16+j*.092,0,.045,.062,18.18)
    k.box(blue,x,2.92,0,.068,1.43,18.18)
    k.box(0xaf4127,x,2.037,0,.065,.161,18.19)
    k.box(nickel,x,3.94,0,.091,.132,18.2)
    for(let j=-6;j<=6;j++){
      const z=j*1.357,door=j%5===0
      if(door)k.box(steel,x*1.03,2.32,z,.058,2.84,1.23)
      k.box(black,x*1.046,2.971,z,.061,1.071,1.141)
      k.box(j%3?0x5a6872:0xc59974,x*1.063,2.972,z,.034,.937,.994,0,0,0,j%3?.48:1.66)
      k.box(nickel,x*1.074,2.99,z,.037,door?2.22:1.013,.059)
      for(const h of [1.13,2.11,3.84])k.cyl(steel,x*1.047,h,z+.61,.043,.062,0,0,Math.PI/2)
    }
    k.cyl(black,x*.74,.738,0,.191,17,Math.PI/2)
    for(const z of [-7.69,-5.16,5.16,7.69]){
      for(const [u,r,c] of [[1.18,.59,black],[1.33,.43,steel],[1.51,.214,black],[1.59,.104,nickel]])
        k.cyl(c,sign*u,.61,z,r,.2,0,0,Math.PI/2)
      k.box(black,1.51*sign,.89,z, .17,.34,1.64)
    }
    for(const z of [-9.14,9.14]){
      k.box(blue,sign*1.01,2.98,z,1.172,1.49,.224)
      k.box(0x15222e,sign*1.01,3,z,1.001,1.29,.272)
      k.box(0x64727a,sign*1.01,3.44,z,.929,.26,.29)
      k.beam(black,[sign*.64,2.47,z*1.018],[sign*1.32,3.17,z*1.018],.047)
      k.box(black,sign*1.42,1.96,z,.48,.54,.21)
      k.cyl(0xfff3d1,sign*1.42,1.96,z*1.021,.178,.236,Math.PI/2,0,0,z>0&&locomotive?15:1)
      k.box(black,0,2.22,z,.96,2.76,.31)
      k.box(steel,0,2.23,z*1.021,.77,2.69,.19)
      k.box(0x222a2f,0,3,z*1.034,.68,1,.084)
      k.box(black,0,.69,z*1.025,2.92,.48,.29)
      k.box(nickel,0,.68,z*1.042,3.02,.07,.096)
    }
  }
  k.box(black,0,3.81,9.48,1.53,.601,.14)
  k.text('7 EXP',0,3.81,9.577,.285,0xffa22c,4)
  k.box(black,0,.77,-9.77,1,.52,.96)
  k.finish()
  if(locomotive){
    const beam=new SplatBuilder()
    for(const sign of [-1,1]){
      beam.add(sign*1.42,1.96,9.57,.39,.37,.35,[0,0,0],3.4,3.7,4,.59)
      beam.add(sign*1.42,1.96,9.64,2.36,.064,.37,[0,0,0],.43,1.4,3.4,.48)
      beam.add(sign*1.42,.96,13,.98,.29,3.73,[.16,0,0],.71,.68,.55,.28)
    }
    beam.finish(unit)
  }
  return unit
}
function copy(train){
  const g=new T.Group()
  for(const m of train.children){
    const instance=new T.InstancedMesh(m.geometry,m.material,m.count)
    instance.instanceMatrix=m.instanceMatrix;instance.instanceColor=m.instanceColor
    g.add(instance)
  }
  return g
}
export function transit(root,track,g){
  const standard=coach(false)
  const trains=g.trams.map(()=>Array.from({length:4},(_,i)=>{
    const model=i?copy(standard):coach(true)
    root.add(model);model.visible=false
    return model
  }))
  const trucks=g.trucks.map((a,index)=>{
    const model=makeFreight(index)
    root.add(model)
    model.visible=false
    model.userData.trail=truckTrail(model,index)
    track.pose(model,a.s,0,deckHeight(a.s,1)+.012)
    return model
  })
  return ()=>{
    for(const [i,train] of trains.entries()){
      const a=g.trams[i]
      train.forEach((m,j)=>{
        const s=a.s+19.95*j,d=s-g.player.s
        m.visible=a.active&&s>=a.lo&&s<=a.hi&&d>-90&&d<450
        if(!m.visible)return
        track.pose(m,s,a.x,deckHeight(s,a.level)+.13)
        m.rotation.x=Math.atan((track.height(s+9)-track.height(s-9))/18)
      })
    }
    trucks.forEach((m,i)=>{
      const a=g.trucks[i]
      m.visible=a.active&&Math.abs(g.player.s-a.s)<235
      if(m.visible){
        m.userData.drive(a)
        m.userData.trail(a)
      }
    })
  }
}
