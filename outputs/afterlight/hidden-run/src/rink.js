import * as T from 'three';
import {V,TAU,ss,mix,group,color,lit,pbr,orb,box,hoop,wire,batch,lights,track,shoot,noise,cosmos,lettering,add} from './studio.js';
import {SplatBuilder,randomStream} from './gaussian.js';
import {ship} from './orbit.js';

import {iceSurface,iceShow,facades} from './rink-detail.js';
export function createRink(){
  const scene=new T.Scene(),arena=group(scene),gates=group(scene),rng=randomStream(723);
  const ivory=lit(0xe1eaff,1.75),red=lit(0xd6384b,1.6),blue=lit(0x219eff,3),rib=pbr(0x203250),varnish=pbr(0x060d15);
  lights(scene,2.32,2.75,0x9ab9ff);
  const city=batch(arena,undefined,pbr(0xffffff)),led=batch(arena),lights3=batch(arena,new T.SphereGeometry(1,6,4));
  const signColor=[0xeb5063,0x75ffde,0x288dff,0xffcee3,0xffd9a4,0xd673ff];
  const tint=k=>color(signColor[Math.floor(rng()*6)],k);
  for(let i=0;i<120;i++){
    let a=i*.27-16;
    for(let s of [-1,1]){
      led(color(0xd1faff,2),s*16,.92,a*2.38,.21,.14,.38);
      city(0x465675,s*24,1.77,a*2.38,15,4.65,.51,.43*s);
    }
  }
  const ice=iceSurface(arena);
  facades(arena,gates);
  for(let j=0;j<9500;j++){
    const s=j%2?1:-1,x=rng()*14,y=x*.5+.89,z=rng()*85-44;
    const col=rng()<.03?tint(1.4):tint(.04+rng()*.28);
    city(col,s*(17+x),y,z,.41,.89,.38);
    lights3(color(0x98765e,.044+rng()*.29),s*(17+x),y+.58,z,.21,.22,.21);
  }
  for(let j=-12;j<40;j++){
    const z=-j*5;
    for(let i=0;i<16;i++){
      const y=i*4.1-14;
      const x=-39+Math.sin(y*.059)*6;
      city(0x3d4754,x,y,z-2,6,3.95,4.95);
      led(tint(rng()**3*.27),x+3.06,y,z-2,.28,2.84,4.21);
      if(rng()<.56){
        led(tint(.84+rng()*1.3),x+3.73,y-.29,z-1,.65,.67,1+rng()*4);
        for(let k=0;k<5;k++)led(tint(2.8),x+4.1,y-.17,z-2+k*.41,.11,.37,.11);
      }
    }
    for(let i=0;i<5;i++){
      const x=35-1.4*i,y=i*9.5;
      city(0x38485a,x,y,z,4.8,9,4.99,-.14);
      led(tint(.21),x-2.51,y+.48,z,.12,.93,4.94);
      for(let j=0;j<4;j++)led(tint(rng()**3*4),x-2.65,y+.5,z+j*.99-2,.2,.63,.81);
    }
    for(let s of [-1,1]){
      city(0x1a3048,s*22,49,z,26,3,4.85,-s*.22);
      for(let k=0;k<8;k++)led(tint(.059),s*(10+3*k),49.3-.68*k,z,2.5,.2,4.84,-s*.22);
    }
  }
  // Structural lighting and suspended walkways close the upper seating bowl.
  for(let j=0;j<92;j++){
    const z=57-2.8*j;
    for(let s of [-1,1]){
      for(let k=0;k<16;k++){
        const x=9.4+1.42*k,y=51.8-.5*k-.012*k*k;
        city(k%4?0x405876:0x8796a4,x*s,y,z,1.38,.5,2.78,-.28*s);
        if(k%2===0)led(color(k===8?0x7ba9dc:0x17517b,.48),x*s,y-.34,z,.025,.052,2.71);
      }
      if(j%6===0){
        city(0x233645,19.5*s,46.7,z,26,.69,.78,-.32*s);
        for(let k=0;k<4;k++)led(color(0xaad9ff,5),s*(17+k*.5),45.53-k*.17,z,.36,.32,.68,-.32*s);
      }
      for(let k=0;k<6;k++){
        let v=34-k*1.4;
        city(0x243247,s*v,6+6*k,z,6,.35,2.79);
        led(color(k%2?0x538edf:0x932967,.38),s*(v-2.95),5.75+6*k,z,.25,.16,2.75);
        for(let l=0;l<4;l++)lights3(color(0x4992ce,rng()*.64),s*(v-2.74),6.35+6*k,z+l*.68-1.3,.19,.21,.18);
      }
    }
  }
  city.done();led.done();lights3.done();
  const performer=iceShow(arena);
  const air=new SplatBuilder();
  for(let j=0;j<720;j++){
    const s=j%2?1:-1,t=rng();
    air.add(s*30*t,23-12*t,rng()*5-7,.77,1+rng()*2,1.6,[0,0,-s*.31],0,.48,1.1,.046);
  }
  const splats=air.finish(arena);
  gates.position.set(39,47,-300);
  const sky=cosmos(scene,0x063476);
  const perf=batch(gates);
  const swirl=new T.ShaderMaterial({side:T.BackSide,uniforms:{u:{value:0}},
    vertexShader:`varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:noise+`varying vec3 p;uniform float u;
      void main(){
        // Local cylinder axis is Y. Anchor the filaments in tunnel space.
        vec2 d=normalize(vec2(p.x,-p.z));
        float z=p.y+143.,a=atan(d.y,d.x),time=u-48.;
        float unwind=smoothstep(48.86,49.59,u);
        float bend=(1.-unwind)*(.042*z+sin(z*.049+time*2.1)*.72);
        float x=a-bend+time*1.9;
        vec2 e=vec2(cos(x),sin(x));
        float h=fbm(vec3(e*2.61,z*.032-time*.84));
        float f=n3(vec3(e*24.,z*.074-time));
        float plume=pow(max(0.,h-.18),2.)*(.42+f);
        float jet=n3(vec3(d*86.,z*.015+time*2.61));
        float cloud=smoothstep(48.38,48.89,u)*(1.-smoothstep(48.99,49.46,u));
        float filament=pow(max(0.,sin(x*3.+h*6.+z*.023)),11.)*h;
        vec3 col=vec3(.002,.006,.044)+vec3(.003,.035,.37)*(.33+2.8*plume);
        col+=vec3(.081,.084,.53)*filament*(1.+unwind);
        float arms=.5+.5*sin(4.*x+6.*h+z*.031);
        col+=cloud*vec3(.29,.59,.98)*(.16+.84*pow(arms,2.))*smoothstep(.28,.77,h+.28*f);
        col+=vec3(.38,.27,1.23)*pow(jet,8.)*(1.+unwind*2.);
        col+=vec3(.59,.05,.46)*pow(f,6.)*smoothstep(48.5,49.26,u);
        col+=vec3(.86,.56,1.18)*smoothstep(49.64,50.14,u)*(.39+h);
        gl_FragColor=vec4(col,1.);
      }`});
  for(let i=0;i<10;i++){
    const a=i*TAU/9,x=i===9?0:Math.cos(a)*38,y=i===9?0:Math.sin(a)*38;
    if(i===9)orb(gates,lit(0x6e9cff,4),x,y,-286,9,9,4);add(gates,new T.CylinderGeometry(9.6,9.6,287,52,1,true),lit(0x060f28),x,y,-143).rotation.x=-1.57;hoop(gates,rib,11.3,2.25,x,y);
    hoop(gates,blue,9.55,.23,x,y,1.41);
    hoop(gates,blue,12,.16,x,y,2.16);
    add(gates,new T.CylinderGeometry(9.36,9.31,287,54,1,true),swirl,x,y,-143).rotation.x=-1.57;
    for(let j=0;j<75;j++){
      const b=j*TAU/75;
      perf(color(j%6?0x64dfff:0xff8a34,rng()**2*4),x+Math.cos(b)*11.2,y+Math.sin(b)*11.2,2.3,1.14,.33,.19,b);
    }
  }
  perf.done();
  const comet=ship(scene);comet.scale.setScalar(.53);
  const wake=group(comet);
  for(let side of [-1,1]){
    const exhaust=lit(0x288dff,2.67);
    exhaust.transparent=true;exhaust.opacity=.53;exhaust.blending=T.AdditiveBlending;
    orb(wake,exhaust,side*1.66,.16,24,.092,.11,22);
  }
  // Arena, exit causeway and the ten wormholes are one world. All coordinates
  // here are world-space, so the gate cluster can be seen down the open roof.
  const shots=[
    [43.29,6,29,103,1,15,-4,-.14,53],[43.9,3,25,74,0,15,0,-.04,43],
    [44.6,0,25,63,-2,16,-3,-.025,44],[45.1,-7,24,45,0,18,0,.11,47],
    [45.66,3,21,30,0,14,-9,-.085,50],[46.08,14,24,5,16,20,-32,.39,55],
    [46.4,16,26,-43,13,31,-103,.05,59],[46.69,15,31,-104,10,36,-168,-.36,57],
    [46.94,12,34,-156,13,38,-225,-.52,55],[47.19,20,40,-193,39,46,-286,-.23,51],
    [47.44,32,45,-218,42,47,-300,.14,48],[47.92,39,48,-257,39,47,-302,.74,46],
    [48.28,39,47,-298,39,47,-334,1.31,64],[48.77,39.4,46.4,-355,42.2,47,-412,2.74,65],
    [49.1,38.3,47.54,-394,36.4,49,-440,3.6,67],
    [50,39,47,-511,39,47,-550,5.1,75],[50.39,39,47,-569,39,47,-611,5.69,78]
  ];
  const chase=[
    [43.28,16,19,37,-.57],[44.5,6,26,25,-.26],[45.4,11,21,12,.53],[46,8,17,-32,-.52],
    [46.55,17,34,-126,-1.4],[47,24,41,-208,-.58],[47.42,36,47,-259,.3],
    [47.95,39,47,-299,1.1],[48.5,39,47,-384,3.5],[49.13,39,47,-554,5.4],[49.4,39,47,-612,6.1]
  ];
  const fog=scene.fog=new T.FogExp2(0x274161,.008);
  const haze=new SplatBuilder();
  for(let j=0;j<1000;j++){
    const a=rng()*TAU,r=16+rng()*55;
    haze.add(Math.cos(a)*r,Math.sin(a)*r,-12-rng()*52,4,2,9,[.2,.1,a],.016,.11,.54,.073);
  }
  for(let j=0;j<66;j++){
    const v=.35+j*.18;
    haze.add(0,0,-275,v,v,3,[0,0,0],.48,.57,1.69,.149/(1+.057*j));
  }
  const twinkle=haze.finish(gates);
  return {scene,update({camera,t,yaw=0,pitch=0}){
    shoot(camera,track(t,shots),yaw,pitch,.1);
    sky.position.copy(camera.position);
    fog.density=.008*(1-ss(t,46.12,47.26))+.004*(1-ss(t,43.67,44.47));
    arena.visible=t<47.89; // behind even at the limit of free look
    if(arena.visible){ice(t);performer(t);}
    const [x,y,z,roll]=track(t,chase);
    comet.position.set(x,y,z);comet.rotation.set(-.08,.043,roll);
    comet.visible=t<49.4;wake.scale.z=.02+.98*ss(t,45.8,46.68);
    swirl.uniforms.u.value=t;splats(t);twinkle(t,.25+.75*ss(t,49.6,49.96));
  }};
}
