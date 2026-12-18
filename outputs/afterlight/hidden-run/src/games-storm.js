import * as T from 'three'
import {node,kit,put,pi,h,tw,cos,sin,lerp,V,noise} from './games-core.js'
import {randomStream} from './gaussian.js'

const steel=0x626e80,dark=0x171e2c,silver=0xc6cdda
export function farmhouse(house,i){
  const r=randomStream(i*7731+3556),k=kit(house),trim=0xbbbec9,paint=[0x66515d,0x848378,0x465773][i%3]
  // Frame remains visible where the wind has stripped the cladding off the walls.
  for(const s of [-1,1]){
    for(let j=0;j<9;j++){
      k.box(0x483f3d,-4+j,2.04,s*2.54,.14,4.31,.14)
      k.beam(0x392f30,[s*4.4,4.17,j*.72-2.89],[0,6.31,j*.72-2.89],.173)
    }
    for(let j=0;j<15;j++){
      const y=.19+j*.286
      for(let q=-1;q<=1;q++){
        if(q===1&&j>8&&r()<.4)continue
        k.box(paint,2.73*q,y,2.65*s,2.722,.279,.114,r()*.185,0,r()*.02)
      }
      k.box(paint,s*4.13,y,0,.113,.256,5.37)
    }
    for(let j=0;j<7;j++){
      k.box(paint,0,4.353+j*.263,s*2.611,7.47-j*1.055,.248,.144)
      for(let m=0;m<5;m++){
        if(r()<.165)continue
        k.box([0x2b3241,0x33364a,0x373e4c][(j+m)%3],s*(.36+j*.648),6.31-j*.306,m*1.18-2.43,.797,.124,1.259,.018,0,-s*.455)
      }
    }
    k.box(trim,s*2.2,5.24,2.997,5.1,.142,.226,0,0,-s*.455)
    for(let j=-1;j<=1;j++){
      const x=j*2.725,z=s*2.751,door=j===0
      k.box(0x1b2029,x,door?1.42:2.41,z,1.58,door?2.81:1.74,.12)
      for(const u of [-1,1]){
        k.box(trim,x+.8*u,door?1.42:2.41,z,.115,door?2.81:1.82,.16)
        k.box(trim,x,2.41+u*.87,z,1.75,.132,.154)
      }
      if(door)k.box(0x462929,x,1.326,z+s*.122,1.35,2.687,.11)
      else for(let m=0;m<2;m++)for(let n=0;n<2;n++){
        const glow=r()<.11
        k.box(glow?0xffbc67:0x334863,x-.364+.728*m,2.012+n*.799,z+.083*s,.662,.713,.06,0,0,0,glow?1.4:0)
      }
    }
  }
  for(let j=0;j<10;j++)k.box(0x564e4d,0,-.041,-2.62+j*.58,8.3,.26,.539)
  k.box(0x633733,-2.73,5.8,-1,.718,2.376,.982)
  k.box(steel,-2.73,7.12,-1,.868,.313,1.117)
  for(let j=0;j<6;j++)k.box(0x614746,0,.113,2.983+.28*j,5,.194,.27)
  for(const s of [-1,1]){
    k.box(trim,s*2.41,1.76,4.464,.179,3.374,.179,0,0,.086)
    k.box(dark,0,3.52,3.8,5.372,.188,2.346,.146)
  }
  k.finish()
}

// Scrap panels with torn ends, pressed ridges and alternating paint sides.
export function scrap(root,seed){
  const r=randomStream(seed),positions=[],colors=[]
  const choices=[0x798194,0x3a4352,0x938069,0xc9cddc,0x78443d,0x394257]
  for(let i=0;i<106;i++){
    const a=r()*tw,R=5.56+26*r(),x=cos(a)*R,y=sin(a)*R,z=r()*18
    const w=.086+r()**3*1.141,l=.24+r()**2*1.756,q=new T.Euler(r()*3,r()*3,r()*6),p=new V(x,y,z)
    const col=new T.Color(choices[Math.floor(r()*choices.length)])
    let prev
    for(let j=0;j<=6;j++){
      const d=w*(j/6-.5),bend=.21*d*d+(j%2)*.041
      const next=[new V(d,bend,l*(.34+r()*.18)),new V(d,bend+.116,-l*(.32+r()*.31))].map(u=>u.applyEuler(q).add(p))
      if(prev)for(const pt of [prev[0],next[0],next[1],next[1],prev[1],prev[0]]){
        positions.push(pt.x,pt.y,pt.z)
        colors.push(col.r,col.g,col.b)
      }
      prev=next
    }
  }
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.Float32BufferAttribute(positions,3))
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));geo.computeVertexNormals()
  put(root,geo,new T.MeshPhongMaterial({vertexColors:true,side:T.DoubleSide,specular:0x859198,shininess:13}))
}

export function truckKit(k){
  // Front grille, headlight reflectors, mirrors and cab seam lines.
  k.box(0x73141a,0,-.323,5.114,3.11,1.273,.38)
  k.box(dark,0,-.301,5.319,1.79,1.162,.096)
  k.box(silver,0,-1.009,5.281,3.485,.319,.281)
  k.box(dark,0,-.957,5.453,1.48,.169,.035)
  for(let i=0;i<12;i++)k.box(steel,0,-.766+i*.091,5.39,1.693,.037,.126)
  for(let i=0;i<5;i++)k.ball(0xff862a,-1.24+i*.61,1.812,4.844,.104,.118,.117,3.7)
  k.box(dark,0,.973,5.085,.093,1.079,.074)
  k.box(0x841323,0,1.648,5.043,3.312,.142,.446)
  for(const s of [-1,1]){
    k.rod(dark,[s*.078,.391,5.098],[s*1.344,.57,5.098],.032)
    k.beam(silver,[s*1.6,1.39,4.981],[s*2.037,1.064,5.132],.06)
    k.box(dark,s*2.036,.846,5.132,.26,.58,.166)
    k.box(silver,s*1.289,-.352,5.341,.694,.472,.11)
    for(const x of [-1,1])k.cyl(0xfff8dc,s*(1.27+.157*x),-.352,5.424,.144,.092,h,0,0,12)
    k.box(0xff750e,s*1.27,-.692,5.381,.458,.077,.068,0,0,0,3)
    k.box(silver,s*1.69,.7,1.529,.166,4.82,.17)
    k.cyl(dark,s*1.69,3.124,1.529,.101,.139)
    k.cyl(steel,s*1.494,-1.461,-.312,.435,2.35,h)
    k.box(0x73141a,s*1.652,-.486,3.264,.153,1.64,2.68)
    k.box(silver,s*1.781,-.122,2.445,.097,.088,.374)
    for(let j=0;j<19;j++)k.box(j%2?silver:0xffad3b,s*1.789,-.808,-5+j*.324,.038,.107,.309)
    for(const t of [-1,1])k.box(silver,s*1.728,.489+1.495*t,-2.112,.121,.155,6.336)
    for(const z of [-4.08,-2.344,3.031]){
      k.rod(silver,[s*2,-1.404,z],[s*1.886,-1.404,z],.221)
      for(let j=0;j<20;j++){
        const a=tw*j/20
        k.box(dark,s*1.55,-1.404+.754*cos(a),z+.754*sin(a),.498,.056,.173,a)
        if(j%2===0)k.cyl(dark,s*1.926,-1.404+.319*cos(a),z+.319*sin(a),.052,.063,0,0,h)
      }
    }
  }
}

export function gale(root){
  const wind={value:0},flash={value:0}
  const m=new T.ShaderMaterial({side:T.BackSide,uniforms:{wind,flash},
    vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'varying vec3 p;uniform float wind,flash;'+noise+`
    void main(){
      vec2 d=normalize(p.xz);
      float a=atan(d.y,d.x)+p.y*.024+wind*.37+.41*sin(p.y*.056);
      vec3 q=vec3(cos(a)*3.93,sin(a)*3.93,p.y*.052);
      float density=fbm(q+fbm(q*1.24)*1.619);
      float wisps=fbm(q*4.137+2.73*density);
      float v=smoothstep(.233,.813,density+.741*(wisps-.54));
      float light=.51+.49*cos(a-.8+p.y*.01);
      vec3 c=mix(vec3(.008,.017,.039),vec3(.304,.428,.642),v);
      c*=.48+.881*light;
      c+=vec3(.589,.74,1.)*flash*pow(v,1.56);
      gl_FragColor=vec4(c,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`})
  put(root,new T.CylinderGeometry(39,42,413,98,2,true),m,0,0,-87,h)
  const fragments=[]
  // A broken lattice tower lifted off its foundations.
  for(let j=0;j<4;j++){
    const g=node(root),k=kit(g)
    for(let i=0;i<6;i++){
      const y=3*i-9
      for(const s of [-1,1])for(const t of [-1,1]){
        const x=s*1.36,z=t*1.36
        k.beam(steel,[x,y,z],[x,y+3.12,z],.143)
        k.beam(i%2?silver:dark,[x,y,z],[-x,y+3,z],.087)
        k.beam(steel,[x,y,z],[x,y+3,-z],.088)
        k.box(dark,x,y,z,.198,.239,.214)
        if(s===1)k.box(steel,0,y,z,2.883,.124,.127)
      }
    }
    for(let i=0;i<6;i++)k.cyl(i===5?0xe14232:steel,0,9+i*.32,0,1.249-.23*i,.343,0,0,0,i===5?3:0)
    for(let i=0;i<14;i++)k.box(dark,-1.972+i*.284,8.77,0,.234,.098,4.133)
    k.finish();fragments.push(g)
  }
  return t=>{
    wind.value=t;flash.value=.29+1.62*Math.pow(Math.max(0,sin(t*8.2-.384)),9)+.548*Math.pow(Math.max(0,cos(t*14.67)),6)
    fragments.forEach((g,i)=>{
      const a=t+i*2.31,sec=[38.45,39.9,41.33,42.76][i]
      g.position.set((i%2?1:-1)*(12+(t-sec)*12),5*cos(a*2)+1,[11,-69,-129,-193][i])
      g.rotation.set(.548*cos(a*2),a*1.82,a*1.373+.539)
    })
  }
}
