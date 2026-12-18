import * as T from 'three';
import {randomStream,SplatBuilder} from './gaussian.js';
import {V,TAU,ss,mix,group,color,lit,pbr,orb,box,hoop,wire,batch,lights,track,shoot,noise,cosmos,lettering,add} from './studio.js';

import {scanner,celestial} from './observatory.js';
import {ship} from './flyer.js';
export {ship};
function ignition(root){
  const g=group(root),red=color(0xff0823,3),blue=color(0x088bff,3),white=color(0x9bffff,6),aqua=color(0x03ecff,2.2);
  const radiance=lit(0x27eaff,2.4),rng=randomStream(2573);
  const gate=group(g,0,0,1);
  const housing=pbr(0x14212a),black=lit(0x020304),metal=pbr(0x222730);
  box(g,black,0,0,-420,900,700,9);
  for(const s of [-1,1]){
    for(let i=0;i<4;i++){
      const arc=hoop(gate,radiance,1.55-i*.23,.015,3*s,0,.03,2.07);
      arc.rotation.z=-1.02+(s<0?Math.PI:0);
    }
    box(gate,housing,0,s*2.99,0,16,2.56,.8);
    box(gate,metal,6*s,0,0,1.51,8,.7);
    for(let i=0;i<16;i++)box(gate,radiance,s*(5-rng()*.25),-1.3+i*.162,.04,rng()*.32+.04,.028,.06);
    for(let i=0;i<10;i++)box(gate,radiance,s*(1.65+.154*i),-1.25,0,.068,.16,.1);
  }
  const corridor=batch(g);
  const logo=lettering(g,'OASIS',0,0,-244,5.8,0xaeffff,18,.128);
  for(let j=0;j<8200;j++){
    const a=TAU*rng(),r=(1.7+rng()*2.3),z=-rng()*350;
    const x=Math.cos(a)*r*2.6,y=Math.sin(a)*r;
    corridor(j%11===0?white:j%5===0?red:j%7===0?aqua:color(0x164bf9,.08+rng()**9*2),
       x,y,z,.007+rng()**4*.18,.012+rng()**4*.1,.34+rng()**2*8,-a);
  }
  for(let j=0;j<125;j++){
    const z=-j*2;
    for(const s of [-1,1]){
      corridor(j%3?blue:red,0,s*2.5,z,4+rng()*3,.042,.095);
      corridor(j%4?red:aqua,6*s,0,z,.073,3.2,.085);
      for(let i=0;i<6;i++)corridor(i%3?blue:red,(i-2.5)*.61,s*2.3,z,.01,.017,1.83);
    }
  }
  const rails=corridor.done();
  const vapor=new SplatBuilder();
  for(let j=0;j<2700;j++){
    const a=rng()*TAU,r=3.1+rng()*5.7,z=-196-rng()*195;
    const scale=.17+rng()**3*1.4,bright=rng()**2;
    vapor.add(Math.cos(a)*r,Math.sin(a)*r*.78,z,scale,scale*.7,scale*5.4,[0,.016*Math.sin(a),a],.013,.05+.45*bright,.41+bright,.22);
  }
  const wake=vapor.finish(g);
  const trim=batch(g);
  for(let i=0;i<2400;i++){
    const z=-228-rng()*204,angle=rng()*TAU,r=1.98+7*rng();
    trim(color(i%3?0x00caff:0x433bee,rng()**4*4),Math.cos(angle)*r,Math.sin(angle)*r,z,.022+rng()**6*.23,.024,.5+rng()**4*51,angle);
  }
  const streaks=trim.done();
  const opening=group(g,0,0,1.1);
  for(let side of [-1,1]){
    box(opening,housing,0,side*2.42,0,17,2.65,1.1);
    box(opening,metal,0,side*1.19,.46,17,.32,.64);
    box(opening,radiance,0,side*1.055,.82,8.5,.019,.01);
  }
  const calibrate=scanner(g,gate,opening);
  return {g,run(t,cam,yaw,pitch){
    calibrate(t);
    wake(t,ss(t,13.99,14.89)*(1-.78*ss(t,15.38,15.86)));opening.scale.y=.68+ss(t,11.26,12.6)*.77;
    const z=track(t,[[10.96,10],[11.73,7.9],[12.1,5.6],[12.65,-1],[13.33,-16],[14,-59],[14.85,-159],[15.38,-255],[16,-375],[16.27,-411]])[0];
    shoot(cam,[.018,.056,z,0,0,z-30,0,33+ss(t,11.8,13.32)*18],yaw,pitch);
    radiance.color.set(0xff0630).lerp(color(0x04edf9),ss(t,11.57,11.87)).multiplyScalar(1.52+Math.sin(t*18)*.4);
    rails.scale.x=1+.24*ss(t,13.41,15.26);
    rails.material.color.set(0xff1921).lerp(color(0x2bedd2),ss(t,11.71,11.99))
      .lerp(color(0xffffff),ss(t,13.31,13.6)).lerp(color(0x11ceff),ss(t,14.36,14.73))
      .multiplyScalar(.26+ss(t,13.19,13.5)*.67);
    streaks.material.color.setScalar(1-.96*ss(t,15.45,15.81));
    // Center the eye inside the O instead of flying into the neon crossbar.
    const enter=ss(t,14.78,15.16);
    logo.scale.x=1+1.68*ss(t,15.04,15.27);
    logo.position.set(2*5.8*.92*logo.scale.x*enter,0,-237);
    logo.visible=t>13.17&&t<15.39;
    gate.scale.setScalar(.68+ss(t,11,12.94)*.58);
    g.rotation.z=.17*Math.sin(t*8)*ss(t,14.35,15.9);
  }};
}
function core(o,hot){
  const root=group(o),builder=new SplatBuilder();
  const shader=new T.ShaderMaterial({
    uniforms:{clock:{value:0},heat:{value:hot?1:0}},
    vertexShader:`varying vec3 P;void main(){P=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:noise+`varying vec3 P;uniform float clock,heat;
      void main(){
        vec3 v=normalize(P);float k=fbm(v*6.+clock*.14);
        float x=fbm(v*16.+vec3(k*2.,clock*.3,k*4.));
        float bands=pow(abs(sin(19.*v.x-10.*v.y+clock*1.8+x*3.)),6.);
        vec3 base=mix(vec3(.5,2.8,6.),vec3(.73,.209,.059),heat);
        float jet=fbm(v*vec3(36.,4.,9.)+4.*x+vec3(2.*k,clock*.59,-clock*.33));
        float fibre=pow(abs(sin(61.*v.x-18.*v.y+k*6.+jet*5.+clock*1.45)),11.);
        vec3 plasma=base*(.1+x*1.9)+bands*vec3(3.2,1.3,.62)*(.42+jet)
                    +vec3(2.8,1.92,.86)*fibre+vec3(2.3,.68,.21)*smoothstep(.34,.75,jet);
        gl_FragColor=vec4(mix(base*(.4+x*3.)+bands*vec3(4.,3.,2.),plasma,heat),1.);
      }`
  });
  orb(root,shader,0,0,0,5,5,5);if(hot)root.scale.setScalar(.673);
  const rng=randomStream(1273),wires=batch(root);
  for(let i=0;i<50;i++){
    const bright=lit(hot?0x89c9ff:0x3089ff,.29+rng()*1.31);
    const ring=hoop(root,bright,5.6+rng()**3*10,.009+rng()*.027);
    ring.scale.y=.51+rng()*.52;
    ring.rotation.set(rng()*3,rng()*6,rng()*3);
  }
  for(let i=0;i<3400;i++){
    let a=TAU*rng(),r=6+rng()**3*22,k=.026+rng()*.25;
    wires(color(i%3?0x1b74ff:0xffffff,k*5),Math.cos(a)*r,Math.sin(a)*r*.56,(rng()-.5)*r,k*.39,k*.36,k*2,a,a+.6);
  }
  wires.done();
  for(let i=0;i<42;i++){
    const s=1.2+i*.52;
    builder.add(0,0,5,s,s*.94,s*.46,[0,0,0],hot?.79:.014,hot?.72:.39,hot?1.34:3.1,(hot?.026:.086)/(1+i*.24));
  }
  for(let i=0;i<8;i++){
    const r=i*6+6;
    builder.add(0,0,6,.047+i*.137,r,1,[0,0,hot?.43:.06],.24,1.2,5,hot?.019:.1);
    builder.add(0,0,6,r*1.8,.06+i*.37,1,[0,0,.03],.1,.44,2.2,hot?.016:.069);
  }
  let update=builder.finish(root);
  return (t)=>{shader.uniforms.clock.value=t;root.rotation.z=.23*Math.sin(t*.61);update(t)};
}
function globe(parent,r,x,y,z,i){
  const m=new T.ShaderMaterial({uniforms:{tint:{value:color([0x36baf9,0x54cd92,0x4658ff,0x308dd5,0xfba495][i%5])}},
  vertexShader:`varying vec3 n,d;void main(){n=normal;vec4 v=modelViewMatrix*vec4(position,1.);d=-v.xyz;gl_Position=projectionMatrix*v;}`,
  fragmentShader:noise+`varying vec3 n,d;uniform vec3 tint;
  void main(){
    vec3 u=normalize(n);
    float k=fbm(u*4.2);float c=fbm(u*12.+k*3.);
    float e=1.-max(0.,dot(normalize(mat3(viewMatrix)*u),normalize(d)));
    float s=max(0.,dot(u,normalize(vec3(-.67,.44,-.6))));
    vec3 col=mix(vec3(.02,.035,.14),tint,smoothstep(.35,.57,k));
    float relief=fbm(45.*u+2.*k);
    float ice=smoothstep(.72,.94,abs(u.y)+.19*(relief-.5));
    col*=.58+.85*relief;
    col+=.83*smoothstep(.5,.7,c)+ice*.64;
    col+=vec3(.63,.81,1.)*pow(max(0.,dot(reflect(normalize(d),normalize(mat3(viewMatrix)*u)),normalize(vec3(.68,-.51,.6)))),28.)*(1.-smoothstep(.38,.59,k));
    col*=.015+1.81*s;
    col+=vec3(.056,.29,.84)*pow(e,3.)*(.21+s*2.);
    col+=vec3(.98,.48,.16)*smoothstep(.82,.93,n3(u*96.))*(1.-s)*smoothstep(.43,.52,k);
    gl_FragColor=vec4(col,1.);
  }`});
  const world=add(parent,new T.SphereGeometry(1,64,44),m,x,y,z,r,r,r);
  if(i%3===0){
    const tilted=group(world);tilted.rotation.set(.99,.33,-.61);
    for(let j=0;j<7;j++){
      const orbit=hoop(tilted,lit(j%3?0x195682:0x62a1b2,.2+.078*j),1.21+.045*j,.007+.008*(j%3));
      orbit.scale.z=.19;
    }
    orb(tilted,pbr(0x818697,.17,.9),1.47,.53,.04,.089,.089,.089);
  }
  return world;
}
export function createOrbit(){
  const scene=new T.Scene(),init=ignition(scene),space=group(scene),sky=cosmos(space,0x0835ab),rnd=randomStream(3);
  lights(scene,1.62,2.1,0x91e4ff);
  const blue=group(space),gold=group(space),ignite=core(blue,false),solar=core(gold,true);
  const big=group(space),traffic=celestial(space);
  for(const a of [[8,-45,-8,7],[3.3,-64,7,-15],[2.6,-25,26,-8],[4,30,4,13],[8,52,11,-5],[4.4,66,8,12],[6.3,48,-16,5],[8,-90,34,-24],[5.4,25,-31,-17],[2.7,-48,8,-96],[3,18,12,-17],[5.7,-78,-21,7]])globe(big,...a,Math.floor(rnd()*5));
  for(let i=0;i<31;i++){
    const r=28+rnd()*167;
    const ring=hoop(big,lit(0x1943b9,.33+rnd()*.45),r,.038);
    ring.rotation.set(1.28+rnd()*.7,rnd()*.93-.5,rnd()*.3);
  }
  const ships=[ship(space),ship(space),ship(space)];
  const pass=ship(space),jets=new SplatBuilder();
  for(const x of [-1.66,0,1.66]){
    for(let j=0;j<12;j++){
      const q=.24+j*.18;
      jets.add(x,.17,2.39,q,q*.52,q*1.4,[0,0,0],.17,.78,2.92,.27/(1+j*.44));
    }
    jets.add(x,.17,3,5,.041,.11,[0,0,0],.078,.44,1.8,.48);
  }
  const burns=jets.finish(pass);
  const trail=new SplatBuilder();
  for(let i=0;i<5200;i++){
    const a=rnd()*TAU,r=72+100*rnd(),s=rnd()**4*12+.26;
    trail.add(r*Math.cos(a),r*Math.sin(a),rnd()*123-49,s,s*.55,s*.57,[.52,a,a],.002,.04+rnd()*.08,.33,.11);
  }
  const update=trail.finish(space);
  return {scene,update({camera,t,yaw=0,pitch=0,variant}){
    init.g.visible=variant===0;space.visible=!init.g.visible;
    if(init.g.visible){init.run(t,camera,yaw,pitch);return}
    const hot=t>50;blue.visible=!hot;gold.visible=hot;
    (hot?solar:ignite)(t);traffic(t,hot);
    sky.material.uniforms.tint.value.set(0x0835ab).lerp(color(0x077460),hot?0:ss(t,20.26,21.89));
    update(t);
    for(let k=0;k<12;k++)big.children[k].rotation.y=t*(.031+k*.005);
    for(let i=0;i<3;i++){
      const m=ships[i];m.visible=!hot;
      let a=t-i*.2;
      const path=track(a,[[18,90,2,140],[19.42,47,-2,87],[19.86,4,5,66],[20.45,-19,19,43],[21.15,-63,54,11],[22.3,-90,80,-35]]);
      m.position.set(path[0]+i*8,path[1]+i*2,path[2]-i*11);
      m.rotation.set(.68,.62,-.55+a*.24);
    }
    const keys=hot?[
      [74.24,4,-3,94,1,29,0,-.23,45],[74.6,2,0,66,1,10,0,-.05,44],[75,2,2,49,3,0,0,.12,43],[75.95,-5,0,33,1.4,.23,0,.03,42],[76.55,-3,1,26,0,.4,0,-.05,46],[77.15,0,0,14,0,0,0,-.11,49],[77.39,0,0,9,-1,-.45,0,-.12,49],[77.59,0,0,5.6,-2.09,-1.24,0,-.08,49],[77.87,0,0,3.64,-1.54,-.96,0,0,49]
    ]:[
      [15.54,-1,0,75,0,0,0,.11,51],[15.91,0,0,99,0,0,0,.06,46],[16.5,1,0,118,4,0,0,.02,42],[18,-2,1,123,18,-1,0,.24,41],[19.63,-5,0,109,15,1,0,.39,43],[20.06,-10,6,92,14,7,0,.45,48],[20.59,-21,17,76,-26,28,0,.55,52],[21.1,-35,32,54,-69,60,4,.44,49],[22.3,-66,56,0,-99,75,-55,-.23,54]
    ];
    shoot(camera,track(t,keys),0,0);
    pass.visible=t>20.55&&t<21.96;
    if(pass.visible){
      const [x,y,z,bank]=track(t,[[20.54,-40,-11,-43,-1.23],[21.22,-13,-3.5,-23,-.77],[21.48,-5.2,-1.65,-13,-.28],[21.62,1,-.71,-7.84,.08],[21.77,12,1,-4,.44],[22,28,5,-2,.71]]);
      pass.position.set(x,y,z).applyQuaternion(camera.quaternion).add(camera.position);
      pass.quaternion.copy(camera.quaternion);pass.rotateZ(bank);pass.rotateY(-.81);
      burns(t,.5);
    }
    camera.rotateY(yaw);camera.rotateX(pitch);sky.position.copy(camera.position);
  }};
}
