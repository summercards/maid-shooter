import * as T from 'three'
import {wharf} from './race-quay.js'
import {randomStream} from './gaussian.js'
import {skylineShader} from './race-occlusion.js'

const {sin,cos,PI,abs}=Math
const iron=0x342f2b,steel=0x584e44,paint=0xb39e81,stone=0x8e8374,ash=0x655b50
const brass=0xb5834d,brick=0x864d42,coal=0x24282a,patina=0x47685c
const signs={
  N:[[[0,0],[0,1],[.72,0],[.72,1]]],
  E:[[[.68,1],[0,1],[0,0],[.68,0]],[[0,.52],[.5,.52]]],
  W:[[[0,1],[.14,0],[.39,.72],[.62,0],[.82,1]]],
  Y:[[[0,1],[.38,.48],[.75,1]],[[.38,.48],[.38,0]]],
  O:[Array.from({length:21},(_,i)=>[.35+.35*cos(i*PI*.1),.5+.5*sin(i*PI*.1)])],
  R:[[[0,0],[0,1],[.49,1],[.66,.92],[.69,.76],[.63,.57],[.47,.5],[0,.5]],[[.33,.5],[.72,0]]],
  K:[[[0,0],[0,1]],[[.69,1],[0,.42]],[[.29,.65],[.71,0]]]
}
function rooftop(b,base){
  const w=38,h=18.3,z=12.46
  for(let j=-4;j<=4;j++){
    const x=j*w/8
    b.beam([x,base,z],[x,base+h+2,z],.18,iron)
    b.beam([x,base,z-6.1],[x,base+h+.4,z],.22,iron)
    b.cube(x,base+.61,z-5,1.14,1.22,1.37,ash)
    if(j===4)break
    for(const k of [0,1,2]){
      b.beam([x,base+1+6*k,z],[x+w/8,base+7+6*k,z],.089,steel)
      b.beam([x,base+7+6*k,z],[x+w/8,base+1+6*k,z],.089,steel)
    }
  }
  for(const [j,text] of ['YORK','NEW'].entries()){
    const y=base+2+9*j
    for(const k of [0,3.9,7.6])b.cube(0,y+k,z,w+.6,.26,.43,iron)
    for(let i=0;i<text.length;i++){
      const x=(i-.5*text.length)*9.4+1.52
      const at=([u,v],d)=>[x+u*8.91,y+v*7.83,z+d]
      for(const stroke of signs[text[i]])for(let k=1;k<stroke.length;k++){
        const p=stroke[k-1],q=stroke[k]
        b.beam(at(p,.661),at(q,.661),1.176,0x461f1d,0,.86)
        b.beam(at(p,1.112),at(q,1.112),.85,0x981f16,.84,.23)
        if(k===1||k===stroke.length-1){
          const a=at(k===1?p:q,.62)
          b.cube(...a,1.149,1.07,.87,0x67211c)
        }
      }
    }
  }
  for(const k of [-1,1]){
    b.pole(k*w*.5,base+20,z,.082,2.82,iron)
    b.emit('orb',0xee3221,k*w*.5,base+21.47,z,.19,.26,.19,0,0,0,2.25)
  }
}

// Vary the masonry footprint, not just the height. Raking views from the
// jump show return walls, gallery rails, machinery and receding buttresses.
function office(b,seed,width,depth,floors,family,rand){
  const glass=family===2,brickwork=family===0
  const dy=brickwork?3.32:glass?4.11:3.74
  const c=brickwork?[0x824c3e,0x855a49,0x775048][seed%3]:
    glass?[0x536776,0x747c7e,0x4e6674][seed%3]:
    [0xb8aa98,0xb4a18b,0x857e74,0xbfb8a6,0xa5876e][seed%5]
  const lip=glass?coal:seed%2?stone:ash
  const bays=glass?3.33:brickwork?2.77:3.01
  const tower=family===3||family===4
  const levels=tower?[Math.floor(floors*.53),Math.floor(floors*.29),Math.floor(floors*.12)]:[floors]
  let y=2.66,w=width,d=depth
  for(let i=0;i<levels.length;i++){
    const n=levels[i],h=n*dy,u=Math.round(w/bays),v=Math.round(d/bays)
    b.shell(0,y+h*.5,0,w,h,d,c,u,n,glass?2:brickwork?0:1,rand())
    // The spandrels turn the corner below each mechanical floor.
    b.cube(0,y+h-.66,0,w+.73,.53,d+.81,lip)
    b.cube(0,y+h-.21,0,w+.25,.242,d+.284,c)
    if(!glass&&n>11)for(let j=5;j<n-1;j+=6){
      b.cube(0,y+dy*j,0,w+.327,.496,d+.33,lip)
      b.cube(0,y+dy*j+.24,0,w+.46,.113,d+.484,c)
    }
    for(const side of [-1,1]){
      for(let j=0;j<=u;j+=glass?3:2){
        const x=(j/u-.5)*(w-.52),outer=j===0||j===u
        const z=(d*.5+.088)*side
        b.cube(x,y+h*.5,z,glass?.196:outer?.894:.488,h+(tower?1.17:0),tower?.878:.37,glass?steel:c)
        if(tower)b.cube(x,y+h-.981,z,.76,3.861,1.53,stone)
      }
      if(tower||glass)for(let j=0;j<=v;j+=2){
        const z=(j/v-.5)*(d-.51),x=(w*.5+.1)*side
        b.cube(x,y+h*.5,z,tower?.625:.361,h,tower?.766:.177,glass?steel:c)
      }
    }
    y+=h;w*=family===4?.784:.755;d*=family===4?.755:.711
  }
  if(tower){
    b.cube(0,y+1.6,0,w*1.16,3.26,d*1.31,lip)
    for(let j=0;j<5;j++)b.cube(0,y+3.31+j*.77,0,w*(1.18-j*.09),.76,d*(1.21-j*.08),j%2?c:lip)
    if(family===4){
      for(let j=0;j<4;j++){
        b.pole(0,y+8+j*3.08,0,Math.max(1,w*.336-.83*j),3.2,j%2?patina:lip)
      }
      b.emit('tip',patina,0,y+26,0,w*.225,15,w*.225)
      b.pole(0,y+37.28,0,.328,10.41,iron)
      b.emit('orb',0xfc3b21,0,y+42.697,0,.254,.389,.254,0,0,0,1.84)
    }else for(let j=0;j<6;j++){
      const a=j*PI/3
      b.cube(w*.43*cos(a),y+5.2,d*.43*sin(a),1.7,10.48,1.89,c)
    }
  }else{
    b.cube(0,y+.196,0,width+.873,.427,depth+.82,lip)
    b.cube(-w*.16,y+1.71,-d*.16,w*.427,3.518,d*.48,ash)
    if(!glass&&seed%2){
      b.pole(w*.23,y+3.86,0,1.941,7.754,brick)
      b.pole(w*.23,y+7.61,0,2.104,.451,ash)
    }
  }
  return y
}

export function financialDistrict(group,basis,track){
  const rand=randomStream(168195)
  // A large group of ordinary walk-ups in front of the office district
  // preserves a readable band of roof terraces at the jump crest.
  const towers=[
    [1835,82,32,34,13,0],[1868,83,27,34,19,1],[1899,87,24,32,15,0],
    [1926,75,43,34,17,1],[1960,81,33,33,15,0],[1987,83,36,35,19,3],
    [1825,146,42,47,34,3],[1863,155,47,36,28,1],[1883,140,29,35,36,3],
    [1902,150,32,37,24,3],[1938,165,33,44,29,2],[1960,138,35,34,39,4],
    [2003,162,52,46,25,1],[2037,95,36,35,21,0],[2078,91,40,44,39,2],
    [2118,85,28,33,25,3],[2151,149,45,38,30,3],[2183,161,42,46,30,4],
    [2211,91,34,31,17,0],[2249,84,32,37,26,3],[2294,97,38,43,24,1],
    [2328,83,25,36,17,0],[2360,101,27,33,27,2],[2401,160,45,38,31,3],
    [2433,86,32,35,21,3],[2470,88,34,36,18,0],[2519,94,44,32,28,2],
    [2573,89,38,37,18,0],[2610,136,43,41,25,4],[2666,177,47,38,30,3]
  ]
  for(const [i,[s,x,w,d,n,family]] of towers.entries()){
    const b=group(s,2),matrix=basis(s,x,0,1)
    if(s===1926)matrix.makeRotationY(.338).setPosition(track.at(s,x,-track.height(s)))
    b.set(matrix)
    const h=office(b,i,w,d,n,family,rand)
    if(s===1926)rooftop(b,h)
  }
  wharf(group,basis,office)
  const far=group(2050,2)
  // A continuous secondary shoreline prevents isolated towers in water.
  for(let j=0;j<19;j++){
    const s=1820+j*44
    for(let k=0;k<2;k++){
      const x=232+k*84+rand()*18
      far.set(basis(s,x,0,1))
      const w=22+rand()*21,d=34+rand()*14,n=13+Math.floor(rand()*25)
      far.shell(0,1.81*n,0,w,3.62*n,d,[stone,ash,0x827d78,0x68737c][j%4],Math.round(w/3.62),n,(j+k)%3,rand())
      far.cube(0,3.62*n+1.6,0,w*.76,4,d*.68,steel)
      far.shell(0,3.62*n+6.36,0,.66*w,8,.58*d,stone,Math.round(.66*w/3.5),2,1,rand())
      if(j%3===1)far.pole(0,3.62*n+15,0,.514,14.61,iron)
    }
  }
}

// The trim, ducts, back stairs and masonry columns use the same world light
// direction and baked roof field as the procedural windows. Small rust spots
// disappear under a pixel footprint instead of flickering in motion.
const dockMetal=new T.MeshPhongMaterial({color:0xffffff,specular:0x383432,shininess:23})
dockMetal.onBeforeCompile=shader=>{
  const common='varying vec3 dockP,dockN;\n'
  shader.vertexShader=common+shader.vertexShader.replace('#include <begin_vertex>',`
    #include <begin_vertex>
    dockP=(instanceMatrix*vec4(position,1.)).xyz;
    dockN=normalize(mat3(instanceMatrix)*normal);
  `)
  shader.fragmentShader=common+skylineShader(shader)+`
    float dockHash(vec2 v){
      vec3 p=fract(v.xyx*.1031);p+=dot(p,p.yzx+33.33);
      return fract((p.x+p.y)*p.z);
    }
    float dockNoise(vec2 v){
      vec2 f=fract(v);f=f*f*(3.-2.*f);
      vec2 p=floor(v);
      return mix(mix(dockHash(p),dockHash(p+vec2(1,0)),f.x),
                 mix(dockHash(p+vec2(0,1)),dockHash(p+1.),f.x),f.y);
    }
  `+shader.fragmentShader.replace('#include <opaque_fragment>',`
    vec3 nDock=normalize(dockN);
    vec2 uvDock=mix(vec2(dot(dockP.xz,vec2(-nDock.z,nDock.x)),dockP.y),dockP.xz,abs(nDock.y));
    float distDock=length(dockP-cameraPosition);
    float grain=dockNoise(uvDock*vec2(8.,.73));
    float broad=dockNoise(uvDock*vec2(.345,.246));
    float micro=dockNoise(uvDock*vec2(39.8,19.6));
    float scaleDock=1.-smoothstep(.032,.18,length(fwidth(uvDock)));
    float tone=mix(.84,.592+.343*grain+.442*micro,scaleDock)*(.61+.64*broad);
    float corrosion=smoothstep(.53,.84,grain*.351+micro*.243+broad*.421);
    vec3 worn=mix(vec3(1.),vec3(.605,.35,.232),corrosion*scaleDock);
    float aoDock=facadeAO(dockP,nDock);
    float shDock=directSun(dockP,nDock);
    float shade=mix(.53,.96,smoothstep(1.,23.,dockP.y));
    vec3 cool=mix(vec3(.47,.571,.663),vec3(1.07,1.024,.99),shDock);
    outgoingLight=outgoingLight*worn*cool*tone*shade*(.47+.54*aoDock);
    outgoingLight+=vec3(.013,.017,.021)*aoDock*(.31+.69*smoothstep(5.,180.,distDock));
    #include <opaque_fragment>
  `)
}
export function weatherHarbor(g){
  for(const mesh of g.children){
    if(!mesh.isInstancedMesh)continue
    if(/ · (box|pole|tip|cap)$/.test(mesh.name))mesh.material=dockMetal
  }
}
