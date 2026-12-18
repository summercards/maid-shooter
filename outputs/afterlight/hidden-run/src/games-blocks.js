import * as T from 'three'
import {node,kit,put,pi,h,tw,cos,sin,flight,lighting,atmosphere,smooth,lerp,V} from './games-core.js'
import {randomStream} from './gaussian.js'

import {harbor,frigate,gate} from './games-harbor.js'
const route=[
  [21.33,247,-329,1912,45,-40,146,-1.56,53],
  [21.67,185,-185,1098,29,-27,156,-1.33,55],
  [21.91,116,-48,671,13,-18,181,-.684,58],
  [22.06,58,-6,444,0,2,197,-.423,63],
  [22.19,24,21,318,6,15,190,-.117,68],
  [22.32,11,28,263,-1,17,111,.064,65],
  [22.54,4,39,221,0,21,109,.204,59],
  [23,-5,41,186,5,19,85,.114,52],
  [23.47,-3,28,148,0,15,86,-.054,52],
  [23.72,-1,24,122,0,6,43,-.14,52],
  [24,0,16,104,0,8,35,-.154,51],
  [24.5,-4,8,77,2,9,12,-.073,53],
  [25,-3,7,53,-6,7,-11,.072,55],
  [25.5,3.2,8.74,33,-9,8,-16,.143,54],
  [26,6,7.8,16,-5,9,-17,.19,56],
  [26.5,8.6,6.9,-3,1,10,-29,.22,56],
  [27,8.5,8,-17,5,12,-41,.173,57],
  [27.39,8,10,-30,8,16,-49,-.048,60],
  [27.61,8,12,-37,8,21,-51,-.212,61],
  [27.78,8,16,-45,9,37,-57,-.335,62],
  [27.96,8,34,-53,9,68,-64,-.332,67]
]
function bricks(mirror=false){
  const m=new T.MeshLambertMaterial({color:0xffffff})
  m.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec3 worldPos;\n'+shader.vertexShader.replace('#include <project_vertex>',`
      #include <project_vertex>
      worldPos=(modelMatrix*instanceMatrix*vec4(position,1.)).xyz;`)
    shader.fragmentShader='varying vec3 worldPos;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      ${mirror?'if(worldPos.y>0.)discard;':''}
      vec3 p=floor(worldPos*2.3);
      p.xz+=mod(p.y,2.)*.5;p.xz=floor(p.xz*.64);
      float n=fract(sin(dot(p,vec3(144.67,91.62,37.32)))*5848.77);
      float s=fract(sin(dot(floor(worldPos*9.),vec3(14.67,95.62,47.32)))*5788.77);
      diffuseColor.rgb*=.548+.364*n+.114*s;
    `)
  }
  m.customProgramCacheKey=()=>mirror?'quay-underside':'quay'
  return m
}
export function blockWorld(root){
  const {sun,hemi}=lighting(root,0xeaf5ff,0x8d8697,1.28,0xffefd5,2.65,5,8,4)
  const sky=atmosphere(root,0)
  const rd=randomStream(414)
  const land=node(root),b=kit(land,bricks()),{box,beam,cyl}=b
  const pick=a=>a[Math.floor(rd()*a.length)]
  const stone=0xaeadab,light=0xe6dfc8,gray=0x777c82,dark=0x423e40,red=0xb22b38,brick=0x81362c,gold=0xf7c458,blue=0x4582b7
  const greens=[0x339221,0x367718,0x207132,0x72ad32,0x0c872f,0x1c6324,0x6c8622]
  function tree(x,y,z,s){
    box(0x633c24,x,y+s,z,s*.42,s*2.4,s*.42)
    for(let i=0;i<3;i++)box(pick(greens),x,y+s*(1.3+i*.62),z,s*(1.99-i*.42),s*.85,s*(1.99-i*.42))
  }
  for(let x=-170;x<=170;x+=4)for(let z=-170;z<=206;z+=4){
    const river=16+3*sin(z*.06)
    if(Math.abs(x-3)<river&&z>-82&&z<134)continue
    const cliff=Math.abs(x)<18&&z>=134
    const hill=Math.max(0,Math.abs(x)-61)*.17+Math.max(0,-z-75)*.27
    const y=cliff?-13-5*rd():Math.floor(1+hill+(sin(x*.139+z*.045)+cos(z*.12))*hill*.37+2*rd()+Math.max(0,z-89)*.073)
    if(cliff){box(pick([gray,stone,dark]),x,y-14,z,4,28,4);continue}
    box(pick([0x653f32,gray,0x614334]),x,y-12.5,z,4,25,4)
    box(pick(greens),x,y+.53,z,4,1.08,4)
    if(rd()<.65)tree(x,y+1,z,.73+1.47*rd())
    if(z>162&&rd()<.6)box(gray,x,-21-rd()*12,z,3.9,rd()*19,4)
  }
  for(let i=0;i<310;i++){
    const x=(rd()-.5)*600,z=-124-rd()*176,y=rd()*42+12
    for(let j=0;j<8;j++)box(pick([gray,0x404644,0x395a31]),x,j*y/8,z,45-j*5,y/8,45-j*5)
  }
  // A scalloped, stepped leading shore replaces the flat edge of the map.
  // The arrival path clears the jagged rim and races over a flooded valley.
  const margin=kit(node(root),bricks()),rng=randomStream(7473)
  const chips=[]
  for(let x=-170;x<=170;x+=4){
    const reach=286+20*sin(.086*x)+11*cos(.168*x)+16*rng()
    for(let z=210;z<=reach;z+=4){
      const pathX=(z-223)*.169+5
      const bank=Math.min(1,Math.abs(x-pathX)/27)
      const height=Math.floor(4+bank*(7+4*sin(.104*x)+4*sin(z*.153)+rng()*6))
      const depth=16+Math.floor(rng()*9)+6*sin(x*.041)
      margin.box(0x443531,x,height-depth*.5,z,4,depth,4)
      if(bank<.4+.12*sin(z*.27)){
        margin.box(0x126bc3,x,5,z,4,2.21,4)
      }else{
        margin.box(greens[Math.floor(rng()*7)],x,height+.58,z,4,1.16,4)
        if(rng()<.38){
          margin.box(0x643d2d,x,height+2,z,1,3,1)
          margin.box(0x126522,x,height+4,z,3.82,3.12,3.82)
        }
      }
      if(z>reach-6)margin.box(0x443636,x,height-depth-3,z,3.74,6+rng()*19,3.74)
    }
  }
  for(let i=0;i<28;i++){
    const side=i%2?1:-1,z=366+rng()*721,d=z-318
    const x=31+d*.233+side*(36+rng()*d*.435),y=8-d*.216+(rng()-.5)*d*.6
    const s=1+rng()*3.1,m=node(root,x,y,z),chip=kit(m,bricks())
    for(let j=0;j<11;j++){
      const u=(rng()-.51)*s*4,v=(rng()-.5)*s*6
      chip.box(0x332527,u,-s*rng(),v,s,2.15*s,s)
      chip.box(greens[j%7],u,.49*s,v,s,.64*s,s)
    }
    chip.finish();chips.push(m)
  }
  margin.finish()
  const cloudRoot=node(root),clouds=kit(cloudRoot)
  for(let i=0;i<123;i++){
    const x=(rd()-.5)*680,z=rd()*780-485,y=106+rd()*9
    for(let j=0;j<6;j++)clouds.box(0xe7ecff,x+9*Math.floor(rd()*5),y,z+9*Math.floor(rd()*4),9,1.2,9,0,0,0,.95)
  }
  clouds.finish()
  cloudRoot.traverse(obj=>{
    if(!obj.isMesh)return
    obj.material.transparent=true;obj.material.depthWrite=false
  })
  for(let j=0;j<56;j++){
    const side=j%2?1:-1,x=side*(11+rd()*6),z=91+rd()*64,y=8+rd()*7
    box(pick([stone,gray]),x,y-17,z,3,34,3)
    box(pick(greens),x,y+.42,z,3,1,3)
  }
  for(let i=0;i<36;i++){
    const x=(i-18)*.64,top=x>8?11:0
    box(pick([0x024ba8,0x13458a,0x2358a9]),x,top-19,93+rd(),.659,38,1)
  }
  for(let i=0;i<11;i++){
    const x=(rd()>.5?1:-1)*(29+rd()*96),z=70+rd()*123,y=21+rd()*23
    for(let j=0;j<6;j++)box(j===5?0x448d21:0x69392e,x,y+j,z,2+j*1.75,1,2+j*1.75)
    tree(x,y+6,z,1.4)
    for(let j=0;j<9;j++)box(pick(greens),x+2,y-j*1.74,z,1.2,1.82,1.2)
  }
  function spire(x,y,z,w,l,roof=true){
    box(gray,x,y+l*.5,z,w,l,w)
    for(let j=0;j<4;j++){
      const Y=y+(j+.5)*l*.25
      for(const s of [-1,1]){
        box(stone,x+s*w*.225,Y,z+w*.532,.213,l*.187,.35)
        box(light,x+s*w*.115,Y-l*.012,z+w*.565,.106,l*.151,.187)
        box(light,x+s*w*.519,Y,z+s*w*.24,.264,l*.189,.267)
        for(let m=0;m<4;m++)box(stone,x+s*(.22-m*.057)*w,Y+l*.079+.242*m,z+w*.535,.351,.372,.291)
      }
      box(light,x,Y-l*.081,z+w*.512,w*.637,.217,.547)
    }
    for(const s of [-1,1])for(const u of [-1,1]){
      box(light,x+s*w*.475,y+l*.5,z+u*w*.475,w*.155,l*1.015,w*.155)
      box(stone,x+s*w*.47,y+l,z+u*w*.47,w*.24,w*.46,w*.24)
    }
    for(let i=0;i<4;i++){
      const a=y+(i+.5)*l*.25
      box(dark,x,a,z+w*.5,w*.425,l*.143,.12)
      box(blue,x,a,z+w*.53,w*.25,l*.121,.126)
      box(light,x,a-l*.123,z,w*1.17,.53,w*1.17)
      box(brick,x,a-l*.105,z,w*1.142,.141,w*1.142)
      for(const s of [-1,1])box(dark,x+w*.5*s,a,z,.143,l*.174,w*.43)
    }
    box(light,x,y+l,z,w*1.24,.889,w*1.24)
    if(roof){
      for(let j=0;j<8;j++)box(j===7?gold:red,x,y+l+.75+j*w*.251,z,w*(1.04-j*.125),w*.279,w*(1.04-j*.125))
    }else{
      for(let j=0;j<5;j++)box(gold,x,y+l+.5+j*w*.14,z,w*Math.sqrt(1-j*.198),w*.14,w*Math.sqrt(1-j*.198))
      box(dark,x,y+l+w*.89,z,.17,1.883,.17)
    }
  }
  function portal(x,z,w,y,d=3){
    gate(b,x,z,w,y,d)
    for(const sign of [-1,1]){
      const X=x+sign*(w+1.89)
      box(gray,X,y*.5,z,4.282,y+3,d)
      for(let j=-2;j<=2;j++){
        box(j===0?red:light,X+j*.666,y*.588,z+d*.5,.393,1.19*y,.691)
        box(stone,X+j*.642,y*.57,z-d*.5,.322,1.123*y,.58)
      }
      for(let j=0;j<4;j++){
        box(light,X,y*j*.32,z,4.425,.62,d+1.129)
        box(gray,X,y*j*.32+.622,z,4.262,.396,d+.85)
      }
      for(let j=0;j<5;j++)box(j===4?gold:red,X,y*1.192+.653*j,z,2.8-.54*j,.764,2.8-.54*j)
    }
    for(let j=0;j<32;j++){
      const a=(j+.5)*pi/32
      for(let k=0;k<6;k++){
        const r=w+.64*k
        box([gray,light,stone,gray,red,light][k],x+r*cos(a),y+r*sin(a),z,.706,.103*r,d+(k%2)*.433,0,0,a)
      }
    }
  }
  for(let i=0;i<3;i++){
    portal(8,-35-i*4.4,9,13.4,4.2)
    portal(8,-71-i*4.1,6,12+i*4.4,4)
  }
  for(let i=0;i<13;i++){
    const x=-8-6.6*(i%7),z=-54-14*Math.floor(i/7)
    spire(x,3,z,4+rd()*2.6,18+rd()*24)
  }
  for(let j=0;j<5;j++)for(const side of [-1,1]){
    const x=8+side*(14.3+j*4.1)
    spire(x,3,-54.2-j*2.45,4.12,24+j*4.18,j!==3)
  }
  for(let j=0;j<8;j++){
    const x=-6-j*7
    box(gray,x,10,-43,7,20,5)
    box(light,x-3.22,11,-40,.97,24,1.38)
    box(0x234874,x,11,-40.4,4.5,10,.46)
    box(blue,x,11,-40.12,3.65,9,.4)
    for(let i=0;i<4;i++)box(blue,x,16+i*.72,-40.12,3.65-i*.91,.75,.39)
    for(let i=0;i<4;i++)box(stone,x-.98+i*.658,11,-39.83,.133,10,.28)
  }
  for(let j=0;j<8;j++){
    const z=37-j*13.2
    box(gray,25,8,z,11,16,13.3)
    for(let k=0;k<4;k++)box(k%2?red:light,24.5,k*4+2,z,11.8,.55,j===7?4:13.3)
    spire(21+rd()*2,1,z,4.25,19+rd()*9,false)
    spire(35,3,z,7.8,22+rd()*12,j%3===0)
  }
  for(let j=0;j<5;j++)spire(-26+rd()*4,1,35-j*11,5,9+rd()*8,false)
  box(stone,-18,.25,25,24,1.64,67)
  for(let i=0;i<25;i++){
    const x=-13-rd()*6,z=i*2.5-5,w=3+rd()*2,l=2.5+rd()*4
    box(light,x,1+l*.5,z,w,l,3.93)
    for(let k=0;k<4;k++)box(brick,x,1.1+l+k*.472,z,w+1.3-k*1.25,.52,4.6)
    for(let j=0;j<4;j++)box(dark,x+w*.5,2.41,z-1.266+j*.849,.18,1.24,.462)
  }
  for(let i=0;i<164;i++){
    const x=-7.5-rd()*4,z=rd()*61-4
    box(pick([red,blue,0x318532,gold,stone]),x,1.61,z,.412,.89,.475)
    box(0xe2b077,x,2.147,z,.415,.394,.39)
    box(i%2?0x4c2814:0xfab944,x,2.353,z,.451,.164,.422)
    for(let s of [-1,1]){
      box(0x422326,x+.216,2.175,z+.112*s,.02,.052,.055)
      box(0xd2a466,x+.069,1.716,z+.307*s,.142,.458,.122)
    }
  }
  for(let j=0;j<7;j++)box(0x935937,-4,.381,4+j*8,6,.715,2)
  harbor(b)
  frigate(b,-2.75,21,.914);frigate(b,-1.7,4,.84);frigate(b,13,28,.81)
  b.finish()
  const sign=node(root,0,15.13,120),title=kit(sign)
  title.box(0x22211f,0,.213,0,22.45,3.18,2)
  title.box(0x32211f,0,-3.06,0,16.41,3.882,2)
  title.text('MINECRAFT',0,.32,1.116,2.701,0xece7e1,.81,.364,.06)
  title.text('WORLD',0,-3.14,1.066,3.56,0xe2b36e,.89,.34,.137)
  for(let i=0;i<7;i++)title.box(0x159949,0,1.92+.33*i,0,9-i*1.172,.357,3)
  title.box(0x14eded,0,5,0,.71,3,1)
  title.box(0x15cddd,0,4.6,0,2.9,.573,1.071)
  title.finish()
  put(root,new T.BoxGeometry(110,1,271),new T.MeshBasicMaterial({color:0x063469}),0,-23,5)
  // Reflect the actual instanced port, including its masts, towers and arches, under the wave surface.
  const reflection=land.clone(true)
  const reflected=bricks(true)
  reflection.traverse(m=>{if(m.isInstancedMesh)m.material=reflected})
  reflection.scale.y=-1
  root.add(reflection)
  const sea=put(root,new T.BoxGeometry(47,.22,196,136,1,426),new T.MeshPhongMaterial({
    color:0x0a5992,emissive:0x001628,shininess:37,specular:0xbfe7fc,transparent:true,opacity:.667,depthWrite:false
  }),3,-.06,-5)
  const clock={value:0}
  sea.material.onBeforeCompile=shader=>{
    shader.uniforms.riverTime=clock
    shader.fragmentShader='uniform float riverTime;varying vec3 quay;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      float q=sin(quay.x*4.45+quay.z*.64+riverTime)+.45*cos(quay.x*6.528-quay.z*2.31-riverTime);
      float phase=sin(quay.z*8.1+q*1.747+quay.x*2.58+riverTime*2.71);
      float wave=cos(quay.z*13.71+q*2.411-quay.x*1.49-riverTime*3.43);
      float crest=pow(max(0.,phase*.45+wave*.55),9.);
      diffuseColor.rgb+=vec3(.17,.338,.577)*crest;
      diffuseColor.rgb*=.858+.164*phase+.244*wave;
      diffuseColor.a-=.079*wave;
    `)
    shader.vertexShader='uniform float riverTime;varying vec3 quay;\n'+shader.vertexShader.replace('#include <beginnormal_vertex>',`
      #include <beginnormal_vertex>
      quay=position;
      objectNormal.x+=sin(position.x*4.7+position.z*1.42+riverTime*3.)*.108;
      objectNormal.z+=sin(position.x*3.847+position.z*8.45+riverTime*3.27)*.215;
    `)
  }
  return (camera,t,yaw,pitch,scene)=>{
    flight(camera,route,t,yaw,pitch)
    const day=smooth(t,22.027,22.36),exit=smooth(t,27.46,27.847)
    const skyDay=day*(1-exit)
    sky(camera,t,skyDay)
    cloudRoot.children[0].material.opacity=smooth(t,21.98,22.28)*(1-exit)
    chips.forEach((chip,i)=>{
      chip.rotation.set(i*.29+t*.4,i*.72,(t-22)*.7+i*.31)
      chip.visible=t<22.27
    })
    sun.intensity=lerp(.9,2.65,day)*(1-.63*exit)
    hemi.intensity=lerp(.45,1.28,smooth(t,21.8,22.19))*(1-.53*exit)
    scene.fog=new T.FogExp2(0x9dbed8,.00188*skyDay)
    reflection.visible=t>22.249
    clock.value=t
  }
}
