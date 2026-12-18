import * as T from 'three';
import {V,TAU,group,lit,pbr,orb,box,hoop,wire,add,noise} from './studio.js';
import {loft,spar,press} from './metalwork.js';
import {randomStream} from './gaussian.js';

// Helmet, jersey, articulated gloves, two independent skate chains and stick.
// Joint-local geometry is shared by the two teams on the rink.
export function makeSkater(blue=false,away=false){
  const body=new T.Group(),clock={value:0},rand=randomStream(1421);
  function surface(hex,k){
    if(!blue)return pbr(hex,.19,.57);
    return new T.ShaderMaterial({
      transparent:true,depthWrite:false,blending:T.AdditiveBlending,
      uniforms:{clock,gain:{value:k}},
      vertexShader:`varying vec3 v,n,p;
        void main(){
          vec4 w=modelViewMatrix*vec4(position,1.);
          v=w.xyz;n=normalMatrix*normal;p=(modelMatrix*vec4(position,1.)).xyz;
          gl_Position=projectionMatrix*w;
        }`,
      fragmentShader:noise+`
        varying vec3 v,n,p;uniform float gain,clock;
        void main(){
          float rim=pow(1.-abs(dot(normalize(v),normalize(n))),1.9);
          float wave=.44+.56*pow(.5+.5*cos(p.y*5.4-clock*4.),2.);
          float bits=smoothstep(.59,.84,n3(p*3.8+clock*.4));
          float scan=.68+.32*sin(p.y*45.+clock*3.);
          float glow=(.036+.57*rim+.37*bits)*gain*scan;
          gl_FragColor=vec4(mix(vec3(.009,.58,1.28),vec3(.18,1.32,1.84),rim)*glow,wave*.45+.45);
        }`
    });
  }
  const team=surface(away?0x184699:0xb1132c,1.15),white=surface(0xe6f0ff,2.42),
        black=surface(0x111926,.48),steel=surface(0x8aa7b1,1.8),skin=surface(0xa27155,.9);
  function finish(node){
    press(node);
    if(!blue)return;
    const pts=[];
    for(const m of node.children){
      const pos=m.geometry.attributes.position;
      for(let j=0;j<pos.count;j+=3){
        const a=V().fromBufferAttribute(pos,j),b=V().fromBufferAttribute(pos,j+1),c=V().fromBufferAttribute(pos,j+2);
        let n=Math.floor(rand()+b.sub(a).cross(c.sub(a)).length()*820);
        for(let i=0;i<n;i++){
          const d=Math.sqrt(rand()),f=rand();
          const p=a.clone().multiplyScalar(1-d);
          p.addScaledVector(b.fromBufferAttribute(pos,j+1),d*(1-f));
          p.addScaledVector(c.fromBufferAttribute(pos,j+2),d*f);
          pts.push(p.x,p.y,p.z);
        }
      }
    }
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(pts,3));
    const dots=new T.Points(geo,new T.PointsMaterial({color:0x73faff,size:.058,transparent:true,opacity:.32,depthWrite:false,blending:T.AdditiveBlending}));
    node.add(dots);
  }
  const torso=group(body,.0,1.03,0);
  // The jersey flares at the elbows and over the protective hip pads.
  const jersey=loft(torso,team,[[-.22,.267,.185],[-.182,.262,.175],[-.064,.219,.151],[.153,.227,.17],[.32,.31,.181],[.407,.295,.164],[.491,.149,.133]],.82,24);
  jersey.rotation.x=-Math.PI/2;
  for(const y of [-.164,-.122,.327]){
    const band=hoop(torso,white,1,y===-.122?.036:.083,0,y);
    band.rotation.x=Math.PI/2;band.scale.set(y<0?.25:.309,y<0?.18:.178,.22);
  }
  orb(torso,black,0,.476,.02,.133,.092,.124);
  for(const s of [-1,1]){
    orb(torso,white,s*.273,.359,0,.162,.137,.173);
    spar(torso,black,[s*.099,.432,.125],[0,.34,.175],.02);
    for(let j=0;j<4;j++)spar(torso,white,[-.046,.371+j*.014,.17],[.046,.378+j*.014,.17],.004);
  }
  hoop(torso,white,.089,.012,0,.16,.173);
  spar(torso,white,[-.04,.114,.186],[.041,.205,.186],.012);
  finish(torso);
  const head=group(torso,0,.583,.07);
  orb(head,skin,0,.021,.021,.139,.174,.14);
  orb(head,away?team:black,0,.102,-.009,.18,.146,.19);
  orb(head,team,0,.086,.135,.155,.029,.078);
  for(const s of [-1,1]){
    orb(head,team,.145*s,.008,-.02,.037,.099,.099);
    orb(head,steel,.177*s,.016,-.008,.009,.024,.023);
    for(let j=0;j<4;j++)orb(head,steel,s*(.036+.024*j),.225-j*.007,-.016,.007,.009,.049);
    wire(head,white,.008,[[s*.158,.057,.05],[s*.137,-.061,.159],[s*.062,-.131,.162],[0,-.145,.127]]);
  }
  for(let i=0;i<4;i++){
    const h=.058-i*.043;
    wire(head,steel,.0065,[[-.155,h,.067],[-.124,h,.157],[0,h,.205],[.124,h,.157],[.155,h,.067]]);
  }
  for(let i=-2;i<=2;i++)spar(head,steel,[i*.041,.06,.205-Math.abs(i)*.011],[i*.041,-.099,.181-Math.abs(i)*.011],.006);
  finish(head);

  function sleeve(node,a,b,r1,r2,m){
    const d=V(...b).sub(V(...a)),len=d.length();
    const part=loft(node,m,[[0,.8*r1,.83*r1],[len*.14,r1,r1],[len*.76,r2*1.09,r2*.97],[len,r2*.92,r2*.91]],.87,14);
    part.position.set(...a);part.quaternion.setFromUnitVectors(V(0,0,1),d.normalize());
  }
  const arms=group(torso),stickA=V(-.54,.222,.49),stickB=V(1.25,-1.394,.593);
  for(const s of [-1,1]){
    const shoulder=[s*.295,.334,0],elbow=[s*.488,s===1?.032:.097,.165],grip=stickA.clone().lerp(stickB,s===1?.384:.083).toArray();
    sleeve(arms,shoulder,elbow,.145,.108,team);orb(arms,black,...elbow,.115,.119,.11);
    sleeve(arms,elbow,grip,.115,.093,team);
    for(let k=1;k<=2;k++){
      const at=f=>V(...elbow).lerp(V(...grip),f).toArray();
      spar(arms,white,at(k*.155),at(k*.155+.066),.116);
    }
    orb(arms,black,...grip,.117,.098,.097);
    for(let i=0;i<4;i++)orb(arms,i===0?white:team,grip[0]-.053+i*.038,grip[1]-.014,grip[2]+.072,.022,.068,.038);
  }
  spar(arms,steel,stickA.toArray(),stickB.toArray(),.024,.031);
  for(let i=0;i<9;i++)spar(arms,i%2?team:white,stickA.clone().lerp(stickB,i*.008).toArray(),stickA.clone().lerp(stickB,i*.008+.008).toArray(),.026);
  wire(arms,white,.039,[stickB.toArray(),[1.31,-1.412,.59],[1.66,-1.346,.48]]);
  finish(arms);

  for(const s of [-1,1]){
    const leg=group(body,.127*s,.936,0);
    const knee=s===1?[.187,-.301,.312]:[-.265,-.327,-.091],boot=s===1?[.061,-.786,.04]:[-.716,-.515,-.408];
    sleeve(leg,[0,0,0],knee,.165,.14,black);
    sleeve(leg,knee,boot,.125,.089,team);
    orb(leg,team,...knee,.151,.14,.15);
    for(let j=0;j<3;j++){
      const at=f=>V(...knee).lerp(V(...boot),f).toArray();
      spar(leg,j===1?black:white,at(.28+.086*j),at(.335+.086*j),.125-.004*j);
    }
    const shoe=group(leg,...boot);shoe.rotation.y=s*.72;shoe.rotation.z=s<0?-.35:.07;
    loft(shoe,black,[[-.137,.067,.098,0,.04],[-.042,.091,.134,0,.05],[.036,.091,.084,0,.002],[.154,.081,.057,0,-.025],[.207,.051,.043,0,-.034]],.68,16);
    for(let k=0;k<6;k++)spar(shoe,white,[-.055,.126-k*.018,k*.019],[.055,.116-k*.018,.012+k*.019],.006);
    for(const k of [-.085,.119])box(shoe,white,0,-.104,k,.042,.062,.069);
    wire(shoe,steel,.012,[[0,-.124,-.176],[0,-.141,-.083],[0,-.14,.14],[0,-.107,.238]]);
    finish(leg);
  }
  body.userData.glide=t=>{
    clock.value=t;
    torso.rotation.set(.27+.075*Math.sin(t*5.4),.24*Math.sin(t*4.3),-.19+.052*Math.sin(t*4.8));
    head.rotation.set(-.24,-.41+.29*Math.sin(t*3.59),.19);
    arms.rotation.y=.36*Math.sin(t*4.3+.32);
    body.children[1].rotation.z=.11*Math.sin(t*4.2);
    body.children[1].rotation.x=.19*Math.cos(t*4.2);
  };
  return body;
}
