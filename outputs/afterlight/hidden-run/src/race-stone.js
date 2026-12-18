import * as T from 'three'
import {SplatBuilder} from './gaussian.js'
import {bakeTower,skylineShader} from './race-occlusion.js'

// Each tower instance carries the number of bays and occupied floors, the
// masonry family and its own reflection phase. Dimensions follow the real
// shell, so the reveals and separate lintels stay aligned around corners.
const hash=`
float arcadeHash(vec2 p) {
 vec3 h=fract(p.xyx*vec3(.1031,.103,.0973));h+=dot(h,h.yzx+33.33);
 return fract((h.x+h.y)*h.z);
}
float blockNoise(vec2 p){
 vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);
 return mix(mix(arcadeHash(i),arcadeHash(i+vec2(1,0)),u.x),
   mix(arcadeHash(i+vec2(0,1)),arcadeHash(i+1.),u.x),u.y);
}`
function shellMaterial(){
 const mat=new T.MeshLambertMaterial({color:0xffffff})
 mat.onBeforeCompile=s=>{
  const common='varying vec3 wallN,streetP;varying vec4 code;varying vec2 metric,cell;\n'
  s.vertexShader=common+'attribute vec4 style;\n'+s.vertexShader.replace('#include <begin_vertex>',`
   #include <begin_vertex>
   mat3 R=mat3(instanceMatrix);
   vec3 size=vec3(length(R[0]),length(R[1]),length(R[2]));
   float w=abs(normal.x)>.5?size.z:size.x;
   float bays=abs(normal.x)>.5?max(1.,floor(size.z/3.1+.5)):style.x;
   metric=vec2(uv.x*w,uv.y*size.y);
   cell=uv*vec2(bays,style.y);code=style;
   wallN=normalize(R*normal);
   streetP=(instanceMatrix*vec4(position,1.)).xyz;
  `)
  s.fragmentShader=common+hash+'\n'+skylineShader(s)+s.fragmentShader.replace('#include <opaque_fragment>',`
   vec3 look=normalize(streetP-cameraPosition);
   vec3 N=normalize(wallN);
   float h=streetP.y,dist=length(streetP-cameraPosition);
   vec2 zone=floor(cell),q=fract(cell);
   // Perspective interpolation changes the last bits of a constant at each
   // pixel. Quantise before hashing so office lights do not sparkle on a pan.
   float seed=floor(code.w*512.+.5);
   float modern=step(1.5,code.z),brick=1.-step(.5,code.z);
   float paneID=arcadeHash(zone+seed),storey=arcadeHash(vec2(zone.y,seed));
   float sky=smoothstep(4.,62.,h);
   vec3 sun=normalize(sunVector);
   float Nl=clamp(dot(N,sun),0.,1.);
   float ao=facadeAO(streetP,N);
   float exposureToSun=directSun(streetP,N);
   float daylight=.58+.41*sky;
   float exposure=mix(.74,1.,smoothstep(0.,4.,abs(metric.x)));
   // Coursed brick, limestone rustication, run-off streaks and sooted parapets.
   float layer=mix(.47,.137,brick);
   float line=metric.y/layer;
   vec2 tile=vec2(metric.x/(layer*2.61)+.49*mod(floor(line),2.),line);
   vec2 fr=abs(fract(tile)-.5);
   float seam=smoothstep(.424,.5,max(fr.x,fr.y));
   float patina=.78+.26*arcadeHash(floor(tile)+seed)+.14*blockNoise(metric*vec2(.31,.94));
   patina-=.226*seam;
   patina=mix(patina,.934,smoothstep(.25,.93,fwidth(line)));
   float stain=blockNoise(metric*vec2(2.3,.12)+seed);
   float soot=.58+.28*stain+.23*blockNoise(metric*.17+seed);
   float arch=step(.5,code.z)*(1.-modern);
   float gap=mix(mix(.273,.341,step(.5,arcadeHash(vec2(seed,21.)))),.451,modern);
   float hood=arch*.141*smoothstep(.61,.85,q.y)*pow(abs(q.x-.5)*2.9,2.);
   vec2 edge=vec2(gap-abs(q.x-.5),mix(.338,.443,modern)-abs(q.y-.53)-hood);
   float f=min(edge.x,edge.y);
   float aa=clamp(.64*max(fwidth(cell.x),fwidth(cell.y)),.004,.065);
   float glass=smoothstep(-aa,aa,f);
   float border=smoothstep(-.079-aa,-.072+aa,f)*(1.-glass);
   float sill=smoothstep(.05,.114,q.y)*(1.-smoothstep(.143,.193,q.y));
   float jamb=1.-smoothstep(.006,.011+aa,min(abs(q.x-.5),abs(q.y-.658)));
   float shade=exposure*(.58+.42*smoothstep(0.,2.5,metric.y));
   vec3 fabric=outgoingLight*(daylight*patina*soot)*(1.+border*.46+.13*sill)*shade;
   fabric*=1.-.34*smoothstep(.88,1.,q.y)*(1.-modern);
   float bevel=(1.-smoothstep(.013,.06+aa,abs(f)))*(.55+border*.65);
   float edgeLight=clamp(dot(sun,normalize(N+vec3(0.,.42,0.))),0.,1.);
   // Cover by the opposing skyline softens the key light. Stone mouldings
   // retain a warm bevel and the arcade receives blue bounced skylight.
   vec3 shadowColor=mix(vec3(.37,.47,.57),vec3(.61,.67,.736),ao);
   fabric*=mix(shadowColor,vec3(1.13,1.04,.931),exposureToSun)*(.42+.58*ao);
   fabric+=diffuseColor.rgb*vec3(1.,.624,.378)*exposureToSun*
     (.143*Nl+.44*edgeLight*bevel+.183*sill);
   fabric+=vec3(.009,.019,.028)*ao;
   // The reflection is evaluated in world space, including around curved blocks.
   vec3 R=reflect(look,N);
   vec2 street=vec2((R.x+R.z)*1.3+seed,R.y);
   float opposite=blockNoise(vec2(floor(street.x*11.),seed))*.39;
   float mirror=mirrorCity(streetP,N,R);
   float horizon=mix(smoothstep(.31,.48,R.y+.33*sky-opposite),mirror,.84);
   vec3 reflected=mix(vec3(.047,.061,.079),vec3(.52,.577,.624),horizon);
   float glint=clamp(dot(R,sun),0.,1.);
   reflected+=vec3(1.,.632,.308)*mirror*(1.16*pow(glint,37.)+8.9*pow(glint,675.));
   reflected*=.67+.46*blockNoise(street*vec2(8.,3.));
   float fres=pow(1.-clamp(dot(-look,N),0.,1.),3.);
   float interior=smoothstep(.783,.926,paneID)*(.29+.63*storey);
   float blinds=step(.56,paneID)*step(.97-.47*storey,q.y);
   vec3 windowTint=reflected*(.17+modern*.26+.28*paneID+.62*fres)*(.56+.61*sky);
   vec2 ray=vec2(dot(look,vec3(N.z,0.,-N.x)),look.y)/max(.09,-dot(look,N));
   vec2 inside=q+ray*(.28+.39*paneID);
   vec2 boxEdge=.5-abs(inside-.5);
   float rear=smoothstep(-.024,.04,min(boxEdge.x,boxEdge.y));
   float soffit=1.-smoothstep(.0,.04,abs(inside.y-.812));
   float mullion=smoothstep(.02,.072,abs(fract(inside.x*3.14)-.5));
   vec3 office=mix(vec3(.62,.723,.69),vec3(.89,.437,.19),step(.28,storey));
   float bulb=(.66+1.29*soffit)*mullion*smoothstep(.06,.19,inside.y);
   windowTint+=vec3(.052,.046,.037)*blinds+interior*office*mix(.21,bulb,rear);
   windowTint*=mix(1.,.56,(1.-rear)*(1.-fres)*.7);
   // The vertical recess, half-drawn shades and parallel slats break up the
   // repeated bays, even in the reflection of a single large facade.
   float angle=clamp(dot(-look,N),0.,1.);
   float shadeSlats=.76+.24*cos(metric.y*50.)*(1.-smoothstep(.06,.15,fwidth(metric.y)));
   windowTint*=mix(1.,shadeSlats,blinds);
   windowTint*=mix(1.,.32,jamb)*(.38+.62*smoothstep(.012,.096,f+.03*angle));
   fabric*=.66+.34*smoothstep(.022,.151,abs(q.x-.5)*.6+abs(q.y-.2));
   fabric*=.86+.14*smoothstep(.02,.096,min(q.x,1.-q.x));
   windowTint+=vec3(.069,.091,.109)*fres*sky*ao;
   float distant=smoothstep(.19,.84,max(fwidth(cell.x),fwidth(cell.y)));
   outgoingLight=mix(fabric,windowTint,mix(glass,mix(.41,.73,modern),distant)*(1.-abs(N.y)));
   outgoingLight+=vec3(.021,.026,.031)*smoothstep(30.,210.,dist);
   outgoingLight+=vec3(.143,.072,.039)*(1.-smoothstep(0.,6.,metric.y))*pow(max(0.,dot(sun,-look)),5.);
   #include <opaque_fragment>
  `)
 }
 return mat
}
function leafMaterial(){
 const mat=new T.MeshLambertMaterial({color:0xffffff})
 mat.onBeforeCompile=s=>{
   s.uniforms.streetTime=time
   s.vertexShader='uniform float streetTime; varying vec3 leafP,localP;\n'+s.vertexShader.replace('#include <begin_vertex>',`
     #include <begin_vertex>
     localP=position;
     leafP=(instanceMatrix*vec4(position,1.)).xyz;
     float breeze=streetTime*1.5+.65*leafP.y-.41*leafP.z;
     transformed.xz+=vec2(sin(breeze),.52*cos(breeze*1.13))*.019*(1.+localP.y);
   `)
   s.fragmentShader=hash+'\nvarying vec3 leafP,localP;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
     // Sample orthogonal coordinates at different scales. A low grazing
     // view through the row of trees must not stretch one noise projection.
     vec2 v=leafP.xy+leafP.z*vec2(.84,.38);
     vec2 u=leafP.zy+leafP.x*vec2(-.29,.67);
     float coarse=.55*blockNoise(v*2.63)+.45*blockNoise(u*3.11);
     float individual=blockNoise(u*13.5);
     float clusters=coarse*.45+.34*blockNoise(leafP.xz*7.3+leafP.y*.4)+.21*individual;
     float profile=length(localP);
     float fine=1.-smoothstep(45.,138.,length(leafP-cameraPosition));
     // A cutout through a closed crown exposes actual internal forks and
     // other trees. The fine perforations collapse to a solid mass at range.
     if(clusters<.147+fine*(.104+.38*smoothstep(.82,1.24,profile)))discard;
     float light=.185+.814*smoothstep(-.99,1.23,localP.y+clusters*.57);
     vec3 leafTone=mix(vec3(.68,.39,.27),vec3(1.16,1.08,.94),coarse);
     outgoingLight=(outgoingLight*light*(.27+clusters*1.32)+diffuseColor.rgb*(.045+.42*individual)*light)*leafTone;
     #include <opaque_fragment>
   `)
 }
 return mat
}
function silkMaterial(){
 const mat=new T.MeshBasicMaterial({color:0xffffff})
 mat.onBeforeCompile=s=>{
   s.vertexShader='varying vec2 silkUV;\n'+s.vertexShader.replace('#include <begin_vertex>',`
     #include <begin_vertex>
     silkUV=uv;
   `)
   s.fragmentShader='varying vec2 silkUV;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
     float folds=abs(sin(silkUV.x*43.9823));
     float rib=1.-smoothstep(.03,.2+fwidth(silkUV.x)*3.,folds);
     float dist=abs(silkUV.y-.5);
     float ring=1.-smoothstep(.005,.027,abs(dist-.302));
     outgoingLight=outgoingLight*(.54+.75*folds)*(1.-.59*rib)*(1.-smoothstep(.21,.54,dist)*.82);
     outgoingLight+=vec3(.76,.19,.026)*ring;
     #include <opaque_fragment>
   `)
 }
 return mat
}
const box=new T.BoxGeometry(),shaft=new T.CylinderGeometry(1,1,1,9)
const crown=new T.IcosahedronGeometry(1,1),cap=new T.ConeGeometry(1,1,14)
const lamp=new T.SphereGeometry(1,7,5)
const silk=new T.SphereGeometry(1,12,6),silkMat=silkMaterial()
const leafP=crown.attributes.position
for(let i=0;i<leafP.count;i++){
 const x=leafP.getX(i),y=leafP.getY(i),z=leafP.getZ(i)
 const scale=1+.191*Math.cos(x*21.7+y*35.8-z*64)
 leafP.setXYZ(i,x*scale,y*scale,z*scale)
}
crown.computeVertexNormals()
const wall=shellMaterial(),foliage=leafMaterial()
const rough=new T.MeshLambertMaterial({color:0xffffff})
const light=new T.MeshBasicMaterial({color:0xffffff})
const lens=new T.MeshPhongMaterial({color:0xffffff,specular:0x646973,shininess:48})
const wrist=new T.MeshLambertMaterial({color:0xffffff}),time={value:0}
const falling=new T.MeshBasicMaterial({color:0xffffff})
falling.onBeforeCompile=s=>{
 s.uniforms.streetTime=time
 s.vertexShader='uniform float streetTime;\n'+s.vertexShader.replace('#include <project_vertex>',`
   vec3 origin=instanceMatrix[3].xyz;
   float seed=origin.x*7.267-origin.z*1.976;
   float rate=.081+.025*sin(seed*11.);
   float f=fract(seed+streetTime*rate);
   float angle=seed+f*24.;
   vec3 path=vec3(sin(angle*.38)*1.9-sin(seed*4.)*4.*f,9.8*(1.-f),f*8.+cos(angle*.56));
   vec4 mvPosition=instanceMatrix*vec4(transformed,1.);
   vec3 delta=mvPosition.xyz-origin;
   delta.xy=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*delta.xy;
   mvPosition.xyz=origin+path+delta*smoothstep(.0,.12,f)*(1.-smoothstep(.91,1.,f));
   mvPosition=modelViewMatrix*mvPosition;
   gl_Position=projectionMatrix*mvPosition;
 `)
}
const pathStone=new T.MeshLambertMaterial({color:0xffffff})
pathStone.onBeforeCompile=s=>{
 s.vertexShader='varying vec3 pavementP,pavementN;\n'+s.vertexShader.replace('#include <begin_vertex>',`
   #include <begin_vertex>
   pavementP=(instanceMatrix*vec4(position,1.)).xyz;
   pavementN=normalize(mat3(instanceMatrix)*normal);
 `)
 s.fragmentShader=hash+'\nvarying vec3 pavementP,pavementN;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
   float vertical=1.-abs(pavementN.y);
   vec2 side=vec2(dot(pavementP.xz,vec2(pavementN.z,-pavementN.x)),pavementP.y);
   vec2 world=mix(pavementP.xz,side,vertical);
   vec2 joints=abs(fract(world*.791)-.5);
   float line=smoothstep(.478,.499,max(joints.x,joints.y));
   float ground=blockNoise(world*.813)*.33+.18*blockNoise(world*4.96)+.17*blockNoise(world*16.);
   float stain=smoothstep(.32,.69,blockNoise(world*vec2(.184,.117)));
   outgoingLight*=(.26+ground*.78+.18*stain)*(1.-.31*line);
   outgoingLight*=1.-vertical*(.31*blockNoise(world*vec2(6.9,.245))+
      .19*smoothstep(.67,.999,joints.y*2.));
   #include <opaque_fragment>
 `)
}
// Only the raised forearms use this material. Their lower vertices remain
// exactly on the elbows and each spectator has a position-dependent phase.
wrist.onBeforeCompile=s=>{
 s.uniforms.spectatorTime=time
 s.vertexShader='uniform float spectatorTime;\n'+s.vertexShader.replace('#include <project_vertex>',`
   vec3 wristBase=instanceMatrix[3].xyz;
   float phase=wristBase.x*2.74+wristBase.z*1.94;
   float t=spectatorTime*(4.8+1.7*sin(phase))+phase;
   vec3 offset=vec3(sin(t),-.42*abs(sin(t)),.73*cos(t))*.172;
   vec4 mvPosition=instanceMatrix*vec4(transformed,1.);
   mvPosition.xyz+=offset*(position.y+.5);
   mvPosition=modelViewMatrix*mvPosition;
   gl_Position=projectionMatrix*mvPosition;
 `)
}
export function streetTime(t){time.value=t}
const design={box:[box,rough],pole:[shaft,rough],tip:[cap,rough],cap:[lamp,rough],
              shell:[box,wall],leaf:[crown,foliage],sun:[box,light],orb:[lamp,light],glass:[box,lens],silk:[silk,silkMat],
              wave:[box,wrist],grove:[new T.DodecahedronGeometry(1,0),foliage],
              drift:[new T.OctahedronGeometry(1,0),falling],slab:[box,pathStone]}

export function blockBatch(group,register=null){
 const buf={},fog=new SplatBuilder(),color=new T.Color()
 const ownership=register?{}:null
 let bay=null
 const bind=owner=>{bay=owner}
 const local=new T.Matrix4(),world=new T.Matrix4(),basis=new T.Matrix4()
 const rot=new T.Euler(0,0,0,'YXZ'),q=new T.Quaternion()
 const pos=new T.Vector3(),scale=new T.Vector3(),up=new T.Vector3(0,1,0),gap=new T.Vector3()
 const emit=(kind,c,x,y,z,w,l,d,rotX=0,rotY=0,rotZ=0,power=1,ori=null)=>{
   local.compose(pos.set(x,y,z),ori||q.setFromEuler(rot.set(rotX,rotY,rotZ)),scale.set(w,l,d))
   world.multiplyMatrices(basis,local)
   let data=buf[kind]
   if(!data)buf[kind]=data=[]
   if(ownership)(ownership[kind]??=[]).push(bay)
   color.set(c).multiplyScalar(power)
   data.push(...world.elements,color.r,color.g,color.b)
 }
 const cube=(x,y,z,w,l,d,c,rx=0,ry=0,rz=0)=>emit('box',c,x,y,z,w,l,d,rx,ry,rz)
 const lit=(x,y,z,w,l,d,c,gain,rx=0,ry=0,rz=0)=>emit('sun',c,x,y,z,w,l,d,rx,ry,rz,gain)
 const pole=(x,y,z,r,l,c)=>emit('pole',c,x,y,z,r,l,r)
 const beam=(a,b,r,col,glow=0,d=r,kind='box')=>{
   gap.set(b[0]-a[0],b[1]-a[1],b[2]-a[2])
   const h=gap.length()
   if(h<.0001)return
   emit(glow?'sun':kind,col,(a[0]+b[0])*.5,(a[1]+b[1])*.5,(a[2]+b[2])*.5,r,h,d,0,0,0,glow||1,q.setFromUnitVectors(up,gap.normalize()))
 }
 const shell=(x,y,z,w,l,d,c,bays,levels,style,seed)=>{
   emit('shell',c,x,y,z,w,l,d)
   // Moving or breakable walls have no permanent entry in the skyline.
   if(!ownership)bakeTower(world)
   buf.shell.push(bays,levels,style,seed)
 }
 const set=matrix=>basis.copy(matrix)
 const mist=(x,y,z,w,h,d,r,g,b,a)=>{
   pos.set(x,y,z).applyMatrix4(basis)
   fog.add(pos.x,pos.y,pos.z,w,h,d,[0,0,0],r,g,b,a)
 }
 function finish(){
   let total=0
   for(const [kind,list] of Object.entries(buf)){
     const stride=kind==='shell'?23:19,n=list.length/stride
     const [geom,mat]=design[kind],body=new T.InstancedMesh(kind==='shell'?geom.clone():geom,mat,n)
     const ids=kind==='shell'?new Float32Array(4*n):null
     for(let j=0,i=0;j<n;j++,i+=stride){
        world.fromArray(list,i);body.setMatrixAt(j,world)
        body.setColorAt(j,color.fromArray(list,i+16))
        if(ids)for(let k=0;k<4;k++)ids[4*j+k]=list[i+19+k]
     }
     if(ids)body.geometry.setAttribute('style',new T.InstancedBufferAttribute(ids,4))
     if(ownership)register(body,ownership[kind])
     body.computeBoundingSphere()
     body.name='District · '+kind;group.add(body)
     total+=n
   }
   if(fog.data.length)fog.finish(group)
   return total
 }
 return {set,emit,cube,lit,pole,beam,shell,mist,bind,finish}
}
