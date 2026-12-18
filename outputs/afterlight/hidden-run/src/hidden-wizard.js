import * as T from 'three'

// The archmage is modelled in metres, +Z forward. Every animation is
// evaluated from encounter time so that a replay or a seek has no hysteresis.
const {PI,sin,cos,pow,sqrt,max,min,exp,abs,floor,atan2}=Math, TAU=2*PI
const {lerp:L,clamp,smoothstep:ss}=T.MathUtils
const v=(x=0,y=0,z=0)=>new T.Vector3(x,y,z)
export function node(p,name,x=0,y=0,z=0){
  const n=new T.Group()
  n.name=name;n.position.set(x,y,z);p.add(n);return n
}
export function curve(data,x){
  let i=0
  while(i<data.length-2&&x>data[i+1][0])i++
  const a=data[i],b=data[i+1],prev=data[max(0,i-1)],next=data[min(i+2,data.length-1)]
  const d=b[0]-a[0],t=clamp((x-a[0])/d,0,1)
  return a.slice(1).map((e,k)=>{
    const j=k+1
    return L(e,b[j],t*t*(3-2*t))+d*t*(1-t)*((1-t)*(b[j]-prev[j])/(b[0]-prev[0])-t*(next[j]-e)/(next[0]-a[0]))
  })
}
// Joined strips with arbitrary cross-sections for cloth, skin and hair.
// A material is shared across all parts belonging to the same joint.
export function batch(parent,mat,name){
  const pos=[],color=[],tex=[],idx=[]
  function patch(n,m,f,flip=false){
    const start=pos.length/3,c=new T.Color()
    for(let j=0;j<=m;j++)for(let i=0;i<=n;i++){
      const u=i/n,w=j/m
      const [x,y,z,col,k=1,s=u,t=w]=f(u,w,i,j)
      pos.push(x,y,z);c.set(col).multiplyScalar(k);color.push(c.r,c.g,c.b);tex.push(s,t)
      if(i&&j){
        const l=start+j*(n+1)+i,h=l-n-1
        if(!flip)idx.push(h-1,h,l,h-1,l,l-1)
        else idx.push(h-1,l,h,h-1,l-1,l)
      }
    }
  }
  function oval(x,y,z,a,b,c,col,gain=1,n=16,m=10){
    patch(n,m,(u,w)=>{
      const ang=u*TAU,yaw=PI*(w-.5),r=cos(yaw)
      return [x+a*r*sin(ang),y+b*sin(yaw),z+c*r*cos(ang),col,gain]
    })
  }
  function strand(fn,radius,col,gain=1,n=10,m=5,uv=1){
    let tangent=v(),across=v(1,0,0),around=v(),p,r
    patch(m,n,(u,t,i)=>{
      if(!i){
        p=fn(t)
        tangent.copy(fn(min(1,t+.001))).sub(fn(max(0,t-.001))).normalize()
        if(abs(tangent.dot(across))>.99)across.set(0,1,0)
        around.crossVectors(tangent,across).normalize()
        across.crossVectors(around,tangent).normalize()
        r=typeof radius==='function'?radius(t):radius
      }
      const a=TAU*u,ca=r*cos(a),sa=r*sin(a)
      return [p.x+ca*across.x+sa*around.x,p.y+ca*across.y+sa*around.y,p.z+ca*across.z+sa*around.z,col,typeof gain==='function'?gain(t):gain,u,t*uv]
    })
  }
  function bake(){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(pos,3))
    g.setAttribute('color',new T.Float32BufferAttribute(color,3))
    g.setAttribute('uv',new T.Float32BufferAttribute(tex,2))
    g.setIndex(idx)
    g.computeVertexNormals()
    const mesh=new T.Mesh(g,mat)
    mesh.name=name
    parent.add(mesh)
    return mesh
  }
  return {patch,oval,strand,bake}
}

// Woven damask, including a narrow gold and red braid on the cuffs.
// The reverse of the hood is darker to prevent light leaking through silk.
function damask(random,trim){
  const size=512,c=document.createElement('canvas');c.width=c.height=size
  const k=c.getContext('2d')
  k.fillStyle=trim?'#a6664a':'#bcadac';k.fillRect(0,0,size,size)
  k.lineCap='round'
  function stroke(x,y,a,b,col,w){
    k.strokeStyle=col;k.lineWidth=w;k.beginPath();k.moveTo(x,y);k.lineTo(a,b);k.stroke()
  }
  if(trim){
    for(let s of [-1,1]){
      for(let i=0;i<5;i++)stroke(0,256+s*(180+i*14),512,256+s*(180+i*14),i%2?'#592e14':'#f2cf8b',8)
      k.strokeStyle='#edc795';k.lineWidth=12;k.beginPath()
      for(let i=-1;i<=2;i++){
        k.moveTo(i*512,256)
        k.bezierCurveTo(i*512+178,256+s*180,i*512+334,256+s*180,i*512+512,256)
      }
      k.stroke()
    }
    for(let x of [0,256,512])for(let j of [1,-1]){
      stroke(x-84,256,x,256+j*98,'#552612',16);stroke(x+84,256,x,256+j*98,'#f0bf78',16)
    }
  }else{
    for(let x=0;x<=512;x+=128)for(let y=0;y<=512;y+=128){
      k.save();k.translate(x,y);k.rotate(PI/4)
      for(let j=0;j<4;j++){
        k.rotate(PI*.5)
        k.beginPath();k.moveTo(0,0);k.bezierCurveTo(-38,-26,-18,-60,0,-75);k.bezierCurveTo(15,-48,36,-12,0,0)
        k.fillStyle=j%2?'#937d7a':'#dfc9ad';k.fill()
        stroke(0,-14,0,-62,'#ae9186',3)
      }
      k.restore()
    }
  }
  for(let j=0;j<512;j+=4){
    stroke(0,j,512,j,'rgba(12,2,0,.18)',1)
    stroke(j,0,j,512,'rgba(255,225,184,.45)',1)
    for(let i=0;i<512;i+=4)if(random()<.65)stroke(i,j,i+2,j+3,random()<.5?'rgba(250,218,172,.38)':'rgba(28,3,1,.4)',1.5)
  }
  const map=new T.CanvasTexture(c)
  map.wrapS=map.wrapT=T.RepeatWrapping;map.anisotropy=4
  return map
}
function materials(random,params){
  const textile=damask(random,false),braid=damask(random,true)
  function surface(id,props={},metal=false){
    const m=metal?new T.MeshPhysicalMaterial({vertexColors:true,side:T.DoubleSide,...props}):
      new T.MeshPhongMaterial({vertexColors:true,side:T.DoubleSide,...props})
    m.customProgramCacheKey=()=>'archmage-'+id
    m.onBeforeCompile=shader=>{
      Object.assign(shader.uniforms,params)
      shader.vertexShader='varying vec3 magePoint;\n'+shader.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\n magePoint=position;')
      const extras=id==='weave'||id==='braid'?
        'outgoingLight+=diffuseColor.rgb*pow(1.-max(0.,dot(normal,normalize(vViewPosition))),3.)*1.25; if(!gl_FrontFacing)outgoingLight*=.28;':
        id==='skin'?'outgoingLight*=vec3(.12,.11,.11)+unveil*vec3(.58,.54,.52); outgoingLight+=diffuseColor.rgb*.047;':
        id==='hair'?'outgoingLight*=.23+unveil*.49;':
        id==='eye'?'outgoingLight*=.27+unveil*.72;':
        id==='copper'?`
          vec3 R=reflect(-normalize(vViewPosition),normal);
          float stripe=smoothstep(.80,.987,cos(R.x*6.+R.y*2.7+R.z*1.4));
          vec3 albedo=vec3(.89,.41,.21);
          outgoingLight+=albedo*(.082+.68*max(R.y,0.)+.77*stripe)+pow(max(dot(R,normalize(vec3(.33,.86,.1))),0.),42.)*vec3(4.,2.7,2.);
        `:''
      shader.fragmentShader='uniform float materialize,unveil; varying vec3 magePoint;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',`
        ${extras}
        if(materialize<1.){
          vec3 p=floor(magePoint*133.);
          float q=fract(sin(dot(p,vec3(12.17,2.61,7.93)))*781.5);
          if(q>materialize)discard;
          if(q>materialize-.033)outgoingLight+=vec3(.67,.22,.04);
        }
        #include <opaque_fragment>
      `)
    }
    return m
  }
  return {
    skin:surface('skin',{specular:0x412721,shininess:18}),
    hair:surface('hair',{specular:0x30241c,shininess:26}),
    eye:surface('eye',{specular:0x676358,shininess:92}),
    weave:surface('weave',{map:textile,bumpMap:textile,bumpScale:.0018,specular:0x342720,shininess:14}),
    braid:surface('braid',{map:braid,bumpMap:braid,bumpScale:.001,specular:0x745033,shininess:23}),
    trim:surface('trim',{specular:0x52291a,shininess:20}),
    copper:surface('copper',{metalness:.63,roughness:.26,clearcoat:.7,clearcoatRoughness:.18},true),
    hand:surface('hand',{specular:0x402319,shininess:22})
  }
}


// Parametric portrait. The orbital rim, cheek folds and nasal bridge use
// the same continuous skin surface. Values are in head-local millimetres.
function portrait(head,m,R){
  const skin=batch(head,m.skin,'Cheeks, brow and folded lids')
  const coat=batch(head,m.hair,'Comb, tapered locks and flyaways')
  const jaw=node(head,'Jaw'),lip=batch(jaw,m.skin,'Lower lip')
  const eyes=node(head,'Gaze'),iris=batch(eyes,m.eye,'Iris and cornea')
  const form=[
    [-131,3,-64,5],[-117,38,-50,50],[-98,57,-47,60],[-72,65,-46,64],[-36,74,-47,65],
    [-12,76,-48,61],[9,74,-47,61],[26,78,-46,65],[51,79,-47,64],[79,71,-53,59],[112,33,-70,36],[120,4,-72,4]
  ]
  function fm(x,y){
    const a=abs(x),G=(p,q)=>exp(-p*p-q*q),f=(X,Y,U,V)=>G((a-X)/U,(y-Y)/V)
    const s=curve(form,y),r=min(.998,a/s[0])
    let z=s[1]+sqrt(1-r*r)*s[2]
    // Long bony nose, wing of the nostril and philtrum.
    z+=21*f(0,-12,11,33)+28*f(0,-39,13,14)+12*f(12,-41,8,8)-5*f(8,-47,4,3)
    z+=4*f(0,-57,19,13)-1.5*f(0,-55,3,6)
    // Cheek plane and socket.
    z+=7*f(41,-26,22,14)-6*f(51,-57,15,22)-9*f(33,1,24,11)+4*f(31,19,27,7)
    const crease=a-20+.42*(y+45)
    z-=2.6*G(crease/2.5,(y+58)/17)
    let cr=0
    for(let i=0;i<4;i++){
      const under=y+9+i*3.4-.013*(a-32)**2+.52*sin(a*.51+i*4)
      const corner=y+i*4.3-(a-50)*(.36-.19*i)+sin(a*.45)
      cr+=G(under/1.24,(a-35)/15)*.74+G(corner/.93,(a-57)/11)*.63
      const forehead=y-31-i*7+.0026*(a-23)**2-1.1*sin(.26*x+i*.2)
      cr+=G(forehead/.9,(a-19)/32)*.72
    }
    cr+=G((a-3-y*.16-sin(y*.44)*.5)/1.3,(y-23)/13)
    const edge=f(31,1,23,12)+f(62,-4,18,22)*.45
    z+=.245*sin(x*1.76+sin(y*1.7))*cos(y*1.34)-cr*1.08
    const ao=1-.42*edge-.15*f(39,-61,29,18)-.49*f(13,-49,14,4)-.38*f(6,9,16,20)-.49*cr
    const blush=clamp(f(45,-31,20,13)+f(3,-42,23,11),0,1)
    return [z,ao,blush]
  }
  function chin(x,y,d=0){return v(x,y,fm(x,y)[0]+d).multiplyScalar(.001)}
  const color=new T.Color()
  skin.patch(182,165,(u,w)=>{
    const a=(u-.5)*PI,y=-110+w*229,x=curve(form,y)[0]*sin(a)
    const [z,k,b]=fm(x,y)
    const f=.92+.145*R()+.07*sin(x*.9+y)*sin(.2*y+sin(.7*x))
    color.set(0xac785f).lerp(new T.Color(0xb66656),b*.45)
    return [x/1e3,y/1e3,z/1e3,color,f*max(.13,k)*(1-.80*ss(abs(x),47,78))*(1-.98*ss(y,22,63))]
  })
  skin.oval(0,-.005,-.073,.076,.113,.055,0x693423)
  skin.oval(0,-.071,.021,.021,.007,.004,0x24150f)
  lip.oval(0,-.073,.021,.021,.004,.0043,0x935746)
  for(const s of [-1,1]){
    skin.oval(.0095*s,-.046,.036,.0048,.00182,.001,0x240f0b)
    // Lids wrap the cornea. Draw only the visible white, never a whole ball.
    const aperture=(u,w)=>{
      const a=(u-.5)*2,x=s*(32+15.2*a)
      const rad=pow(max(.0001,1-a*a),.78)
      const y=(w*10.3-4.4)*rad-.6*a+.35*s
      const z=fm(x,y)[0]+1.6+3*rad*(1-(2*w-1)**2)
      return [x,y,z]
    }
    iris.patch(60,23,(u,w)=>{
      const [x,y,z]=aperture(u,w)
      const d=x-s*31.2,r=sqrt(d*d+(y-.24)**2),a=atan2(y,d)
      const k=r<2.5?.6:r<5.7?.62+.29*R()+.2*sin(a*35):r<6.1?.3:.78
      const tone=r<2.5?0x1e1109:r<6.1?0x796246:0xb29483
      return [x/1e3,y/1e3,z/1e3,tone,k*(1-.42*w)]
    },s<0)
    const [x,y,z]=aperture(.5+.052*s,.63)
    iris.oval(x/1e3,y/1e3,z/1e3+.00036,.00088,.00076,.00072,0xfff2db,2.7,10,6)
    for(const high of [0,1]){
      skin.patch(58,10,(u,t)=>{
        const [x,y,z]=aperture(u,high)
        const y1=y+(2*high-1)*t*(1+sin(u*PI)*5.9)
        return [x/1e3,y1/1e3,(L(z+.6,fm(x,y1)[0]-.6,t)+sin(t*PI)*1.33)/1e3,0xb57756,(high?.33:.41)+.29*sin(t*PI)]
      },s===(high?-1:1))
    }
    // Directional clumps are laid over a low, sculpted beard. Secondary
    // strands follow the clump instead of floating in front of the face.
    for(let j=0;j<79;j++){
      const x0=10+R()*46,y0=14+6*sin(x0*.08-.7)+R()*5
      const l=8+10*R(),b=3+4*R()
      coat.strand(t=>chin((x0+l*t)*s,y0+b*sin(t*PI*.85)-t*2,1+2.5*t),t=>.00088*(1-t*.96),j%2?0x9c856c:0xc9b597,.37+R()*.72,6,3)
    }
    for(let j=0;j<53;j++){
      const x0=R()*18,y0=-49-R()*9-x0*.15
      const l=16+R()*11,Z=4+6*R()
      const lock=t=>{
        const p=chin(s*(x0+l*t),y0-18*t-9*t*t+x0*.34*t,Z+3*sin(t*PI))
        p.z+=.004*sin(t*PI)
        return p
      }
      coat.strand(lock,t=>.0034*pow(1.01-t,.8),j%3?0x94816a:0xb6a289,.46+R()*.65,10,5)
    }
    for(let j=0;j<42;j++){
      const x0=R()*56,y0=x0<22?-80-R()*7:-72+.44*(x0-22)+R()*9
      const l=(187+R()*70-1.5*x0)*.001,phase=R()*TAU
      const x1=(.85*x0+3+R()*13)*.001,z1=.009+R()*.032
      const z0=fm(x0,y0)[0]*.001+.004
      const lock=(t,dx=0,dz=0,a=0)=>{
        const bend=sin(t*PI)
        return v(s*(L(x0*.001,x1,t)+(.004+.003*t)*sin(t*16+phase)+dx+.0015*sin(t*22+a)),
          y0*.001-l*t,L(z0,z1,t)+.028*sin(PI*t*.88)+.006*sin(t*18+phase)+dz+.001*sin(t*22+a))
      }
      const col=[0x6c5040,0x6e5546,0x594536,0x8b705b,0x826957][j%5],gain=.44+.63*R()
      coat.strand(lock,t=>.0081*pow(1.01-t,.66)*(.17+.83*ss(t,0,.16)),col,gain,21,7)
      for(let i=0;i<6;i++){
        const dx=(R()-.5)*.022,dz=.003+R()*.006,a=R()*TAU
        coat.strand(t=>lock(t,dx,dz,a),t=>.00063*(1-t*.94),R()<.4?0xa48c6b:0x806452,.48+.56*R(),19,3)
      }
    }
    for(let j=0;j<23;j++){
      const x=.06+R()*.031,z=-.07+R()*.043,a=TAU*R(),l=.24+R()*.1
      coat.strand(t=>v(s*(x+.010*sin(13*t+a)),.081-l*t,z+t*.093+.01*sin(a+t*11)),
        t=>.013*(1-t)*(.1+.9*ss(t,0,.14)),j%2?0x513e32:0x716152,.44+R()*.36,19,6)
    }
  }
  skin.bake();coat.bake();lip.bake();iris.bake()
  return (t,bend)=>{
    const syllable=w=>max(0,sin(t*13.6+sin(9*t)*.71))*w
    const talk=ss(t,26,26.28)*(1-ss(t,29.82,30.09))*(1-.86*exp(-((t-28.35)**2)*38))
    jaw.position.y=-.0033*syllable(talk)
    const blink=exp(-120*(t-18.6)**2)+exp(-135*(t-26.54)**2)+exp(-154*(t-29.37)**2)
    eyes.scale.y=max(.065,1-.94*blink)
    eyes.position.y=-.00053*sin(t*1.23)-.0007*(1-bend)
  }
}


// The hood is an open shell. Its rolled edge follows an asymmetric opening,
// turning under at the shoulders. Pleats use the same seam all the way down.
function vestments(root,head,m){
  const hood=batch(head,m.weave,'Cowl'),binding=batch(head,m.braid,'Woven red selvedge')
  function rim(a,t){
    const h=cos(a),s=sin(a),tuck=exp(-(((h+.56)*5)**2))
    const r=sqrt(max(0,1-t*t))
    const ripple=.012*sin(a*4+t*2.7)+.007*sin(a*9-t*5)-.014*tuck
    const x=s*r*(.151-.025*h+.027*sin(t*PI)+ripple)-.016*t
    const y=- .049+h*r*(.184+ripple*.58)+.028*t+.026*tuck*r
    const z=(.056+.058*h+.015*sin(a*5)+.03*tuck)*(1-t)-.235*t
    return v(x,y,z)
  }
  hood.patch(98,42,(u,w)=>{
    const a=TAU*u,p=rim(a,w)
    return [...p.toArray(),0x512326,.66+.34*ss(cos(a),-.8,.7),u*3,w*1.4]
  })
  binding.patch(98,10,(u,w)=>{
    const p=rim(TAU*u,w*.071)
    p.x*=1.014;p.y+=.003*cos(TAU*u);p.z+=.004
    return [...p.toArray(),0xd76746,.86,u*24,w]
  })
  binding.strand(t=>rim(TAU*t,0),.004,0xb36547,.72,98,7,24)
  hood.bake();binding.bake()
  const robe=batch(root,m.weave,'Full mantle and train')
  const trim=batch(root,m.braid,'Facing and hems')
  const cloak=batch(root,m.trim,'Soft belt and tabard')
  const shape=[[0,.611,.449,-.111],[.19,.514,.37,-.072],[.76,.36,.252,-.061],
    [1.06,.268,.206,-.04],[1.14,.258,.197,-.027],[1.17,.286,.215,-.027],[1.39,.324,.234,-.034],
    [1.568,.36,.205,-.025],[1.658,.302,.166,-.032],[1.692,.172,.142,-.022],[1.76,.123,.109,-.015]]
  function drape(y,a,expand=0){
    const [A,B,Z]=curve(shape,y)
    const theta=a+sin(y*4+a*.78)*.076
    const f=(.036-.018*ss(y,.7,1.1))*sin(theta*16)+.0075*sin(theta*30+y)-.007*sin(8*a+5*y)
    return v((A+f+expand)*sin(a),.008+y,(B+f+expand)*cos(a)+Z)
  }
  robe.patch(144,64,(u,t)=>{
    const a=(u-.5)*TAU,y=t*1.76,p=drape(y,a)
    const chest=ss(y,1.01,1.39)*(1-ss(y,1.56,1.74))
    return [...p.toArray(),0x602025,.78+.36*chest-.29*exp(-a*a*30),u*6,t*5]
  })
  for(const s of [-1,1]){
    trim.patch(8,74,(u,t)=>{
      const a=s*(.11+.30*ss(t,.66,1)+u*.19)
      return [...drape(.027+t*1.656,a,.005).toArray(),0xc9593d,.85,t*23,u]
    },s<0)
    for(let k=0;k<3;k++)cloak.strand(t=>{
      const a=(.45+k*.05)*(t-.5),p=drape(1.493-.042*k+.057*(t-.5)**2*4,a,.009)
      return p
    },.0035,0xe39858,.72,15,6)
  }
  trim.patch(138,7,(u,t)=>[...drape(.012+t*.068,TAU*u,.006).toArray(),0xc86435,.75,u*64,t])
  cloak.patch(104,8,(u,t)=>[...drape(1.058+t*.086,TAU*u,.013).toArray(),0x44221c,.75])
  cloak.oval(0,1.104,.19,.05,.038,.017,0x99573a)
  cloak.oval(0,1.104,.207,.03,.024,.012,0x482017)
  cloak.oval(0,1.104,.22,.013,.014,.009,0xcf6a36)
  robe.bake();trim.bake();cloak.bake()
}

// Tapered articulated fingers with recessed nails and creases. Local +Z
// points toward the fingertips and +Y is the inside of the palm.
export function palm(group,s,m){
  const a=batch(group,m.hand,'Palm and thenar pad')
  a.oval(0,0,-.014,.060,.022,.077,0xb37754,1,26,14)
  a.oval(.022*s,.009,-.024,.037,.019,.046,0xb97857)
  a.oval(0,-.003,-.075,.044,.038,.052,0x965b3e)
  a.strand(t=>v(0,-.003,-.068-t*.132),t=>.035+t*.01,0x9c6043,t=>.92-t*.63,8,13)
  const fingers=[]
  for(let i=0;i<5;i++){
    const thumb=i===4
    const knuckle=node(group,'Digit '+i,(thumb?.037:(i-1.5)*.025)*s,0,thumb?-.026:.042-.005*abs(i-1.7))
    const d=batch(knuckle,m.hand,'Phalanges')
    const len=[.079,.099,.106,.094,.095][i],r=[.011,.012,.013,.0125,.017][i]
    d.patch(14,22,(u,t)=>{
      const a=u*TAU,b=1-.28*t+.107*cos(PI*5*t)-.083*exp(-((t-.53)**2)*600)
      const z=t*len,y=len*.36*t*t
      const w=b*r*sqrt(max(.001,1-ss(t,.85,1)))
      return [sin(a)*w,y+cos(a)*w,z,0xc28862,.76+.25*ss(t,.01,.2)-.18*exp(-((t-.55)**2)*500)]
    },true)
    d.oval(0,len*.23-r*.59,len*.878,r*.58,.0025,r*.71,0xd4a07b)
    d.bake();fingers.push(knuckle)
  }
  a.bake()
  return (t,open)=>{
    fingers.forEach((finger,i)=>{
      const curl=(.54+.084*i)*(1-open)
      finger.rotation.set(-curl+.06*sin(2*t+i*.86),s*(i===4?.79:(i-1.6)*(.074+.081*open)),i===4?s*.54:0,'YXZ')
    })
  }
}

// Sleeve rings follow the changing shoulder/elbow/wrist line. The underarm
// hangs farther than the top of the cuff when the arm lifts.
function arm(root,hand,s,m){
  const skin=palm(hand,s,m),top=v(.267*s,1.585,0),elbow=v(),end=v()
  const dir=v(),across=v(),up=v(),base=v(),tmp=v()
  const rings=[]
  const parts=[
    [m.weave,.0,1,0x652225,1.24],
    [m.braid,.877,1.006,0xd36c47,13],
    [m.trim,1.004,1.12,0x2b1413,.95]
  ]
  for(const [mat,lo,hi,tone,repeats] of parts){
    const layer=batch(root,mat,'Embroidered sleeve'),n=44,h=lo===0?24:7
    layer.patch(n,h,(u,t)=>[u,t,0,tone,1,u*repeats,t*(lo===0?2:1)])
    const mesh=layer.bake()
    mesh.frustumCulled=false
    rings.push({g:mesh.geometry,n,h,lo,hi})
  }
  function center(t){
    return tmp.copy(top).multiplyScalar((1-t)*(1-t)).addScaledVector(elbow,2*t*(1-t)).addScaledVector(end,t*t)
  }
  return (t,raise,show,lean)=>{
    const upKey=s<0?raise:0
    const gesture=s>0?show:0
    hand.position.set(L(s*.087,s*.164,upKey)+s*.18*gesture,
      1.103+.008*cos(t*1.7)+.033*s+upKey*(.457-.033*s)+.279*gesture,
      .23+.014*s+upKey*(.67-.014*s)+gesture*.36+lean*.094)
    hand.rotation.set(L(-.18,.045,upKey)-.25*gesture,-s*L(1.13,.093,upKey)+s*gesture*.75,
      L(s*.91,0,upKey)-.36*gesture,'YXZ')
    skin(t,.14+.86*upKey+.37*gesture)
    end.set(0,0,-.103).applyQuaternion(hand.quaternion).add(hand.position)
    top.z=lean*.175;top.y=1.604
    elbow.set(s*(.51-.19*upKey-.06*gesture),1.081+.341*upKey+.2*gesture,.124+.192*upKey+.19*lean)
    for(const {g,n,h,lo,hi} of rings){
      const attr=g.attributes.position
      for(let j=0;j<=h;j++){
        const m=j/h,u=L(lo,hi,m),a=min(1,u)
        dir.copy(center(a+.001)).sub(center(a-.001)).normalize()
        across.set(1,0,0)
        up.crossVectors(dir,across).normalize()
        across.crossVectors(up,dir).normalize()
        base.copy(center(a))
        const inner=ss(u,1,1.12)
        base.addScaledVector(dir,-.023*inner)
        for(let i=0;i<=n;i++){
          const theta=TAU*i/n,ca=cos(theta),sa=sin(theta),uY=ca*across.y+sa*up.y
          const ripple=.011*sin(9*theta+3*a)+.005*sin(13*theta-6*a)+.006*sin(22*a+3*theta)
          const r=L((.125+.045*a-.019*sin(PI*a)+ripple)*(.03+.97*sqrt(ss(a,-.001,.216)))+(lo===.877?.004:0),.031,inner)
          tmp.copy(base).addScaledVector(across,r*ca).addScaledVector(up,r*sa)
          tmp.y-=(.041+.062*upKey)*a*(1-inner)*(1-uY)
          if(u<.34)tmp.addScaledVector(dir,-.082*(1-ss(u,0,.34)))
          attr.setXYZ(j*(n+1)+i,tmp.x,tmp.y,tmp.z)
        }
      }
      attr.needsUpdate=true;g.computeVertexNormals()
    }
  }
}


function copperKey(parent,m){
  const key=node(parent,'The copper key'),spin=node(key,'Free rotation')
  const b=batch(spin,m.copper,'Turned shaft, two wards and orbit bow')
  const red=0xe2784d,gilt=0xfcb985,oxide=0x99462b
  for(let i=0;i<3;i++){
    const tilt=i===0?0:i===1?.53:-.53
    b.strand(t=>v(.078+.039*cos(t*TAU),.039*sin(t*TAU)*cos(tilt),.039*sin(t*TAU)*sin(tilt)),i===0?.0047:.002,i===0?red:gilt,1,42,9)
  }
  b.oval(.078,0,0,.008,.009,.008,oxide)
  b.strand(t=>v(.041+.074*t,.003*sin(PI*t),0),.0026,red,1,14,7)
  b.strand(t=>v(-.117+t*.158,0,0),t=>.0058+.0029*t*t,red,1,18,12)
  for(let i=0;i<8;i++)b.oval(-.026+i*.009,0,0,.0038,.0094,.0094,i===7?gilt:red)
  for(let i=0;i<2;i++){
    const x=i===0?-.109:-.069
    for(let j=0;j<2;j++)b.strand(t=>v(x+.01*j,-.029*t,0),.0056,red,1,4,8)
    for(let j=0;j<2;j++)b.strand(t=>v(x-.004+.018*t,-.013-j*.014,0),.0037,gilt,1,4,8)
  }
  b.bake()
  const fire=new T.PointLight(0xff7542,0,.57,1.8)
  parent.add(fire)
  return {key,spin,fire}
}

function corona(root,R){
  const geo=new T.OctahedronGeometry(1,0)
  const flecks=new T.InstancedMesh(geo,new T.MeshPhongMaterial({color:0xffffff,specular:0x9f5829,shininess:26,side:T.DoubleSide}),1130)
  flecks.frustumCulled=false
  const data=[],o=new T.Object3D(),c=new T.Color()
  for(let i=0;i<flecks.count;i++){
    data.push([R()*TAU,R(),R(),R(),R()])
    flecks.setColorAt(i,c.set([0xa12f15,0xe98135,0x641c12,0xffb248,0x572317][i%5]).multiplyScalar(.41+R()*.94))
  }
  root.add(flecks)
  return (t,f)=>{
    const surge=1-ss(t,1,6)+ss(t,44,48)
    for(let i=0;i<data.length;i++){
      const [phase,y,u,z,w]=data[i]
      const a=phase+t*(.53+z*.47),s=(w+t*(.09+.08*y))%1
      const h=(i%3?pow(s,2):s)*1.9
      const r=.343+.18*(1-h*.53)+surge*(.8+2*z)+.073*sin(phase+s*5)+.11*w
      o.position.set(cos(a)*r,h-.065+.088*sin(2.4*t+phase),sin(a)*r-.14)
      const scale=(.002+.008*u*u)*sin(s*PI)*(.8+surge*2.9)*(i%5?max(.05,surge):1)*(.4+.6*f)
      o.scale.set(scale*1.4,scale*.86,scale*.29)
      o.rotation.set(t*.75+phase,t*2+u*PI,a)
      o.updateMatrix()
      flecks.setMatrixAt(i,o.matrix)
    }
    flecks.instanceMatrix.needsUpdate=true
  }
}

export function makeWizard(parent){
  let seed=64281
  const random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296)
  const root=node(parent,'Anorak'),body=node(root,'Mantle'),face=node(root,'Eyes'),hand=node(root,'Offering palm')
  const other=node(root,'Resting palm')
  const params={materialize:{value:0},unveil:{value:0}},m=materials(random,params)
  const expression=portrait(face,m,random)
  vestments(body,face,m)
  const right=arm(root,hand,-1,m),left=arm(root,other,1,m)
  const {key,spin,fire}=copperKey(parent,m),dust=corona(root,random)
  const spark=new T.PointLight(0xffebc9,.086,.84,1.76)
  root.add(spark)
  function update(t){
    root.visible=t>=0&&t<49
    key.visible=t>15.85
    if(t<0){key.visible=false;fire.intensity=0;return}
    const rise=ss(t,.02,4.45),fade=ss(t,45,49)
    const bend=ss(t,25.76,27.88)*(1-ss(t,33.43,35.43))
    const reach=ss(t,14.66,16.45)*(1-ss(t,21.63,24.54))
    const greet=ss(t,30.51,31.67)*(1-ss(t,33.56,35.45))
    const show=ss(t,14.7,15.45)*(1-ss(t,15.89,16.83))
    const breathe=.008*sin(1.42*t)
    params.materialize.value=rise*(1-fade)
    params.unveil.value=.04+.96*ss(t,26.1,27.86)
    root.position.y=-.28*(1-rise)
    body.rotation.x=.139*bend+.0038*sin(t*1.72)
    face.position.set(.01*sin(t*.73)+.035*bend,1.92+breathe-.111*bend,.16+.321*bend+.021*reach)
    face.rotation.set(.132+.162*ss(t,5,9)-.31*ss(t,21.8,25.78)+.118*bend+.038*sin(t*1.52),
      -.046*sin(t*.92)-.12*reach+.161*greet,.066*sin(t*.68)-.334*bend,'YXZ')
    expression(t,bend)
    spark.position.copy(face.position).add(v(.23,.115,.18))
    spark.intensity=.015+.117*params.unveil.value
    right(t,reach+greet*.91,0,bend)
    left(t,0,show+greet*.62,bend)
    const K=min(20.65,t),lift=ss(K,15.85,17.2)
    key.position.copy(hand.position)
    key.position.lerp(v(-.164,1.768+.015*sin(2.49*K),.945),lift)
    key.position.y+=(1-lift)*.059
    key.scale.setScalar(.001+.999*ss(K,15.85,16.49))
    key.quaternion.identity()
    spin.rotation.set(.24*sin(K*2.97),1.58*(K-16.5)+.1,-.1+.09*cos(K*3.24),'YXZ')
    fire.position.copy(key.position)
    fire.intensity=.15*lift*(1-ss(t,20.5,22))+.06*exp(-((t-16.68)**2)*11)
    if(root.visible)dust(t,rise*(1-fade))
  }
  update(-1)
  return {root,face,key,hand,update}
}

