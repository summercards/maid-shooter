// A layered dialogue puppet. Authoring coordinates are in pixels in the
// supplied left portrait. All the pieces share a continuously moving rig.
import * as T from 'three'
import atlas from './amberParts.json'
import { asset } from './resource'

type Name=keyof typeof atlas.parts
const smooth=T.MathUtils.smoothstep
const clamp=T.MathUtils.clamp
const {sin,cos,exp}=Math
const bell=(v:number)=>exp(-v*v)
const headParts=new Set<Name>(['face','eyeL','eyeR','blinkL','blinkR','lip','voice',
  'goggles','clip','fringe','nape','backHair','earring'])
// Analytic impulse response of a damped spring. Time is in seconds so a
// dropped frame never accelerates the rig or changes the overshoot.
function spring(t:number,hz:number,decay:number) {
  return t<=0 ? 0 : exp(-decay*t)*sin(2*Math.PI*hz*t)
}

// The impulse starts during the slide, crosses zero at braking and
// overshoots after the rib cage has stopped. Separate delays for the tips.
function follow(t:number,hz:number,decay:number) {
  return smooth(t,-.178,0)*sin(t*2*Math.PI*hz)*exp(-Math.max(0,t)*decay)
}

// Trace the underside of the shirt front in the original portrait, just
// below its ink line. Each column has two copies of the seam, with identical
// UVs at rest. Draw the ribs first so the front can move over the shirt band.
const crease=[
  [268,399],[340,399],[351,410],[365,421],[381,427],[404,433],[430,432],
  [461,429],[483,430],[501,435],[517,442],[533,452],[544,460],[549,462],[601,462],
]
const shoulder=[
  [268,295],[355,295],[391,298],[414,307],[437,314],[465,316],[485,315],
  [499,319],[511,324],[524,328],[534,332],[540,332],[601,332],
]
function sampleCurve(line:number[][],x:number) {
  for(let i=1;i<line.length;i++){
    const [right,y]=line[i]
    if(x<=right){
      const [left,start]=line[i-1]
      return start+(y-start)*(x-left)/(right-left)
    }
  }
  return line[line.length-1][1]
}
function shirtMesh() {
  const {w,h,x,y}=atlas.parts.torso
  const cols=Math.ceil(w/4),top=13,front=32,back=30
  const geom=new T.PlaneGeometry(w,h,cols,top+1+front+1+back)
  const index=geom.index!.array
  const topEnd=top*cols*6,frontEnd=(top+1+front)*cols*6
  // Discard the two strips joining adjacent panels. The shoulder and
  // bottom rib panel must render first for the front to overlap them.
  geom.setIndex([...index.slice(0,topEnd),...index.slice(frontEnd+cols*6),
    ...index.slice(topEnd+cols*6,frontEnd)])
  const pos=geom.getAttribute('position')
  const points=[]
  for(let i=0;i<pos.count;i++){
    const px=x+w/2+pos.getX(i)
    const row=Math.floor(i/(cols+1))
    const a=sampleCurve(shoulder,px),b=sampleCurve(crease,px)
    const start=top+1,end=start+front
    const py=row<start ? y+(a-y)*row/top : row<=end ?
      a+(b-a)*(row-start)/front : b+(y+h-b)*(row-end-1)/back
    pos.setY(i,y+h/2-py)
    const edge=smooth(py,b-67,b-2)
    const side=smooth(px,426,552)
    const active=row>=start&&row<=end
    const anchor=smooth(px,327,390)
    const free=.69*smooth(px,481,545)
    const soft=active?anchor*(free+(1-free)*smooth(py,a,a+83)):0
    const lateral=smooth(py,a,a+48)
    const upper=row===top?free:0,lower=row===end+1?anchor:0
    points.push({side,edge,soft,lateral,upper,lower})
  }
  return {geom,points}
}

// CPU linear blend skinning in portrait coordinates. The lower bones are
// children of their respective upper bones, with independent follow-through.
function chestRig(){
  const ribs=new T.Bone()
  ribs.name='RibCage'
  ribs.position.set(430,320,0)
  function joint(parent:T.Bone,name:string,x:number,y:number){
    const bone=new T.Bone()
    bone.name=name
    bone.position.set(x,y,0)
    parent.add(bone)
    return bone
  }
  const near=joint(ribs,'BustNear',-27,45)
  const far=joint(ribs,'BustFar',102,62)
  const nearEdge=joint(near,'BustNearLower',7,64)
  const farEdge=joint(far,'BustFarLower',13,72)
  ribs.updateMatrixWorld()
  const bones=[near,far,nearEdge,farEdge]
  const bind=bones.map(b=>new T.Vector3().setFromMatrixPosition(b.matrixWorld))
  const offset=bind.map(()=>new T.Vector3())
  return function pose(s:ReturnType<typeof signals>){
    ribs.position.y=320+s.lift
    near.position.set(-27+s.sway,45+s.cloth,0)
    far.position.set(102+s.sway*.72,62+s.far,0)
    nearEdge.position.set(7-s.sway,64+s.lower-s.cloth,0)
    farEdge.position.set(13-s.sway*.72,72+s.farLower-s.far,0)
    ribs.updateMatrixWorld()
    // Apply the common rib lift once, faded out towards the belt.
    for(let i=0;i<bones.length;i++){
      offset[i].setFromMatrixPosition(bones[i].matrixWorld).sub(bind[i])
      offset[i].y-=s.lift
    }
    return offset
  }
}

function signals(t:number,beat:number,syllables:number) {
  const accent=[1,.91,1.08][beat]
  const entry=t*(beat===0?1:1.14)
  const slide=Math.pow(1-smooth(entry,0,.36),1.35)
  const arrive=spring(entry-.19,1.95,5.2)*(1-smooth(entry,.32,.58))
  const land=spring(entry-.265,2.2,5.8)
  const inhale=1.86*t+.37*beat
  const breathe=sin(inhale)+.11*sin(2*inhale-.6)
  const nod=bell((t-1.08)/.17)-.52*bell((t-1.33)/.23)
  const beatEnd=clamp(.47+syllables*.135,2.2,3.7)
  const emphasis=beat===1 ? bell((t-1.87)/.26) : bell((t-2.21)/.32)
  const talk=smooth(t,.29,.43)*(1-smooth(t,beatEnd-.25,beatEnd))
  const syllable=sin(27*t+beat+1.16*sin(4.8*t))
  const mouth=talk*(1-.97*bell((t-1.53)/.113))*clamp(.46+.43*syllable+.24*sin(12*t+.9),0,1)
  const blinkTime=(t+[.0,.38,-.23][beat])%5.7
  const shut=(at:number)=>smooth(blinkTime,at-.098,at)*(1-smooth(blinkTime,at+.031,at+.151))
  const blink=Math.max(shut(1.72),shut(4.79))
  const stop=entry-.248
  const inhaleLag=-2.18*sin(inhale-.66)
  const slow=1-smooth(entry,1.16,1.86)
  const bounce=(delay:number,hz:number)=>accent*slow*follow(stop-delay,hz,2.55)
  // The folded fabric has less travel against the chest than the free contour.
  const rim=(delay:number,hz:number)=>{
    const swing=bounce(delay,hz)
    return swing*(1-.37*smooth(swing,0,.7))
  }
  const hair=(delay:number)=>accent*slow*follow(stop-delay,1.56,2.53)
  const drift=2.15*sin(inhale-.86)+1.4*sin(3.25*t)+4.2*nod
  return {
    x:-365*slide+31*arrive+3*sin(t*1.26),
    y:131*slide-33*arrive+1.2*breathe,
    lean:-.132*slide+.044*arrive+.007*sin(1.32*t+.6),
    lift:-3.5*breathe+2.1*nod-3.6*emphasis,
    roll:.014*sin(t*1.46-.9)+.028*nod-.027*emphasis+.066*spring(entry-.21,1.5,4.8),
    bob:4.1*nod-4.6*emphasis-3.2*sin(inhale-.28)-11*arrive+3*land,
    locks:62*hair(.018)+drift,
    leftLocks:54*hair(-.014)+drift,
    ends:-29*hair(.062)-1.75*sin(inhale-.92)+.9*sin(t*3.6-.6),
    jewel:accent*.59*spring(entry-.245,2.3,2.7)+.09*sin(t*3.5-.3)+.105*nod,
    cloth:-44*bounce(0,1.88)+inhaleLag,
    far:-47*bounce(.024,1.82)+inhaleLag*1.04,
    lower:-30*rim(.033,1.85)-1.92*sin(inhale-.79),
    farLower:-42*bounce(.058,1.8)-2.12*sin(inhale-.81),
    sway:12*bounce(.013,1.74)+.92*sin(inhale-.55),
    blink,mouth,
    grip:.009*sin(inhale-.67)+.026*land-.015*emphasis,
  }
}

function makePuppet(image:HTMLImageElement) {
  const canvas=document.createElement('canvas')
  canvas.className='amber-live'
  canvas.setAttribute('aria-hidden','true')
  const context=canvas.getContext('webgl2',{alpha:true,antialias:false,premultipliedAlpha:true,depth:false})
  if(!context)return
  const renderer=new T.WebGLRenderer({canvas,context,alpha:true})
  renderer.setClearColor(0,0)
  const camera=new T.OrthographicCamera(0,800,0,1000,.1,50)
  camera.position.z=5
  const scene=new T.Scene()
  const map=new T.Texture(image)
  // Blend the painted sRGB colours with *premultiplied* alpha before
  // bilinear sampling. Otherwise transparent black at the edge of a lip
  // or eyelid tile creates a dark contour over the underlying skin.
  map.premultiplyAlpha=true
  map.generateMipmaps=false
  map.minFilter=T.LinearFilter
  map.needsUpdate=true
  const pose=chestRig()
  const shirt=shirtMesh()
  const meshes=(Object.keys(atlas.parts) as Name[]).map((name,i)=>{
    const {x,y,w,h,u,v}=atlas.parts[name]
    const spacing=name==='backHair'?5:headParts.has(name)?9:21
    const geom=name==='torso'?shirt.geom:new T.PlaneGeometry(w,h,Math.ceil(w/spacing),Math.ceil(h/spacing))
    const pos=geom.getAttribute('position') as T.BufferAttribute
    pos.setUsage(T.DynamicDrawUsage)
    const uv=geom.getAttribute('uv')
    const points=[]
    for(let j=0;j<pos.count;j++){
      const dx=pos.getX(j)+w/2, dy=h/2-pos.getY(j)
      const px=x+dx,py=y+dy
      uv.setXY(j,(u+dx*atlas.scale)/atlas.width,1-(v+dy*atlas.scale)/atlas.height)
      const lift=1-smooth(py,289,636)
      const torso=name==='torso'?shirt.points[j]:null
      const tip=smooth(py,118,243)
      const outer=smooth(Math.abs(px-349),39,128)
      points.push({px,py,lift,torso,tip,outer})
    }
    const material=new T.ShaderMaterial({
      transparent:true,depthTest:false,depthWrite:false,side:T.DoubleSide,
      toneMapped:false,premultipliedAlpha:true,
      uniforms:{paint:{value:map},fade:{value:1}},
      vertexShader:`varying vec2 sampleUV;
        void main(){
          sampleUV=uv;
          gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
        }`,
      fragmentShader:`varying vec2 sampleUV;
        uniform sampler2D paint;
        uniform float fade;
        void main(){gl_FragColor=texture2D(paint,sampleUV)*fade;}`,
    })
    material.forceSinglePass=true
    const mesh=new T.Mesh(geom,material)
    mesh.renderOrder=i
    mesh.frustumCulled=false
    scene.add(mesh)
    return {name,mesh,points,pos,head:headParts.has(name)}
  })
  function draw(t:number,beat:number,syllables:number){
    const s=signals(t,beat,syllables)
    const [near,far,nearEdge,farEdge]=pose(s)
    const c=cos(s.lean),d=sin(s.lean),a=cos(s.roll),b=sin(s.roll)
    const g=cos(s.grip),k=sin(s.grip)
    for(const {name,mesh,points,pos,head} of meshes){
      const eyelid=name==='blinkL'||name==='blinkR'
      const eye=name==='eyeL'||name==='eyeR'
      const shut=smooth(s.blink,.33,.87)
      const opening=smooth(s.mouth,.09,.39)
      const opacity=eye?1-shut:eyelid?shut:name==='voice'?opening:name==='lip'?1-opening:1
      mesh.material.uniforms.fade.value=opacity
      mesh.visible=opacity>.003
      if(!mesh.visible)continue
      for(let j=0;j<points.length;j++){
        const {px,py,lift,torso,tip,outer}=points[j]
        let x=px,y=py
        if(head){
          if(name==='backHair'||name==='fringe'){
            // Pin the hairline at the glasses, cheek and ear. Only the
            // loose sides and ends are free to swing across the neck.
            const free=tip*(.1+.9*outer)
            const right=smooth(px,315,393)
            const swing=s.leftLocks+(s.locks-s.leftLocks)*right
            x+=free*swing
            y+=free*(s.ends+outer*swing*.22*(2*right-1))
          }else if(name==='earring'){
            x-=(py-165)*sin(s.jewel)
            y-=(py-165)*(1-cos(s.jewel))
          }else if(eye){
            const line=name==='eyeL'?170-(px-299)*.4:131-(px-363)*.34
            y-=(py-line)*s.blink*.78
          }else if(name==='voice'){
            y=190+(py-190)*(.17+.86*s.mouth)
            x=341+(px-341)*(.76+.24*s.mouth)
          }else if(name==='face'){
            y+=smooth(py,178,223)*(1-smooth(Math.abs(px-348),14,64))*s.mouth*1.9
          }
          const rx=x-388,ry=y-231
          x=388+a*rx-b*ry
          y=231+b*rx+a*ry+s.lift+s.bob
        }else if(name==='torso'||name==='neck'){
          y+=lift*s.lift
          if(torso){
            const {side,edge,soft,lateral,upper,lower}=torso
            const chestY=(1-side)*near.y+side*far.y
            const edgeY=(1-side)*nearEdge.y+side*farEdge.y
            if(soft){
              const core=soft*(1-edge),rim=soft*edge
              x+=core*lateral*((1-side)*near.x+side*far.x)+rim*((1-side)*nearEdge.x+side*farEdge.x)
              y+=core*chestY+rim*edgeY
            }else{
              // Unfold only the tucked seam while it is exposed.
              y+=upper*Math.max(0,chestY)+lower*Math.min(0,edgeY)
            }
          }
          if(py<266)y+=s.bob*(1-smooth(py,176,264))
        }else if(name==='rifle'){
          x=293+(px-293)*g-(py-271)*k
          y=271+(px-293)*k+(py-271)*g+s.lift*.83
        }
        // The root rotates around the belt rather than scaling the whole sprite.
        pos.setXYZ(j,400+s.x+c*(x-380)-d*(y-630),661+s.y+d*(x-380)+c*(y-630),0)
      }
      pos.needsUpdate=true
    }
    renderer.render(scene,camera)
  }
  return {canvas,draw,resize(w:number){
    const width=Math.round(clamp(w*clamp(devicePixelRatio,1.25,2),520,1200))
    if(canvas.width!==width)renderer.setSize(width,Math.round(width*1.25),false)
  }}
}

let puppet:ReturnType<typeof makePuppet>
let image:HTMLImageElement|undefined
let current:HTMLElement|null=null
let elapsed=0,beat=0,words=0

export function prepareDialogue(){
  if(image)return
  image=new Image()
  image.src=asset('/riders/amber-talk.webp')
  void image.decode().catch(()=>{image=undefined})
}

export function mountDialogue(screen:HTMLElement,line:number,reduced:boolean){
  current=screen.querySelector<HTMLElement>('.amber-portrait')
  if(!current||reduced){current=null;return}
  prepareDialogue()
  elapsed=0
  beat=Math.min(2,Math.floor(line/2))
  words=screen.querySelector('.line')?.textContent?.length??19
  frameDialogue(0,true)
}

export function frameDialogue(dt:number,resize:boolean){
  if(!current||!image?.naturalWidth)return
  if(!puppet){
    puppet=makePuppet(image)
    if(!puppet){current=null;return}
  }
  const fresh=puppet.canvas.parentElement!==current
  if(fresh){
    current.append(puppet.canvas)
    current.classList.add('ready')
  }
  if(resize||fresh)puppet.resize(current.clientWidth)
  elapsed+=dt
  puppet.draw(elapsed,beat,words)
}
