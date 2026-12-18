import * as T from 'three';
import {TAU,group,color,box,orb,lit,pbr,batch,hoop,lettering,noise,add} from './studio.js';
import {randomStream} from './gaussian.js';
import {spar,press} from './metalwork.js';
import {makeSkater} from './rink-skater.js';

export function iceSurface(arena){
  const clock={value:0};
  const rink=new T.ShaderMaterial({uniforms:{clock},
    vertexShader:`varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:noise+`varying vec3 p;uniform float clock;
      void main(){
        vec2 uv=p.xz;
        float scuff=fbm(vec3(p.xz*.39,2.));
        float marks=0.;
        for(int i=0;i<7;i++){
          float j=float(i);
          vec2 f=uv+26.*sin(vec2(j*36.,j*12.3));
          float q=length(f)+.44*scuff;
          marks+=pow(max(0.,sin(q*51.+j*1.53)),43.)*smoothstep(.39,.87,n3(vec3(f*.4,j)));
        }
        float reflection=pow(.5+.5*cos(p.z*.69+.65*scuff),17.)*smoothstep(2.,14.,abs(uv.x));
        float logo=abs(length(uv)-4.85);
        vec3 ice=vec3(.35,.47,.62)+scuff*.41+marks*.109;
        ice+=vec3(.55,.81,1.)*reflection;
        ice+=vec3(.1,.23,.29)*exp(-.023*dot(uv,uv));
        ice*=.89+.13*cos(clock*1.04+p.x*.14);
        ice=mix(ice,vec3(.16,.25,.44),.74*(1.-smoothstep(.03,.18,logo)));
        gl_FragColor=vec4(ice,1.);
      }`});
  add(arena,new T.BoxGeometry(32,.5,76),rink,0,-.24);
  const trim=pbr(0x33435e),white=lit(0xf7faff,.78),goal=lit(0xa92836,.86),line=lit(0x4e78bf,.8);
  const details=group(arena);
  for(let i=-1;i<=1;i++)box(details,i?line:goal,0,.018,12*i,32,.03,.16);
  for(const s of [-1,1]){
    box(details,white,s*16,.57,0,.26,1.16,76);
    box(details,line,s*16,1.17,0,.27,.07,76);
    for(let i=0;i<32;i++)box(details,trim,s*16,1.71,i*2.4-37,.077,1.5,.071);
    for(const i of [-1,1]){
      hoop(details,goal,4.1,.061,i*7.6,.035,s*26).rotation.x=1.57;
      orb(details,goal,i*7.6,.041,s*26,.36,.016,.36);
    }
    box(details,goal,0,.036,s*33,32,.018,.11);
    box(details,white,0,.65,s*37,32,1.3,.15);
    for(const i of [-1,1])spar(details,goal,[i*1.22,0,s*33],[i*1.22,1.56,s*33],.067);
    spar(details,goal,[-1.22,1.56,s*33],[1.22,1.56,s*33],.068);
    for(let i=-10;i<=10;i++)spar(details,white,[i*.122,1.56,s*33],[i*.122,0,s*34.09],.017,.017,4);
    for(let i=0;i<10;i++)spar(details,white,[-1.22,i*.156,s*(34.09-i*.109)],[1.22,i*.156,s*(34.09-i*.109)],.012,.012,4);
  }
  press(details);
  const teams=[makeSkater(false,false),makeSkater(false,true)];
  teams.forEach((s,i)=>{s.userData.glide(i+.1);press(s)});
  const players=Array.from({length:10},(_,i)=>{
    const o=teams[i%2].clone();o.scale.setScalar(.98);arena.add(o);
    return o;
  });
  const puck=add(arena,new T.CylinderGeometry(.128,.128,.054,12),trim);
  return t=>{
    clock.value=t;
    players.forEach((o,i)=>{
      const a=t*1.58+i*2.78,e=i%2?1:-1;
      o.position.set(Math.sin(a)*3.45+Math.cos(i*13.87)*6,.046,(i-4.5)*5.82+4*Math.sin(t+i)*e);
      o.rotation.y=Math.atan2(Math.cos(a)*5.45,4*Math.cos(t+i)*e);
      o.rotation.z=Math.sin(a*2)*.055;
    });
    puck.position.set(3*Math.sin(t*3.9),.066,17*Math.sin(t*1.02));
  };
}

export function iceShow(arena){
  const ring=group(arena,0,12.17,-5),cold=lit(0x97edff,1.9),metal=pbr(0x445265),
        red=lit(0xc63653,.88),dark=pbr(0x142439),ivory=lit(0xf3fdff,1.64);
  // Open suspended marquee with curved, backlit housings on its inner and outer faces.
  for(const h of [-2.72,-2.43,2.39,2.76]){
    hoop(ring,Math.abs(h)>2.56?ivory:metal,10.9,.121,0,h,0).rotation.x=Math.PI/2;
    hoop(ring,cold,10.13,.079,0,h,0).rotation.x=Math.PI/2;
  }
  for(let j=0;j<12;j++){
    const angle=TAU*j/12,tile=group(ring);tile.rotation.y=angle;
    for(const x of [-2.73,2.73])box(tile,metal,x,0,10.38,.11,5.36,.61);
    box(tile,j%3?red:dark,0,0,10.4,5.57,4.96,.36);
    for(let i=0;i<3;i++)box(tile,cold,0,1.79-i*1.79,10.04,5.49,.069,.102);
    for(const s of [-1,1])box(tile,ivory,s*2.77,0,10.62,.095,5.47,.126);
    if(j%3===0){
      lettering(tile,'CLOUD',0,1.19,10.71,.926,0x8ffaff,2.86,.128);
      lettering(tile,'350',0,-.67,10.74,1.49,0xc4f9ff,2.86,.128);
    }else{
      for(const s of [-1,1])box(tile,ivory,s*.155,.01,10.72,3.8,.19,.14,0,0,0,s*.83);
      hoop(tile,cold,.67,.145,0,.18,10.76);
      for(const s of [-1,1])for(let i=0;i<3;i++)box(tile,cold,s*(.84+.09*i),.52-.22*i,10.71,1.07,.12,.17,0,0,0,s*.36);
    }
    for(let i=0;i<7;i++)for(const s of [-1,1])orb(tile,cold,i*.73-2.14,2.25*s,10.63,.045,.045,.048);
  }
  press(ring);
  const player=makeSkater(true);arena.add(player);player.scale.setScalar(8.61);
  player.position.set(-1.34,15.72,-5);
  return t=>{
    player.userData.glide(t);
    player.rotation.y=.76+1.67*(t-44.91);
    player.position.y=15.31+.26*Math.sin(t*3);
    ring.rotation.y=.62*(t-45);
  };
}

export function facades(arena,gates){
  const rnd=randomStream(1149),frames=batch(arena,undefined,pbr(0xffffff,.39)),tube=batch(arena),glass=batch(arena);
  const spectrum=[0xffab55,0x72fff7,0xe078bd,0xffbdda,0xff735d,0x62a7ff];
  // Projecting sign housings, triangular braces, server bays and viewing suites.
  for(let j=0;j<45;j++){
    const z=55-5*j;
    for(let i=0;i<9;i++){
      const y=i*4.08+5,x=-29.88+5.79*Math.sin(y*.059)+1.12*(rnd()-.5),tint=spectrum[Math.floor(rnd()*6)];
      frames(0x2b3649,x,y,z,5,3.74,4.87);
      glass(color(tint,.013+rnd()**4*.89),x+2.53,y,z,.085,2.91,4.53);
      for(let k=0;k<3;k++)frames(0x142130,x+2.62,y,z-1.71+k*1.42,.123,3.18,.091);
      frames(0x0d121e,x+2.22,y-1.56,z,3.75,.22,4.87);
      tube(color(tint,1.67),x+4.11,y-1.51,z,.082,.059,4.66);
      if(rnd()<.58){
        const dx=4.03+rnd()*2.91;
        frames(0x1a2732,x+dx,y+.18,z,.327,1.35,2.613);
        for(let k=0;k<4;k++)tube(color(tint,.8+rnd()*2.24),x+dx+.18,y+.61-k*.22,z+rnd()*.31,.084,.067+rnd()*.135,.21+rnd()*2);
        tube(color(0xf9fbff,2.4),x+dx+.18,y-.4,z,.074,.151,2.16);
      }
    }
    for(let i=0;i<5;i++){
      const x=27.53-i*1.42,y=7.28+i*7.76;
      for(let k=0;k<9;k++)frames(0x69758c,x,y+k*.656,z,.7,.184,4.91,-.24);
      tube(color(0xfce8de,2.8),x-.29,y-.41,z,.16,.24,4.4);
      for(let k=0;k<3;k++)frames(0x3d434c,x-.15,y-.38,z+1.67*k-1.7,.67,.52,.119);
    }
  }
  frames.done();tube.done();glass.done();
  const collars=batch(gates,undefined,pbr(0xffffff,.47,.28)),beams=batch(gates);
  const letteringRing=group(gates);
  for(let i=0;i<10;i++){
    const ang=i*TAU/9,x=i===9?0:38*Math.cos(ang),y=i===9?0:38*Math.sin(ang);
    for(let j=0;j<56;j++){
      const a=j*TAU/56,c=Math.cos(a),s=Math.sin(a);
      const rad=(mesh,col,r,z,w,h,d)=>mesh(col,x+c*r,y+s*r,z,w,h,d,a);
      rad(collars,j%3?0x51647a:0x152d47,12.65,-.47,2.61,1.3,3.3);
      rad(collars,0x0d1723,13.38,1.34,1.07,1.32,.383);
      rad(beams,color(j%7?0x66dbff:0xff9135,3.3),13.59,1.56,.57,.116,.08);
      rad(collars,0x475461,9.86,1.09,.84,.95,.32);
      for(let k=0;k<3;k++)rad(beams,color(0x19a4fe,.27+k*.43),9.53,-.96-k*.85,.144,.56,.46);
    }
    const name='SECTOR '+(i===9?'1':String(i+2));
    for(let j=0;j<name.length;j++){
      if(name[j]===' ')continue;
      const a=(j-(name.length-1)*.5)*.117;
      const c=lettering(letteringRing,name[j],x+Math.sin(a)*15.61,y+Math.cos(a)*15.61,1.9,1.5,i===9?0xa7efff:0x3891d7,i===9?2:.8);
      c.rotation.z=-a;
    }
  }
  collars.done();beams.done();
}
