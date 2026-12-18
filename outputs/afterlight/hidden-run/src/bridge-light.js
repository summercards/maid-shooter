import * as T from 'three'
const {smoothstep:ss}=T.MathUtils
const up=new T.Vector3(0,1,0),dir=new T.Vector3(34,22,-100)
const right=new T.Vector3().crossVectors(up,dir).normalize()
const vertical=new T.Vector3().crossVectors(dir,right).normalize()

// Shadow origin moves only by an integral number of light-space texels.
// A fixed light-space grid prevents crawl on the suspension wires.
export function stableSun(light,center){
  const texel=74/light.shadow.mapSize.x
  for(const axis of [right,vertical]){
    const t=center.dot(axis)
    center.addScaledVector(axis,Math.round(t/texel)*texel-t)
  }
  light.target.position.copy(center)
  light.position.copy(center).add(dir)
}

// These are positions on the original physical track. Probe lighting must
// remain independent of player Y: looking out from the shade cannot dim a tower.
export function bridgeLighting(city,track,fleet,sun,ironwork){
  const targets=[]
  const coatings=[]
  fleet.children[0].traverse(o=>{
    if(o.material?.userData.bridgeLighting)coatings.push(o.material)
  })
  const scene=city.scene
  const center=new T.Vector3(),pos=new T.Vector3()
  function capture(renderer){
    const gen=new T.PMREMGenerator(renderer)
    const skipped=[]
    const home=city.dome.position.clone(),prev=sun.target.position.clone()
    const restore=renderer.shadowMap.autoUpdate
    // Static local environment only. Do not capture vehicles, sprites,
    // fog splats or a second reflective pass inside the six cube views.
    scene.traverseVisible(o=>{
      if(o===fleet||o===city.water||o.material?.transparent)skipped.push(o)
    })
    for(const o of skipped)o.visible=false
    try{
      renderer.shadowMap.autoUpdate=false
      for(const [s,x,y] of [[7,.18,.937],[195,3.4,-.78],[390,-2.2,-7.81]]){
        const position=track.at(s,x,y)
        ironwork(s,0)
        stableSun(sun,track.at(s+17,0,0,center))
        city.dome.position.copy(position)
        renderer.shadowMap.needsUpdate=true
        targets.push(gen.fromScene(scene,0,.146,6600,{size:128,position}))
      }
    }finally{
      gen.dispose()
      for(const o of skipped)o.visible=true
      city.dome.position.copy(home)
      sun.target.position.copy(prev);sun.position.copy(prev).add(dir)
      renderer.shadowMap.autoUpdate=restore
      renderer.shadowMap.needsUpdate=true
    }
  }
  return (renderer,p)=>{
    if(!targets.length){capture(renderer);ironwork(p.s,0)}
    // Distance to the actual upper slab, including lateral openings.
    // On this track level zero is the top surface. The entry consists
    // of two half decks; the full upper span begins at 330 metres.
    const s=p.s,y=track.height(s)-p.position.y
    const buried=ss(y,2.5,7.9)
    const side=ss(p.x,-1.6,1.6)
    const slot=ss(s,428,442)*(1-ss(s,518,536))*ss(p.x,2,6)
    const covered=buried*((1-side)*ss(s,218,315)+side*ss(s,314,352))*(1-.52*slot)
    const arriving=ss(s,30,138)
    const i=arriving<1?0:1
    for(const mat of coatings){
      const u=mat.userData.bridgeLighting
      mat.envMap=targets[i].texture
      u.otherProbe.value=targets[i+1].texture
      u.probeMix.value=i===0?arriving:covered
      u.skyAccess.value=1-.52*covered
      // Same 12 metre stations and the same missing span above the
      // transfer ramp as the visible lower-deck crossframes.
      const at=Math.round((s-6)/12)*12+6
      for(let j=0;j<9;j++){
        const station=at+12*(Math.floor(j/3)-1),x=-9.8+(j%3)*8.68
        const installed=station>=330&&station<606&&!(x>4.5&&station>=430&&station<527)
        track.at(station,x,-1.688,pos)
        const power=installed?34*buried*(1-ss(s,560,606))*(1-ss(Math.abs(s-station),12,17.97)):0
        u.fittings.value[j].set(pos.x,pos.y,pos.z,power)
      }
    }
  }
}
