import * as T from 'three'
import {batch,curve,node} from './hidden-wizard.js'
import {SplatBuilder,randomStream} from './gaussian.js'

const V=(...a)=>new T.Vector3(...a)
const {PI,sin,cos,abs,sqrt,exp,max,min,pow}=Math,TAU=2*PI
const {smoothstep:ss,lerp:L}=T.MathUtils
const metal=(r,m=0)=>new T.MeshStandardMaterial({vertexColors:true,roughness:r,metalness:m,side:T.DoubleSide})
const emissive=(a)=>new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide,transparent:true,blending:T.AdditiveBlending,opacity:a,depthWrite:false})

function wearer(g,rnd){
 const skin=metal(.85),tissue=batch(g,skin,'Facial planes'),hair=batch(g,metal(.54),'Hair fibres'),lips=batch(g,skin,'Lips and nostrils')
 skin.onBeforeCompile=shader=>{
   shader.vertexShader='varying vec3 worldSkin;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nworldSkin=position;')
   shader.fragmentShader='varying vec3 worldSkin;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec2 pore=worldSkin.xy*3750.;
      vec3 seed=fract(floor(pore).xyx*vec3(.127,.311,.245));seed+=dot(seed,seed.yzx+33.1);
      float grain=fract((seed.x+seed.y)*seed.z);
      float micro=length(fract(pore)-.5);
      diffuseColor.rgb*=mix(1.,.74+.37*grain,1.-smoothstep(.15,.45,micro));
      float blotch=sin(worldSkin.x*691.+2.*cos(worldSkin.y*432.))*cos(worldSkin.y*642.+cos(worldSkin.x*331.));
      diffuseColor.rgb+=diffuseColor.rgb*vec3(.072,.044,.026)*blotch;
   `)
 }
 const shape=[[-117,4,27,-22],[-111,25,37,-25],[-98,42,46,-32],[-74,56,51,-36],[-33,69,56,-40],[10,71,57,-43],[50,67,61,-47],[89,36,32,-52],[103,6,8,-51]]
 function z(x,y){
   const [w,r,d]=curve(shape,y),a=abs(x)
   const F=(u,v,s,t)=>exp(-(((a-u)/s)**2+((v-y)/t)**2))
   return d+r*sqrt(max(.001,1-(x/w)**2))+15*F(0,-16,9,25)+13*F(0,-34,9,9)+9.4*F(10,-37,6,5.4)-4.4*F(31,1,21,10)+3.3*F(33,13,23,7)+5.3*F(43,-16,27,20)-3.4*F(39,-53,12,16)+2.4*F(8,-54,20,11)+2*F(0,-92,14,9)+1.1*F(3,-45,3.1,5)
 }
 tissue.patch(178,152,(u,t)=>{
   const y=L(-117,101,t),x=sin((u-.5)*PI)*curve(shape,y)[0],a=abs(x)
   const F=(u,v,s,t)=>exp(-(((a-u)/s)**2+((v-y)/t)**2))
   const occl=(1-.55*F(31,1,21,10)-.31*F(31,-9,16,6)-.73*F(9,-40,8,2.7)-.36*F(10,-58,24,5)-.32*F(4,-69,17,4))
   const k=(.544+.027*sin(x*7.04)+.085*rnd())*occl*(1-.65*ss(y,32,61))*(1-.49*ss(a,43,68))
   return [x*.001,y*.001,z(x,y)*.001,0xe1a786,k]
 })
 tissue.oval(0,0,-.06,.069,.1,.052,0x8d5744)
 tissue.oval(0,-.116,-.054,.046,.069,.043,0x7d503a)
 const eyeM=metal(.19),eye=node(g,'Gaze'),sclera=batch(eye,eyeM,'Corneas'),glints=batch(eye,emissive(.7),'Optical glints')
 lips.strand(t=>{const x=t*44-22,y=-58-.8*cos(x*.18);return V(x,y,z(x,y)+.8).multiplyScalar(.001)},t=>.00144*sin(PI*t),0x180807,.83,32,7)
 for(const s of [-1,1]){
   tissue.oval(s*.069,-.023,-.052,.012,.027,.017,0x904236)
   tissue.oval(s*.071,-.022,-.042,.009,.021,.009,0x731720)
   lips.oval(s*.0088,-.0384,z(s*8.8,-38.4)*.00109,.00279,.00113,.0025,0x491d12,.51)
   for(const k of [-1,1])lips.strand(t=>{
      const x=t*21*s,y=-58+k*(1-t)*3.36+(k===1?1.13*sin(t*5):-.6)
      return V(x,y,z(x,y)+1.6*(1-t)).multiplyScalar(.001)
   },t=>.00291*(1-t*t),k===1?0xab6656:0xb77965,.36,24,9)
   function corners(u,t){
     const q=2*u-1,x=s*(31.6+15.42*q),f=pow(max(0,1-q*q),.72)
     const y=(t*9.54-4.38)*f+q*1.32
     return V(x,y,z(x,y)+1.06+2.97*f*sin(PI*t))
   }
   sclera.patch(101,43,(u,t)=>{
      const p=corners(u,t),x=p.x-s*30.36,y=p.y-.51,r=Math.hypot(x,y)
      const k=r<2.71?0x100d0c:r<5.81?0x604e42:r<6.41?0x231b18:0xd7b19c
      const fibre=.91+.26*cos(Math.atan2(y,x)*47+sin(r*.51))+.13*rnd()
      return [...p.multiplyScalar(.001).toArray(),k,(1-.836*t**3)*(r>6.41?.81:fibre)]
   },s<0)
   for(const j of [-1,1]){
     const edge=t=>corners(t,j>0?1:0).multiplyScalar(.001)
     tissue.strand(t=>edge(t).add(V(0,(j===1?.00113:.00084)*j,.00022)),t=>(j===1?.00158:.00104)*sin(PI*t)+.00034,0xb36d55,t=>.63-.11*t,43,7)
     hair.strand(t=>edge(t).add(V(0,.00012,.001)),t=>.00005+(j===1?.00056:.00001)*sin(PI*t),0x472c21,.61,40,5)
   }
   for(let i=0;i<30;i++){
     const q=i/31
     hair.strand(t=>corners(q,1).multiplyScalar(.001).add(V(s*t*.001,t*t*.00194,t*.0034)),t=>.000134*(1-.93*t),0x301b17,.75,4,3)
   }
   for(let i=0;i<100;i++){
     const x0=10+rnd()*33,y0=13.3+3.4*sin(.09*(x0-16))+rnd()*4
     hair.strand(t=>{const x=s*(x0+8*t),y=y0+.74*sin(PI*t);return V(x,y,z(x,y)+.74).multiplyScalar(.001)},t=>.00031*(1-t),0x634330,.57,6,3)
   }
   for(const [dx,dy,r,c,a] of [[-3.1,1.84,.83,0xfff5d6,1.5],[-.65,2.22,.45,0xbfdfff,1.3],[1.57,-1.62,.38,0xaffffc,.67]]){
     const p=corners(.5+s*(dx-s*1.24)/30.84,.5+dy/10)
     glints.oval(p.x*.001,p.y*.001,p.z*.001+.00047,r*.001,r*.00075,.0005,c,a)
   }
 }
 hair.oval(0,.047,-.056,.079,.068,.084,0x271614,1,42,21)
 for(let j=0;j<612;j++){
   const x=-.055+rnd()*.116,y=.071+rnd()*.04,a=rnd()*TAU,h=.021+rnd()*.028
   const q=(t)=>V(x-.019*t+.006*sin(t*3.7+a),y-.036*t*t+.0022*cos(a+5*t),h-.013*t*t-.018*(x/.068)**2)
   hair.strand(q,t=>(j<136?.00382:.00053)*(1-t*t),j%3===0?0x5a3425:0x40241d,.31+.25*rnd(),9,4)
 }
 const suit=batch(g,metal(.6,.16),'Collar')
 suit.oval(0,-.261,-.074,.236,.121,.109,0x242a29,1,38,25)
 for(let j=0;j<5;j++)suit.strand(t=>V(sin(t*TAU)*(.074+j*.0011),-.14-.03*cos(t*TAU)-j*.005,-.055+cos(t*TAU)*.095),.009,0x253039,1,62,9)
 for(const part of [suit,hair,tissue,lips,sclera,glints])part.bake()
 return t=>{eye.scale.y=1-.967*exp(-(((t-108.62)/.069)**2));eye.position.x=.0007*sin((t-106)*3)}
}

function optic(g){
 const trim=batch(g,metal(.28,.44),'Magnesium surround'),rubber=batch(g,metal(.64),'Face gasket')
 const glassMat=new T.MeshPhysicalMaterial({transparent:true,depthWrite:false,opacity:.672,color:0x1f1822,roughness:.34,metalness:.13,clearcoat:.21,side:T.DoubleSide})
 const glass=batch(g,glassMat,'Curved filter')
 const z=(x,y)=>.059-x*x*2.84-y*y*2.2
 function edge(u,a){
   const t=(4*u)%4,i=Math.floor(t),f=t-i,q=(f-.5)*PI
   if(i===0)return [.055+a*cos(q),a*sin(q)]
   if(i===1)return [.055-.11*f,a]
   if(i===2)return [-.055-a*cos(q),-a*sin(q)]
   return [-.055+.11*f,-a]
 }
 const rings=[[.0226,-.003],[.0234,.00047],[.024,.001], [.026,.0013],[.028,-.00047],[.0295,-.003],[.0302,-.0054],[.0303,-.012],[.0304,-.014],[.0302,-.016],[.03,-.027],[.029,-.034],[.028,-.037],[.025,-.04],[.020,-.041]]
 trim.patch(144,rings.length-1,(u,t,i,j)=>{
   const [a,d]=rings[j],[x,y]=edge(u,a)
   return [x,y,z(x,y)+d,j===0?0x131216:j<=5?0xe3f2e8:j===8?0x24262a:j===10?0x554d49:0x505f60]
 },true)
 rubber.patch(112,15,(u,t)=>{
    const [x,y]=edge(u,.0264+.005*sin(t*PI))
    return [x,y,z(x,y)-.036-t*(.011+.014*ss(abs(x),.029,.061))+.013*exp(-((x/.013)**2)),0x140f11]
 },true)
 glass.patch(154,28,(u,t)=>{const [x,y]=edge(u,.0236);return [x*t,y*t,z(x*t,y*t),0xffffff]},true)
 for(const side of [-1,1]){
   rubber.oval(side*.071,0,-.026,.016,.029,.024,0x0e0b0e,.06);rubber.oval(side*.072,0,-.044,.006,.018,.075,0x1d191c)
   for(let i=0;i<3;i++)trim.oval(side*.082,0,.021-.004*i,.004,.013,.0028,0x93999b,.65)
   for(let j=0;j<22;j++)rubber.oval(side*(.006+.00215*j),.03,z(side*(.006+.00215*j),.03)-.013,.0007,.0004,.0034,0x140f11,.9,9,5)
 }
 trim.bake();rubber.bake()
 const lens=glass.bake();lens.renderOrder=1;glassMat.side=T.DoubleSide
 const lines=batch(g,emissive(.39),'Lens readout')
 function stroke(x,y,w,h,c,k=.83){
   lines.patch(12,1,(u,t)=>{
      const a=x+w*u,b=y+h*t
      return [a,b,z(a,b)+.0006,c,k]
   })
 }
 for(const side of [-1,1]){
    stroke(.015*side,.015,.012*side,.0002,0x1eb4ff)
    stroke(.017*side,.0158,.007*side,.0004,0x4ad5ff)
    stroke(.031*side,.017,.005*side,.00081,0xff9950)
    stroke(.018*side,-.019,.010*side,.00032,0x49bbff)
    for(let i=0;i<13;i++)stroke((.028+i*.0012)*side,-.019,.00046,.00031+i*.000012,0xffad62)
    for(let i=0;i<5;i++)stroke((.045+i*.002)*side,-.016+i*.0011,.00075,.00062,0xcec9d5,.58)
 }
 const letters=['111101111100100','010101111101101','110101110101101','111001010100111','111010010010111','101101101101010','010101111101101','100100100100111']
 letters.forEach((bits,j)=>[...bits].forEach((a,i)=>{if(a==='1')stroke(.0143-(j*4+i%3)*.00087,.0189-Math.floor(i/3)*.00073,.0009,.00072,0xffac74,.7)}))
 const dots=lines.bake();dots.renderOrder=2
 const reflected=node(g,'Reflected raised hand'),ghost=emissive(.076),hand=batch(reflected,ghost,'Award reflection')
 hand.oval(-.008,-.007,0,.0057,.0041,.001,0xd8b59b)
 hand.strand(t=>V(-.024+.014*t,-.019+.013*t,0),t=>.00276-.00067*t,0xbe9e97,1,9,5)
 for(let j=0;j<4;j++)hand.strand(t=>V(-.009+.0067*t+.0013*j,-.005-.0012*j+.0036*sin(t*PI),.002),.00078,0xffd4bb,.84,12,5)
 hand.strand(t=>V(-.003+t*.014,.001-t*.004,.001),.00034,0xffcf99,2)
 hand.strand(t=>V(.011+.0018*cos(t*TAU),-.003+.0018*sin(t*TAU),.001),.00027,0xffe4ac,2,20,4)
 const mirror=hand.bake();mirror.renderOrder=2
 return t=>{reflected.position.set(.0015*cos(t*3),-.003+.008*ss(t,105.7,106.8),.0606);reflected.rotation.z=-.07+.14*sin(t*2.4);ghost.opacity=.001+.024*ss(t,105.78,106.49)}
}

export function makePortrait(){
 const scene=new T.Scene(),head=node(scene,'Waking world'),helmet=node(head,'Visor',0,.008,0)
 const rnd=randomStream(3866),real=node(head,"Natural proportions"),face=wearer(real,rnd),display=optic(helmet)
 real.scale.set(1.103,1.052,1.026);real.position.z=.004;const warm=new T.DirectionalLight(0xffedcc,1.16),rim=new T.DirectionalLight(0xc8ddff,2.71)
 warm.position.set(-.51,.41,.19);rim.position.set(.21,.23,-.46)
 scene.add(warm,rim,new T.HemisphereLight(0xc2def4,0xb29c93,.29))
 scene.background=new T.Color(0x1f2128)
 const back=new SplatBuilder(),flare=new SplatBuilder()
 for(let i=0;i<380;i++)back.add(-.52+rnd()*.42,rnd()*.31-.096,-.4,.054,.044,.033,[0,0,.015],.326,.217,.115,rnd()*.055)
 for(let i=0;i<38;i++)back.add(-.47+rnd()*.69,-.141+rnd()*.03,-.32,.041,.012,.025,[0,0,.05],.65,.64,.56,.117)
 for(let i=0;i<14;i++)back.add(.206+rnd()*.008,-.094+rnd()*.006,-.29,.018,.021,.013,[0,0,.08],1.22,1.07,.78,.16)
 for(let i=0;i<11;i++)back.add(.132,-.079,-.085,.013,.013,.016,[0,0,.08],.64,.68,.79,.16)
 flare.add(.056,-.057,.084,.119,.066,.05,[0,0,.08],.325,.36,.366,.26)
 flare.add(.072,-.058,.084,.037,.034,.019,[0,0,.08],1.16,1.14,1.05,.38)
 flare.add(.076,-.058,.084,.009,.009,.008,[0,0,.08],4.01,3.58,3.23,.94)
 flare.add(0,-.058,.084,.155,.004,.01,[0,0,.08],.32,.21,.467,.28)
 for(let i=0;i<160;i++){
   const q=rnd(),x=-.41+rnd()*.32
   back.add(x,-.032+.21*q,-.225,.005+rnd()*.008,.017,.007,[0,0,-.24],.124,.068,.031,.36)
 }
 for(let i=0;i<45;i++){
   const x=-.38+rnd()*.31
   back.add(x,-.092+.011*rnd(),-.23,.025,.014,.007,[0,0,-.1],.012,.012,.014,.87)
 }
 for(let i=0;i<17;i++)back.add(-.21+i*.0074,-.122+i*.001,-.21,.006,.009,.005,[0,0,.14],.11,.117,.12,.625)
 flare.add(-.016,.016,.082,.032,.021,.013,[0,.17,.31],.127,.118,.159,.11)
 const room=back.finish(scene),shine=flare.finish(scene)
 function update(t,cam,fx){
   const k=ss(t,105.61,110.68),j=ss(t,105.82,107.33)
   fx.motion=.18;fx.bloom=.113;fx.exposure=.91;fx.wide=0;fx.dusk=false;fx.streaks=.064*j
   cam.position.set(.018-.027*k,.006-.019*k,.401+.189*k)
   cam.lookAt(-.005-.024*k,.009-.031*k,0)
   cam.fov=20.7;cam.near=.009;cam.far=6;cam.updateProjectionMatrix();cam.updateMatrixWorld()
   head.rotation.set(-.013-.061*j+.009*sin(t*3),-.039+.015*cos(t*2),.031-.015*cos(t*2.87),'YXZ')
   face(t);display(t);room(t);shine(t,.13+.82*j)
 }
 return {scene,update}
}