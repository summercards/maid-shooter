import * as T from 'three'
import {randomStream,SplatBuilder} from './gaussian.js'
import {hide} from './race-anatomy.js'
import {silverback} from './race-silverback.js'
import {theropod} from './race-theropod.js'
const {sin,cos,PI}=Math,{smoothstep:ss}=T.MathUtils
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),up=V(0,1,0)
export function batch(g){
 const geom=[new T.BoxGeometry(),new T.CylinderGeometry(1,1,1,10)],items=[[],[],[],[]]
 const obj=new T.Object3D()
 function add(i,c,p,w,h,d,q){
   obj.position.copy(p);obj.scale.set(w,h,d)
   if(typeof q==='number')obj.rotation.set(0,q,0)
   else obj.quaternion.copy(q)
   obj.updateMatrix();items[i].push([obj.matrix.clone(),c])
 }
 function beam(c,a,b,r,glow=false){
   const dir=b.clone().sub(a),q=new T.Quaternion().setFromUnitVectors(up,dir.clone().normalize())
   add(glow?3:1,c,a.clone().lerp(b,.5),r,dir.length(),r,q)
 }
 function box(c,p,w,h,d,ry=0,glow=false){add(glow?2:0,c,p,w,h,d,ry)}
 function finish(){
   items.forEach((list,i)=>{
     if(!list.length)return
     const mat=i>=2?new T.MeshBasicMaterial({color:new T.Color(2.7,2.7,2.7)}):new T.MeshStandardMaterial({roughness:.59,metalness:.31})
     const m=new T.InstancedMesh(geom[i%2],mat,list.length)
     list.forEach(([a,c],j)=>{m.setMatrixAt(j,a);m.setColorAt(j,new T.Color(c))})
     g.add(m);m.receiveShadow=true;m.castShadow=i<2&&list.length<950
   })
 }
 return {box,beam,finish}
}
export function skyline(parent,coords,seed){
 const rand=randomStream(seed),g=new T.Group(),b=batch(g)
 parent.add(g)
 const geo=new T.BoxGeometry(1,1,1),mat=new T.MeshStandardMaterial({roughness:.47,metalness:.12})
 mat.onBeforeCompile=sh=>{
   sh.vertexShader='varying vec3 parcel;varying vec3 side;\n'+sh.vertexShader.replace('#include <begin_vertex>',`
   #include <begin_vertex>
   parcel=position*vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz));
   side=normal;`)
   sh.fragmentShader='varying vec3 parcel;varying vec3 side;\n'+sh.fragmentShader.replace('#include <color_fragment>',`
   #include <color_fragment>
   vec2 a=vec2(abs(side.x)>.5?parcel.z:parcel.x,parcel.y);
   vec2 u=a/vec2(2.38,3.25);
   float r=fract(sin(dot(floor(u),vec2(33.37,13.24)))*1364.);
   vec2 p=abs(fract(u)-.5);
   vec2 aa=fwidth(u)*.8+.002;
   vec2 glass=1.-smoothstep(vec2(.346,.328)-aa,vec2(.346,.328)+aa,p);
   float k=glass.x*glass.y*smoothstep(.012,.035,p.x)*(1.-abs(side.y));
   diffuseColor.rgb*=.92+.15*r;
   diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.032,.057,.078)*(.42+r)*(.65+.84*p.y),k);
   if(r>.934)diffuseColor.rgb+=k*vec3(.87,.47,.19);
   diffuseColor.rgb*=1.-.32*smoothstep(.44,.49,p.y);`)
 }
 const m=new T.InstancedMesh(geo,mat,coords.length),o=new T.Object3D()
 coords.forEach(([p,w,h,d,a],j)=>{
   o.position.copy(p);o.position.y+=h*.5;o.scale.set(w,h,d);o.rotation.y=a;o.updateMatrix()
   m.setMatrixAt(j,o.matrix);m.setColorAt(j,new T.Color([0x704239,0x80665a,0xb18f7a,0x536575,0x624d44,0x8f8882][Math.floor(rand()*6)]))
   const top=p.clone();top.y+=h
   b.box(0x433f40,top,w+.7,.68,d+.7,a)
   for(let j=0;j<3;j++)b.box(0x5f5b54,top.clone().add(V((rand()-.5)*w*.76,1,(rand()-.5)*d*.72)),w*.17,1+rand()*3,3.8,a)
   if(rand()<.5)b.beam(0x59524e,top,top.clone().add(V(0,12,0)),.084)
 })
 g.add(m);b.finish()
 return g
}
export function hatch(parent,path){
 const seed=randomStream(8473),group=new T.Group(),flap=new T.Group()
 group.position.copy(path.at(-36,0,10));parent.add(group);group.add(flap)
 const b=batch(group),f=batch(flap),hull=0x303a41,rib=0x62656a,amber=0xffab4c,green=0x38ff88
 b.box(0x434854,V(0,-.4,34),54,.8,68)
 for(let j=-6;j<=6;j++)for(let i=0;i<9;i++)b.box(0xbbc3c7,V(j*3.5,-.012,3+i*7),.112,.036,3.6)
 f.box(0x464950,V(0,-.27,-16.8),10,.54,33.6)
 for(let i=0;i<110;i++)f.box(0x252a2d,V(0,.001,-.155-i*.304),9.98,.014,.018)
 for(let j=0;j<16;j++){
   f.box(rib,V(0,-.54,-1-j*2),10,.54,.24)
   for(const s of [-1,1]){
    f.box(amber,V(s*4.7,.019,-.9-j*2),.18,.029,1.4,0,true)
    f.box(0x2dd879,V(s*2.7,.019,-.9-j*2),.046,.03,1.96,0,true)
   }
 }
 for(const side of [-1,1]){
   b.box(0x3f4249,V(side*16,-.54,-19),22,1.08,38)
   b.box(0x1c2326,V(side*5.22,-5,-18),.44,10,36)
   for(let i=0;i<17;i++){
    const z=-1-i*2
    b.box(rib,V(side*5.13,-5,z),.39,10,.36)
    b.box(green,V(side*4.914,-5,z),.05,9,.045,0,true)
    for(let j=0;j<3;j++)b.box(hull,V(side*(6.4+j*6.7),1.55,z),2.63,3.1,1.93)
    b.box(amber,V(side*5.03,.35,z),.085,.13,1.62,0,true)
   }
   for(let i=0;i<16;i++){
     let z=38-i*5.5
     b.box(0x78736c,V(16*side,5,z),2.5,10,5.55)
     b.box(0x4e5252,V(14.65*side,5,z),.95,11,1.3)
     if(i%2===0){
       b.box(hull,V(13*side,7,z),.16,14,.16)
       b.beam(hull,V(13*side,14,z),V(9.7*side,14,z),.128)
       b.box(0xbcecff,V(10*side,13.87,z),1.5,.19,.45,0,true)
     }
   }
   b.beam(0x61686d,V(side*4.9,0,.1),V(side*4.9,0,-36),.11)
 }
 for(let i=0;i<5;i++)b.box(0x21292b,V(0,-10.27,-33.95-i*.49),10,.54,.51)
 for(let j=-7;j<=7;j++){
   b.box(0x3d484a,V(j*3,6,-36.8),2.98,14,2)
   b.box(0x243035,V(j*3,6,-35.75),.15,12,.31)
   b.box(j%2?green:amber,V(j*3,.2,-35.54),1.3,.13,.16,0,true)
 }
 b.box(hull,V(0,-.55,-37.2),13,.81,3.5)
 b.finish();f.finish()
 const steam=new SplatBuilder()
 for(let j=0;j<170;j++)steam.add((seed()-.5)*22,seed()*2,-seed()*38,1+seed()*2,.18+seed()*.72,1.6,[.04,0,.07],.66,.69,.77,.055)
 const mist=steam.finish(group,true)
 const struts=[]
 for(const side of [-1,1]){
   const jack=new T.Mesh(new T.CylinderGeometry(.128,.19,1,18),new T.MeshStandardMaterial({color:0x95a1a0,metalness:.79,roughness:.22}))
   group.add(jack);struts.push({jack,side})
 }
 return (time,s,fold)=>{
   group.visible=s<48;if(!group.visible)return
   flap.rotation.x=-Math.asin(10/33.6)*fold
   mist(time,1-fold*.67)
   for(const {jack,side} of struts){
     const a=V(side*4.91,-9.7,-29),b=V(side*4.8,-.5,-22).applyQuaternion(flap.quaternion)
     jack.position.lerpVectors(a,b,.5);jack.scale.y=a.distanceTo(b)
     jack.quaternion.setFromUnitVectors(up,b.sub(a).normalize())
   }
 }
}
// Everything above the glass deck is rendered geometry with no contact in the rail simulation.
export function overhead(parent,path){
 const random=randomStream(9007),layers=[]
 for(let i=0;i<12;i++){
   const root=new T.Group(),b=batch(root),lo=i*144
   parent.add(root);layers.push(root)
   const buildings=[]
   for(let s=lo;s<lo+144;s+=18){
     for(const side of [-1,1]){
       if(s<160||s>557){
         const setback=s<144?27:16+random()*10
         buildings.push([path.at(s,setback*side,7.8),13+random()*7,17+random()*54,16+random()*3,-path.angle(s)])
         if(s>620&&s<1180){
           const a=path.at(s,side*16,21),d=path.at(s,side*2,15)
           b.beam(0x473227,a,d,.038)
           for(let j=0;j<4;j++){
              const p=a.clone().lerp(d,.32+j*.21)
              b.beam(0xdd4622,p,p.clone().add(V(0,-1.32,0)),.45)
              b.beam(0xffb150,p,p.clone().add(V(0,-.2,0)),.49,true)
           }
         }
       }
       if(s>75&&s<625||s>1020&&s<1650){
          const rail=s>1000,offset=rail?8.4:10.8,y=rail?11.55:10.4
          b.box(0x46403e,path.at(s+9,side*offset,y),rail?5.1:7.4,.62,18.88,-path.angle(s+9))
          for(const x of [offset-2.11,offset+2.11])b.beam(0x504036,path.at(s,x*side,y-.54),path.at(s+18,x*side,y-.54),.43)
          b.beam(0x605f51,path.at(s,side*offset,y),path.at(s,side*offset,7.75),.7)
          b.beam(0x564239,path.at(s,side*offset,y),path.at(s+18,side*offset,y+6.5),.29)
          b.beam(0x564239,path.at(s,side*offset,y+6.5),path.at(s+18,side*offset,y),.29)
          b.beam(0x584135,path.at(s,side*offset,y+6.5),path.at(s+18,side*offset,y+6.5),.41)
          if(!rail){
             const rope=q=>path.at(q,side*8.3,16.8+37*(.5+.5*cos((q-216)*PI/108)))
             for(let j=0;j<18;j+=3){
               b.beam(0x73544a,rope(s+j),rope(s+j+3),.23)
               if(!(j%6))b.beam(0x534741,rope(s+j),path.at(s+j,side*8.3,y),.063)
             }
             if((s-216)%216===0){
               b.box(0x524035,path.at(s,side*9,34),3.43,51,4.32,-path.angle(s))
               if(side>0)for(let j=0;j<4;j++)b.beam(0x665550,path.at(s,-10,35+j*7),path.at(s,10,35+j*7),1)
             }
          }
       }
     }
     if(s>65&&s<1650&&s%54===0)b.beam(0x473d38,path.at(s,-13,12),path.at(s,13,12),.58)
   }
   skyline(root,buildings,i+1225);b.finish()
 }
 const exit=new T.Group(),steel=batch(exit)
 parent.add(exit)
 for(const side of [-1,1]){
   for(let i=0;i<32;i++){
     const q=1679+2*i,y=path.at(q).y
     if(q>1740)continue
     steel.box(0x474441,V(5.76*side,y*.5-.21,95+1740-q),.71,-y+.49,2.01)
     steel.box(0x756e60,V(5.76*side,.093,95+1740-q),.89,.186,2.008)
     if(i%2===0)steel.box(0xd9ba82,V(5.37*side,-.33,95+1740-q),.13,.13,.97,0,true)
   }
 }
 for(let k=0;k<60;k++){
   const s=1680+k,z=1740-s+94.5,at=path.at(s+.5).y
   for(const side of [-1,1]){
     steel.box(0x302e29,V(4*side,at-.24,z),2.68,.25,1.02)
     steel.box(0x4b4641,V(4*side,at-.118,z),2.65,.09,.08)
     steel.box(0x72685b,V(5.12*side,at+.084,z),.31,.39,1.01)
   }
 }
 steel.finish()
 const plume=new SplatBuilder()
 for(let j=0;j<118;j++)plume.add((random()-.5)*26,random()*6,142+random()*16,2.2+random()*2,.8+random(),2,[0,.45,.1],.64,.57,.49,.092)
 const dust=plume.finish(exit,true)
 const {mat,clock}=hide(),rex=theropod(parent,mat),ape=silverback(parent,mat)
 rex.rig.scale.setScalar(1.66);ape.rig.scale.setScalar(3.2)
 return (time,s)=>{
  exit.visible=s>1510;dust(time,ss(s,1650,1735)*.74)
  layers.forEach((g,i)=>g.visible=s>i*144-320&&s<i*144+260)
  clock.value=time
  rex.rig.visible=s>689&&s<1140
  if(rex.rig.visible){
    const q=966
    rex.rig.position.copy(path.at(q,11,10.3));rex.rig.rotation.y=-path.angle(q)-1.48
    rex.update(time,(s-q)*.58,ss(s,755,885),ss(s,q-60,q)*(1-ss(s,q+10,q+68)),.02,0)
  }
  ape.rig.visible=s>1060
  if(ape.rig.visible){
    const q=Math.min(1672,s+18+17*sin((s-1170)*.015))
    ape.rig.position.copy(path.at(q,6.4*cos((s-1138)*.012),10.5))
    ape.rig.rotation.y=PI-path.angle(q)
    const smash=ss(s,1610,1662)*(1-ss(s,1668,1700))+.52*ss(s,1730,1740)*(.5+.5*cos(time*2.15))
    ape.update(time,{side:1,jump:0,reach:smash,smash,crouch:.26+.5*smash,run:1-ss(s,1600,1680),phase:time*5.2,roar:.69,lean:.35,watch:.42})
  }
 }
}