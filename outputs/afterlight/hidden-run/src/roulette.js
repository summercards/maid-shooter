import * as T from 'three';
import {V,TAU,ss,mix,group,color,lit,pbr,orb,box,hoop,wire,batch,lights,track,shoot,noise,cosmos,lettering,add} from './studio.js';
import {SplatBuilder,randomStream} from './gaussian.js';
import {station} from './station.js';
import {ship} from './orbit.js';

export function createRoulette(){
  const {cos,sin}=Math;const scene=new T.Scene(),rnd=randomStream(56),red=group(scene),green=group(scene);
  const sky=cosmos(red,0xb21322);
  lights(scene,1.16,3.41,0xffcab6);
  const metal=pbr(0x393449,.77),chrome=pbr(0x8d7a72,.74),wine=pbr(0x6b0b22,.57),ebony=pbr(0x171222);
  const scarlet=lit(0xef0f26,1.76),pink=lit(0xff3886,2.3),white=lit(0xffc785,3),ultra=lit(0x6ac8ff,4);
  const wheel=group(red),spin=group(wheel),discs=batch(spin,undefined,pbr(0xffffff,.44)),led=batch(spin);
  const order=[0,32,15,19,4,21,2,25,17,34,6,27,13,36,11,30,8,23,10,5,24,16,33,1,20,14,31,9,22,18,29,7,28,12,35,3,26];
  for(let side of [-1,1]){
    const z=22*side;
    for(let r of [37,47,61,71,80]){
      hoop(spin,r===80?chrome:metal,r,r===80?1.6:3,0,0,z);
      hoop(spin,r===61?pink:white,r+.3,.096,0,0,z+3.61);
    }
    for(let j=0;j<37;j++){
      const a=TAU*j/37,c=Math.cos(a),s=Math.sin(a);
      discs(j===0?0x06673f:j%2?0xb2162f:0x1f1321,c*71,s*71,z,17.34,11.61,6.33,a);
      discs(0x5c5047,c*71,s*71,z+.2,17,.17,6.4,a+.081);
      if(side===1){
        const text=lettering(spin,String(order[j]),c*71,s*71,z+3.37,4.12,j%2?0xffc8a7:0xff334b,1.24,.14);
        text.rotation.z=a-1.57;
      }
    }
    for(let j=0;j<360;j++){
      const a=TAU*j/360,c=Math.cos(a),s=Math.sin(a);
      const piece=(mesh,col,r,w,d,y)=>mesh(col,c*r,s*r,z+y,w,r*.016,d,a);
      piece(discs,0x553b42,49,24,4+rnd()*5,0);
      piece(discs,j%3?0x39242f:0x1f1321,81,3+rnd()*5,6+rnd()*6,0);
      for(let k=0;k<7;k++){
        let h=rnd()*8,r=38+24*rnd();
        piece(discs,j%4?0x411f36:0x211621,r,3.4,h,4);
        piece(led,color(k%3?0xff2459:0xffedbf,rnd()**3*1.8),r,.88,.1,4+h*.5+.16);
        if(k<4)piece(led,color(j%6?0xffe9cd:0xff0047,rnd()*1.78),83+rnd(),1,.26,k*1.3-1.7);
      }
    }
  }
  discs.done();led.done();
  const windows=batch(wheel);
  for(let j=0;j<24;j++){
    const a=j*TAU/24,c=Math.cos(a),s=Math.sin(a);
    const mast=group(wheel,39*c,39*s,0);mast.rotation.z=a;
    add(mast,new T.CylinderGeometry(1.3,1.3,44,10),wine).rotation.x=Math.PI/2;
    for(let z=-15;z<=16;z+=10){
      orb(mast,chrome,0,0,z,3,3,3.65);
      add(mast,new T.CylinderGeometry(3.12,3.12,3.91,18),wine,0,0,z).rotation.x=Math.PI/2;
      hoop(mast,scarlet,3.16,.047,0,0,z+2);
    }
    for(let i=0;i<74;i++)windows(color(i%2?0xe06738:0xffd8b2,rnd()),c*38+4*rnd(),s*38+4*rnd(),rnd()*41-20,.086,.06,.48);
  }
  windows.done();
  // Raised concierge tower. The illuminated crown passes on the left.
  const club=group(red,-30,21,37);
  club.rotation.set(.58,-.51,-.61);
  for(const [y,h,r,m] of [[-14,11,7,metal],[-6,8,11,wine],[-1,4,13,ebony]]){
    add(club,new T.CylinderGeometry(r,r,h,60),m,0,y,-11);
    for(let k=0;k<4;k++){
      const band=hoop(club,k===0?chrome:k===3?white:pink,r+.09,k===0?.24:.05,0,y+h*(k-1.6)/4,-11);
      band.rotation.x=Math.PI/2;
    }
  }
  box(club,ebony,0,3.81,-1.27,32,6,2.37);
  for(const y of [.79,6.79])box(club,scarlet,0,y,-.09,32,.094,.17);
  lettering(club,'O7 /24 CASINO',0,4,.21,2.66,0xffbc7b,2.27,.121);
  lettering(club,'OPEN ALL NIGHT',0,1.74,.2,.89,0xff3453,1.73);
  lettering(wheel,'CASINO ZONE',0,46.5,37.13,2.94,0xff3447,2.13);
  lettering(wheel,'JACKPOT',-32,29,24.4,2.8,0xff4b40,3.1).rotation.z=.46;
  const motel=group(red,0,-4,-96),bulbs=batch(motel,new T.SphereGeometry(1,6,5));
  motel.scale.setScalar(.77);
  box(motel,wine,0,0,-3,54,14,3.2);
  for(let i=0;i<2300;i++){
    const x=(rnd()-.5)*53,y=(rnd()-.5)*13.85;
    bulbs(color(i%2?0xce5fff:0xfca7ff,.8+rnd()**7*4.84),x,y,-1,.106,.106,.1);
  }
  for(let i=-8;i<=8;i++){
    box(motel,metal,i*3,0,-1.38,.12,15,.22);
    box(motel,pink,i*3,0,-1.09,.053,14,.14);
  }
  bulbs.done();
  lettering(motel,'MOTEL',0,0,.26,9.9,0xff59ad,3.86,.185);
  lettering(motel,'MOTEL',0,0,1.02,9.9,0x39092d,1.7,.079);
  lettering(motel,'HOURLY RATES',-16,9,0,2.3,0xff7192,3.76,.132);
  lettering(motel,'COUPLES',9,9,-2,2.27,0xff4a65,3.8);
  lettering(motel,'ADULTS ONLY',0,-28,1,2.33,0xff638c,3.65,.129);
  const side=group(motel,-45,-7,-10);side.rotation.y=.59;
  lettering(side,'VIBRATING',0,8,0,2.64,0xfe254b,4.8);
  lettering(side,'BEDS',5,4,0,3.4,0xfe254b,4.8);
  lettering(motel,'FREE WIFI',42,-22,-1,3.17,0xff154b,3.55);
  wire(side,pink,.22,[[-8,-5,0],[-2,-2,0],[8,-2,0],[3,-6,0],[-8,-5,0],[-8,-8,0],[3,-9,0],[8,-5,0],[8,-2,0]]);
  wire(side,lit(0x30ff6f,4),.19,[[-10,4,0],[-7,1,0],[-6,3,0],[-5,2,0],[-3,4,0]]);
  for(const s of [-1,1]){
    wire(motel,pink,.183,[[0,-7.2,2],[s*2,-6.39,2],[s*6.1,-8.8,2],[s*4.72,-10.41,2],[0,-11.21,2]]);
    wire(motel,white,.119,[[0,-8.75,2.1],[s*2.3,-8.92,2.1],[s*5.79,-8.74,2.1]]);
  }
  wire(motel,lit(0xf1f5ff,5.62),.283,[[-5,-26,2],[-4,-20,2],[-1.1,-17,2],[-2.17,-15,2],[-3,-18,2],[-.6,-15,2],[-.5,-10,2],[-.04,-8.52,2],[.73,-10.8,2],[.61,-14.5,2],[3.6,-18,2],[2,-22,2],[2,-26,2]]);
  const ships=[ship(red),ship(red),ship(red)];
  // The linked school planets are already in the same physical volume as the motel.
  // The flight bends upward along this axis and clears the near planet's north pole.
  const incline=.934,origin=V(-7,13,-89);
  green.position.copy(origin);green.rotation.x=incline;
  const world=(a,b,c)=>V(a,b,c).applyAxisAngle(V(1,0,0),incline).add(origin).toArray();
  const sphereMaterial=new T.ShaderMaterial({
    vertexShader:`
      varying vec3 p,v,n;
      void main(){
        vec4 pos=modelViewMatrix*vec4(position,1.);
        v=-pos.xyz;n=normalMatrix*normal;p=position;
        gl_Position=projectionMatrix*pos;
      }`,
    fragmentShader:noise+`
      varying vec3 p,v,n;
      void main(){
        vec3 N=normalize(n),P=normalize(p),V=normalize(v);
        vec3 ray=normalize(vec3(.61,.62,-.66));
        float incidence=max(0.,dot(ray,N));
        float rim=pow(1.-max(0.,dot(V,N)),3.);
        float ground=fbm(P*4.1);
        float clouds=fbm(P*14.+ground*3.7);
        float gridX=abs(sin(atan(P.x,P.z)*96.)),gridY=abs(sin(P.y*153.));
        float block=step(.91,gridX)+step(.78,gridY);
        vec3 base=mix(vec3(.008,.019,.047),vec3(.046,.086,.136),ground);
        vec3 col=base*(.052+.029*block+.38*clouds)*(1.+incidence*3.);
        col+=pow(incidence,3.)*vec3(.02,.377,.77)*(.84+clouds*.81);
        col+=vec3(.18,.451,.932)*rim*(.24+incidence*3.8);
        col+=vec3(.53,.64,.936)*smoothstep(.71,.981,incidence);
        col+=vec3(.143,.241,.511)*pow(max(0.,dot(reflect(-V,N),ray)),37.);
        gl_FragColor=vec4(col,1.);
      }`
  });
  const districts=[
    [-13,-10,-124,12.05],[-11,-34,-122,4.77],[20,-8,-116,9.83],
    [15,-28,-125,7.04],[29,13,-122,7.83],[47,10,-117,5.51],
    [64,-7,-126,11.9],[84,13,-136,9.7],[88,-34,-126,11.05],
    [28,29,-132,4.47],[57,36,-137,8.21],[70,28,-141,3.91],
    [18,-11,-153,5.71],[37,-19,-166,7.74],[60,-15,-171,9.61],
    [-39,-23,-178,6.83],[19,-19,-177,3.63],[45,-25,-195,9.6]
  ];
  const night=lit(0x0b182a),trim=lit(0x257eca,1.1);
  const cityLights=batch(green),caps=batch(green,undefined,pbr(0x626877,.63));
  const cities=[];
  for(let i=0;i<districts.length;i++){
    const [x,y,z,r]=districts[i],g=group(green,x,y,z);
    const planet=orb(g,sphereMaterial,0,0,0,r,r,r);cities.push(planet);
    const arcs=group(g);arcs.rotation.set(-.66+rnd()*.81,rnd()*3,.41+rnd()*.27);
    for(const offset of [-.124,.094]){
      hoop(arcs,night,r*.999,r*.0137,0,0,offset*r);
      hoop(arcs,trim,r*1.009,.016,0,0,offset*r,rnd()*3.5+1.5);
    }
    const count=i===0?4500:790;
    for(let j=0;j<count;j++){
      const a=rnd()*TAU,b=rnd()*1.798,clr=color(j%7===0?0xffd795:j%2?0x84bfff:0x6595e3,rnd()**3*1.512);
      const h=.128+rnd()**6*(i===0?.94:.23),rad=r+Math.min(.144,h*.53);
      const px=x+cos(a)*sin(b)*rad,py=y+sin(a)*sin(b)*rad,pz=z+cos(b)*rad;
      if(j%5===0)caps(0x48527e,px,py,pz,.128,.098,h,a,0,b);
      cityLights(clr,px,py,pz,.027+rnd()*.041,.041,.042,a);
    }
  }
  cityLights.done();caps.done();
  const guideRings=batch(green,new T.TorusGeometry(1,.048,6,28),pbr(0xffffff,.42));
  const rail=new T.ShaderMaterial({
    transparent:true,blending:T.AdditiveBlending,depthWrite:false,
    uniforms:{clock:{value:0}},
    vertexShader:`
      varying vec3 N,V;varying vec2 U;
      void main(){vec4 p=modelViewMatrix*vec4(position,1.);V=-p.xyz;N=normalMatrix*normal;U=uv;gl_Position=projectionMatrix*p;}`,
    fragmentShader:`
      varying vec3 N,V;varying vec2 U;uniform float clock;
      void main(){
        float f=pow(1.-max(0.,dot(normalize(N),normalize(V))),1.75);
        float fiber=.41+.17*sin(U.y*211.+U.x*23.+clock*3.3);
        float pulse=pow(max(0.,sin(U.x*19.-clock*12.)),11.);
        gl_FragColor=vec4(.039,.48,1.,(.17+f*.87+fiber*.36+pulse*.21));
      }`
  });
  for(const [i,j] of [[0,1],[0,2],[1,3],[2,3],[2,4],[4,5],[4,9],[3,6],[5,6],[6,7],[6,8],[7,8],[5,10],[10,11],[11,7],[9,10],[2,12],[12,13],[13,14],[12,16],[16,17],[14,17]]){
    const a=districts[i],b=districts[j],src=V(...a),dst=V(...b),dir=dst.clone().sub(src).normalize();
    const p=src.addScaledVector(dir,a[3]*.945),q=dst.addScaledVector(dir,-b[3]*.945);
    const path=new T.LineCurve3(p,q);
    const radius=Math.min(a[3],b[3])*.215;
    add(green,new T.TubeGeometry(path,8,radius,18,false),rail);
    const length=p.distanceTo(q),frames=Math.max(3,Math.ceil(length/2.8)),rotation=new T.Euler().setFromQuaternion(new T.Quaternion().setFromUnitVectors(V(0,0,1),dir),'ZXY');
    for(let k=1;k<frames;k++){
      const pt=p.clone().lerp(q,k/frames);
      const r=radius*(k===1||k===frames-1?1.21:1.027);
      guideRings(k%3?0x5db8e1:0x184081,pt.x,pt.y,pt.z,r,r,r*1.63,rotation.z,rotation.y,rotation.x);
    }
    for(const c of [p,q]){
      const rim=hoop(green,trim,radius*1.12,.067,...c.toArray());
      rim.quaternion.setFromUnitVectors(V(0,0,1),dir);
    }
    for(let j=0;j<3;j++){
      const axis=V(0,radius*.681,0).applyAxisAngle(dir,TAU*j/3);
      wire(green,trim,.035,[p.clone().add(axis).toArray(),q.clone().add(axis).toArray()],4);
    }
  }
  guideRings.done();
  // Shield and type occupy actual space. They cross overhead as the eye skims the globe.
  const crest=group(green,-9.4,15.22,-121.4);
  crest.rotation.z=.067;crest.rotation.y=-.49;
  const blue=lit(0x3f98ff,3.87);
  for(const s of [-1,1]){
    const outline=[[0,8.7,.42],[s*3.2,7.1,.41],[s*6.3,7.32,.4],[s*6.27,4.31,.35],[s*6.77,3.18,.34],[s*5.32,1.79,.3],[s*5.43,-1.65,.3],[s*4.92,-3.72,.3],[s*2.14,-5.16,.3],[0,-5.87,.3]];
    wire(crest,blue,.235,outline);
    wire(crest,ultra,.061,outline.map(([x,y,z])=>[x*.939,y*.93,z+.17]));
  }
  lettering(crest,'L',0,1.06,.69,6.864,0xccffff,5.12,.174);
  [...'LUDUS'].forEach((letter,i)=>{
    const a=(i-2)*.286;
    const text=lettering(crest,letter,11.14*sin(a),-10.156*cos(a),.42,2.621,0xcbdfff,3.79,.17);
    text.rotation.z=a;
  });
  const tickStation=station(spin,wheel,club,motel,red,green);
  const lanes=batch(green);
  for(const s of [-1,1]){
    const rails=[[s*170,26,-213],[s*93,20,-159],[s*57,8,-145],[s*30,4,-144],[s*13,1,-165],[s*6,1,-212]];
    const curve=new T.CatmullRomCurve3(rails.map(a=>V(...a)));
    add(green,new T.TubeGeometry(curve,99,.116,6,false),lit(0x2453c9,.91));
    for(let i=0;i<330;i++){
      const p=curve.getPointAt(i/330);
      lanes(color(i%3?0x7bacff:0xff9567,rnd()**3*2.49),p.x,p.y+.173,p.z,.15,.107,.31);
    }
  }
  lanes.done();
  const traffic=batch(red),streets=batch(red,undefined,pbr(0xffffff,.53));
  for(let i=0;i<760;i++){
    const left=i%2===0?-1:1,x=left*(28+rnd()*114),z=-112+rnd()*120,y=-43+rnd()*90;
    const r=.31+rnd()*1.37;
    const bank=.53*sin(i*2),heading=-left*.61;
    streets(i%3?0x272338:0x423a43,x,y,z,r*1.74,r*.49,r*2.5,bank,heading,.09);
    streets(0x132443,x,y+r*.29,z,r*1.13,r*.41,r*1.52,bank,heading,.09);
    for(const side of [-1,1])streets(0x85505e,x+side*.74*r,y+side*r*.54*bank,z,r*.23,r*.58,r*2.11,bank,heading,.09);
    for(const s of [-1,1])traffic(color(i%2?0x94baff:0xff4e46,1.2+rnd()*2.3),x+s*.61*r,y+.16*r,z+1.17*r,.21*r,.094*r,.41*r);
  }
  for(let j=0;j<210;j++){
    const x=rnd()*80-40,y=rnd()*61-33,z=-106-rnd()*12;
    streets(j%2?0x2a1626:0x120f19,x,y,z,.31+1.1*rnd(),.35+2.9*rnd(),8);
    for(let k=0;k<5;k++)traffic(color(j%4?0xed278b:0xffab91,rnd()**2*2),x+.13*k,y,z+4.1,.077,.27,.07);
  }
  streets.done();traffic.done();
  const haze=new SplatBuilder();
  for(let j=0;j<5600;j++){
    const a=rnd()*TAU,r=115+rnd()*180,s=.74+14*rnd()**3;
    haze.add(r*Math.cos(a),r*Math.sin(a),rnd()*280-122,s*1.5,s,s,[0,0,a],.143,.011,.024,.12);
  }
  for(let i=0;i<1500;i++){
    const a=rnd()*TAU,r=rnd()**.6,side=i%2?1:-1;
    const x=-28+(rnd()-.5)*98,y=6+sin(a)*r*104,z=side*(237+cos(a)*r*83);
    const s=1.24+9.18*rnd()**2,l=.19+rnd()**5;
    haze.add(x,y,z,s,s*1.45,s,[.42,0,a],l*.42,l*.037,l*.091,.16);
  }
  const fog=haze.finish(red);
  // Red particles linger behind the inclined transit network during the climb.
  const tail=new SplatBuilder(),dust=randomStream(19182);
  for(let i=0;i<630;i++){
    const a=dust()*TAU,r=dust()**.64*92,z=-193-dust()*113,s=3+dust()**2*23;
    const x=94+r*cos(a)+.15*(z+215),y=-71+r*sin(a)*.63+.39*(x-94);
    tail.add(x,y,z,s*1.5,s*.65,s*.84,[.23,.18,.52],.082+dust()*.064,.003,.013,.046);
  }
  const redDust=tail.finish(green);
  // All points and look targets belong to this one world; a single Hermite curve
  // carries the dolly, aim, roll and lens through both systems without a cut.
  const path=[
    [62.12,-422,-64,152,16,6,0,-.02,48],
    [62.85,-370,-57,156,11,4,0,-.188,46],
    [63.47,-310,-52,143,8,5,0,-.362,45],
    [64.34,-208,-44,109,6,5,2,-.664,44],
    [65.08,-122,-34,66,8,7,6,-.864,45],
    [65.8,-57,-17,49,15,24,16,-.934,47],
    [66.48,-3,-8,48,32,30,24,-.898,47],
    [67.09,26,2,52,42,34,27,-.684,52],
    [67.8,41,21,52,22,34,21,-.136,55],
    [68.51,32,17,45,4,19,4,.684,61],
    [69.03,18,11,35,-1,5,-10,1.237,58],
    [69.73,4,1,13,4,-15,-70,1.079,48],
    [70.4,-2,-6,-11,1,-16,-96,.557,44],
    [71.15,-5,-10,-34,-6,-12,-96,.214,47],
    [71.81,-8,-11,-49,-5,-12,-96,.068,52],
    [72.26,-10,-9,-59,-4,-8,-96,-.129,54],
    [72.62,-9,-5,-71,-4,6,-106,-.38,60],
    [72.93,-8,6,-84,-6,32,-113,-.54,66],
    [73.25,...world(0,-2,-18),...world(1,-13,-92),-.444,62],
    [73.69,...world(-1,-1.7,-51),...world(-1,-6,-121),-.24,53],
    [74.03,...world(-5.6,0,-78),...world(-9,1,-136),-.136,51],
    [74.38,...world(-13.9,1.6,-103),...world(-12,-5,-156),-.053,54],
    [74.56,...world(-18,3.3,-117),...world(-14,0,-159),.016,52],
    [74.85,...world(-15,6,-139),...world(-10,5,-197),.07,46],
    [75.23,...world(-11,8,-166),...world(-6,7,-225),.12,44]
  ];
  // Lead flyer banks above the plaque and peels away as the camera descends.
  const guide=[
    [61.84,-179,-76,106],[64,-91,-27,86],[65.31,-34,-15.8,45],[66.02,5.1,7.2,39.4],
    [66.5,27.6,19.3,37.32],[67,36.9,25.4,39.4],[67.46,34.1,30.1,39.7],
    [67.95,27.7,26.6,39.52],[68.42,23.3,16.9,37.8],[68.77,19.7,10.8,33.1],
    [69.03,14.1,4.9,27.9],[69.54,3.4,-16.1,3.1],[70.6,-17,-27,-68],
    [71.48,-71,-25,-134],[72.9,-172,-38,-221]
  ];
  ships[0].scale.setScalar(1.23);
  for(let i=1;i<ships.length;i++)ships[i].scale.setScalar(.48);
  return {scene,update({camera,t,yaw=0,pitch=0}){
    const skyTint=sky.material.uniforms.tint.value;
    skyTint.set(0x7f1426).lerp(color(0x541535),ss(t,72.5,73.36)).lerp(color(0x083ea8),ss(t,73.25,74.87));
    redDust(t,ss(t,72.11,72.91)*(1-ss(t,73.3,74.14)));
    tickStation(t);spin.rotation.z=.074*t;wheel.rotation.z=-.34;
    shoot(camera,track(t,path),yaw,pitch);
    sky.position.copy(camera.position);
    fog(t,1-ss(t,72.58,73.34));
    rail.uniforms.clock.value=t;
    green.position.y=origin.y+675*(1-ss(t,71.92,73.61));
    green.position.z=origin.z+770*(1-ss(t,71.37,72.71));
    green.position.x=origin.x+66*(1-ss(t,72.69,73.79));
    for(let i=0;i<cities.length;i++)cities[i].rotation.y=.073*t+i;
    ships.forEach((s,i)=>{
      const k=t+i*.46,p=track(k,guide),next=track(k+.023,guide);
      s.position.set(p[0]-i*2.7,p[1]+i*3.37,p[2]+i*.97);
      s.quaternion.setFromUnitVectors(V(0,0,-1),V(next[0]-p[0],next[1]-p[1],next[2]-p[2]).normalize());
      s.rotateZ(.661*Math.sin(k*3.31)+Math.PI*.41*i);
    });
  }};
}
