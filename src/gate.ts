import * as T from 'three'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { heroes, spacing, type Gate, type Run } from './game'
import { asset } from './resource'
import { modNames } from './tactics'

const reduced=matchMedia("(prefers-reduced-motion:reduce)").matches
function burst(scene:T.Scene){
  const shards=new T.InstancedMesh(new T.OctahedronGeometry(1),
    new T.MeshBasicMaterial({fog:false,transparent:true,depthWrite:false}),44)
  const wave=new T.Mesh(new T.RingGeometry(.965,1,64),
    new T.MeshBasicMaterial({fog:false,transparent:true,depthWrite:false,blending:T.AdditiveBlending}))
  const origin=new T.Group()
  wave.renderOrder=shards.renderOrder=2.5
  origin.add(shards,wave)
  scene.add(origin)
  const spark=new T.Object3D()
  const colors=[0xffdb44,0x48f7ff,0xffffff]
  for(let i=0;i<shards.count;i++)shards.setColorAt(i,new T.Color(colors[i%3]))
  shards.frustumCulled=false
  let age=1,scale=1
  return (dt:number,anchor:T.Vector3,start:number)=>{
    if(start){
      origin.position.copy(anchor)
      origin.position.y=1.65
      origin.position.z+=.34
      scale=start
      age=0
    }
    age+=dt/(scale===1?.58:.34)
    origin.visible=age<1
    if(!origin.visible)return
    const spread=scale*(1-(1-age)**3)
    wave.scale.setScalar(.52+spread*2.68)
    wave.material.opacity=(1-age)**2
    wave.material.color.set(0x39faff)
    for(let i=0;i<shards.count;i++){
      const a=i*2.4
      const d=spread*(1.3+(i%7)*.34)
      spark.position.set(Math.cos(a)*(.76+d),Math.sin(a)*(.88+d)-age*age*.66,d*.36)
      spark.rotation.set(age*6,0,a)
      const size=(1-age)*(.025+.009*(i%4))
      spark.scale.set(size*(3+i%5),size,size*.66)
      spark.updateMatrix()
      shards.setMatrixAt(i,spark.matrix)
    }
    shards.instanceMatrix.needsUpdate=true
  }
}


// Original 1.7 gate geometry and animated materials.
function housing(){
  const parts:T.BufferGeometry[]=[]
  function plate(path:number[][],depth:number,z:number,paint:number){
    const shape=new T.Shape(path.map(([x,y])=>new T.Vector2(x,y)))
    shape.closePath()
    const geo=new T.ExtrudeGeometry(shape,{depth,bevelSize:.014,bevelThickness:.014,bevelSegments:1})
    geo.translate(0,0,z)
    const normals=geo.attributes.normal
    const colors=new T.BufferAttribute(new Float32Array(normals.count*3),3)
    const ink=new T.Color(paint)
    for(let i=0;i<normals.count;i++){
      const light=.4+.6*Math.max(0,normals.getZ(i))+1.5*Math.max(0,normals.getY(i))
      colors.setXYZ(i,ink.r*light,ink.g*light,ink.b*light)
    }
    geo.setAttribute('color',colors)
    parts.push(geo)
  }
  for(const side of [-1,1]){
    const mirror=(path:number[][])=>path.map(([x,y])=>[side*x,y])
    plate(mirror([[1.075, 0.1], [1.22, 0.1], [1.22, 2.86], [0.96, 3.12], [0.36, 3.12], [0.5, 2.96], [0.88, 2.96], [1.075, 2.77]]), 0.22, -0.11, 3353936)
    plate(mirror([[1.16, 2.45], [1.24, 2.54], [1.24, 2.87], [0.98, 3.14], [0.63, 3.14], [0.74, 3.03], [0.94, 3.03], [1.16, 2.81]]), 0.28, -0.14, 8617889)
    plate(mirror([[0.94, 0.04], [1.28, 0.04], [1.28, 0.48], [1.14, 0.74], [1.03, 0.74], [1.03, 0.35], [0.94, 0.26]]), 0.48, -0.24, 2433086)
    plate(mirror([[1.15, 0.1], [1.29, 0.1], [1.29, 0.45], [1.15, 0.6]]), 0.52, -0.26, 8617889);
  }
  plate([[-0.63, 3.11], [-0.49, 2.96], [0.49, 2.96], [0.63, 3.11]], 0.28, -0.14, 2433086)
  return new T.Mesh(mergeGeometries(parts), new T.MeshBasicMaterial({ vertexColors: true, fog: false }))
}
const vertexShader = `
  varying vec2 p;
  void main(){
    p=position.xy;
    gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
  }`, field = `
  varying vec2 p;
  uniform vec3 tint, glow;
  uniform float clock, impact, fade;
  void main(){
    vec2 q=vec2(abs(p.x),p.y+1.55);
    // Signed distance from the inner edges of the gate, including the
    // clipped corners. The same contour drives the core and soft spill.
    float edge=max(max(q.x-1.085,q.y-2.99),(q.x+q.y-3.86)*.707);
    float rail=abs(edge);
    float scan=fract(q.y*.34-clock*.85);
    float wave=smoothstep(.75,1.,scan);
    float stripes=smoothstep(.38,.55,fract(p.y*14.));
    float density=.21+.56*smoothstep(.5,2.,q.y)+.12*wave+.045*stripes;
    vec3 body=mix(tint*.15,tint*.83,smoothstep(.6,2.98,q.y));
    float haze=exp(-rail*10.)+.75*exp(-abs(q.y)*5.-max(0.,edge)*9.);
    body+=tint*(.1*wave+.2*impact+.8*haze);
    float alpha=mix(density+.7*haze+.08*impact,haze,smoothstep(-.01,.01,edge));
    // Paired directional chevrons and moving bars inset in the metal rails.
    float arrow=abs(abs(q.y+.62*q.x-.87)-.105);
    float marks=(1.-smoothstep(.04,.065,arrow))*(1.-smoothstep(.38,.42,q.x));
    float bars=step(.48,fract((q.y-q.x*.65-clock*.3)*4.))*step(1.137,q.x)*step(q.x,1.20)*step(.79,q.y)*step(q.y,2.4);
    float led=max(1.-smoothstep(.022,.045,rail),bars);
    float shine=led+.72*marks;
    vec3 col=mix(body,glow*1.35+vec3(.35+impact),shine);
    gl_FragColor=vec4(col,fade*min(1.,alpha+shine)*smoothstep(-.08,.0,q.y));
    #include <colorspace_fragment>
  }`, reflection = `
  varying vec2 p;
  uniform vec3 tint,glow;
  uniform float impact, fade;
  void main(){
    vec2 q=abs(p);
    float beam=exp(-q.y*6.)*(1.-smoothstep(1.04,1.24,q.x));
    float pool=exp(-q.y*2.-abs(q.x-1.08)*5.)*(1.-smoothstep(1.3,1.72,q.x));
    vec3 col=mix(tint,glow,beam);
    gl_FragColor=vec4(col,fade*(beam+pool)*(.84+impact*.3));
    #include <colorspace_fragment>
  }`;

const modColors={blast:'#ffad50',frost:'#7ceaff',mark:'#e0a4ff'}
function sign(faces:HTMLImageElement[]){
  const canvas=document.createElement('canvas')
  canvas.width=512
  canvas.height=384
  const c=canvas.getContext('2d')!
  const texture=new T.CanvasTexture(canvas)
  texture.colorSpace=T.SRGBColorSpace
  const mesh=new T.Mesh(new T.PlaneGeometry(2.08,1.56),new T.MeshBasicMaterial({
    map:texture,transparent:true,alphaTest:.3,depthWrite:true,fog:false
  }))
  mesh.renderOrder=3
  let last=''
  function update(g:Gate,rescueTarget:number){
    const face=faces[rescueTarget]
    const mod=g.mod
    const key=[g.value,g.kind,g.mod,rescueTarget,face?.naturalWidth].join('/')
    if(last===key)return
    last=key
    const accent=g.value>0?'#60ffff':'#ff867f'
    const text=(g.value>0?'+':'')+g.value+'%'
    c.clearRect(0,0,512,384)
    c.textAlign='center'
    c.lineJoin='round'
    c.font='italic 800 208px "Barlow Condensed",sans-serif'
    c.strokeStyle='#150d29'
    c.lineWidth=24
    c.strokeText(text,250,177,448)
    c.fillStyle='white'
    c.fillText(text,250,174,448)
    c.fillStyle='#17112c'
    c.strokeStyle=accent
    c.lineWidth=6
    const x=mod?16:face?40:127
    c.fillRect(x,207,512-2*x,144)
    c.strokeRect(x,207,512-2*x,144)
    if(face?.naturalWidth){
      c.fillStyle=heroes[rescueTarget].color
      c.fillRect(44,211,136,136)
      c.drawImage(face,44,211,136,136)
    }
    const stat=g.kind==='power'?'火力':'攻速'
    if(mod){
      // Keep the stat and the tactical effect on one line. At distance
      // both labels get the same pixel height, independent of the sign.
      c.font='900 94px Road,sans-serif'
      c.fillStyle='white'
      c.fillText(stat,138,311)
      c.fillStyle=modColors[mod]
      c.fillRect(257,215,231,128)
      c.fillStyle='#17112c'
      c.fillText(modNames[mod],372,311)
    }else{
      c.fillStyle='white'
      c.font='900 66px Road,sans-serif'
      c.fillText(stat,face?323:256,face?271:303)
    }
    if(face){
      c.fillStyle=accent
      c.font='900 48px Road,sans-serif'
      c.fillText(g.value>0?'穿门救出':'等待救援',323,331)
    }
    texture.needsUpdate=true
  }
  return {mesh,update}
}

function gateBody(scene:T.Scene,frame:ReturnType<typeof housing>,faces:HTMLImageElement[]){
  // Mesh.clone shares the solid material. Each frame fades independently
  // while approaching, then goes back into the original opaque pass.
  const solid=frame.material, distant=solid.clone()
  distant.transparent=true
  const tint=new T.Color(),glow=new T.Color()
  const uniforms={tint:{value:tint},glow:{value:glow},impact:{value:0},clock:{value:0},fade:{value:1}}
  function plane(w:number,h:number,fragmentShader:string){
    return new T.Mesh(new T.PlaneGeometry(w,h),new T.ShaderMaterial({
      uniforms,vertexShader,fragmentShader,transparent:true,depthWrite:false
    }))
  }
  const curtain=plane(3.4,3.8,field)
  curtain.position.set(0,1.55,.16)
  curtain.renderOrder=2
  const floor=plane(3.5,4,reflection)
  floor.rotation.x=-Math.PI/2
  floor.position.y=.066
  floor.material.blending=T.AdditiveBlending
  const panel=sign(faces),group=new T.Group()
  group.add(frame,curtain,floor,panel.mesh)
  scene.add(group)
  const point=new T.Vector3()
  function update(g:Gate|undefined,cam:T.PerspectiveCamera,time:number,paired:boolean,rescueTarget=-1,previewFade?:number){
    const fade=previewFade??1
    group.visible=!!g && fade>0
    if(!g||!group.visible)return
    // Draw the entire distant gate before the nearer, transparent pickups.
    group.renderOrder=previewFade===undefined?0:-1
    frame.material=fade<1?distant:solid
    distant.opacity=uniforms.fade.value=panel.mesh.material.opacity=fade
    // Three compares the texture alpha * opacity against alphaTest.
    // Scale both so text edges stay intact even in the first dim frames.
    panel.mesh.material.alphaTest=.3*fade
    // The original single gate's feet are wider than a lane. Narrow only
    // adjacent frames; keep their centres on the two real firing lanes.
    group.scale.x=paired ? .92 : 1
    group.position.set(g.lane*spacing,0,g.z)
    tint.set(g.value>0?0x087aff:0xff163e)
    glow.set(g.value>0?0x39faff:0xff7456)
    uniforms.clock.value=reduced?0:time
    uniforms.impact.value=g.flash
    panel.update(g,rescueTarget)
    point.set(group.position.x,2.1,g.z).project(cam)
    const center=1-T.MathUtils.smoothstep(Math.abs(point.x),.07,.36)
    const lift=center*T.MathUtils.smoothstep(g.z,-22,-5)
    const pulse=reduced?0:g.flash**2
    const y=1.82+.56*lift
    let shift=0, width=1+.06*pulse
    if(paired){
      // In side views the camera can crop the outer edge of the other
      // panel. Keep the inward edge pinned and compress within its frame.
      const side=Math.sign(point.x)
      const x=group.position.x, z=g.z+.2
      const mid=side*point.set(x,y,z).project(cam).x
      const edge=side*point.set(x+side*1.04*group.scale.x*width,y,z).project(cam).x
      const excess=T.MathUtils.clamp((edge-.98)/Math.max(.001,edge-mid),0,.52)
      shift=-side*1.04*width*excess*.5
      width*=1-excess*.5
    }
    panel.mesh.position.set(shift,y,.2)
    panel.mesh.scale.set(width,1-.29*lift+.04*pulse,1)
  }
  return {update,position:group.position}
}

export function createGate(scene:T.Scene){
  const faces=heroes.map(hero=>{
    const img=new Image()
    img.src=asset('/riders/'+hero.id+'-face.webp')
    return img
  })
  const frame=housing()
  const main=gateBody(scene,frame,faces)
  const branch=gateBody(scene,frame.clone(),faces)
  const pop=burst(scene), anchor=new T.Vector3()
  return (r:Run|undefined,cam:T.PerspectiveCamera,dt:number)=>{
    const preview=r&&!r.gate?r.upcomingGates():undefined
    const fork=r?.fork??preview?.fork
    main.update(r?.gate??preview?.gate,cam,r?.time??0,!!fork,preview?.rescueTarget??r?.rescueTarget,preview?.fade)
    branch.update(fork,cam,r?.time??0,true,-1,preview?.fade)
    let start=0
    if(r&&!reduced)for(const e of r.events){
      if(e.type==='gateHit'&&e.flipped){
        start=.52
        anchor.set(e.x,e.y,e.z)
      }
      if(e.type==='gatePass'&&e.collected&&e.value>0){
        start=1
        anchor.copy(main.position)
        if(e.lane!==undefined)anchor.x=e.lane*spacing
      }
    }
    pop(r?dt:1,anchor,start)
  }
}
