import * as T from 'three'
import {kit,node} from './games-core.js'
import {gates,barriers,deckHeight,gateLift,rampHeight,bridgeBend,bridgeLift,bridgePoint,openAt} from './race-decks.js'
const {smoothstep:ss,lerp}=T.MathUtils
const carbon=0x241f20,iron=0x41393a,rust=0x5e3c2f,chrome=0xad9c86,bronze=0x926240
const orange=0xf59622,lamp=0xffd785,white=0xc1edff,gold=0xffbf28
const stripe=0xd09231

// Pre-bake the two mechanical poses, including the lamp positions,
// edge plating, support webs and driving surface. Only the few leaves in
// motion rewrite their vertex or instance buffers, with no per-frame meshes.
export function articulate(parent,create,rolled=false){
  const g=node(parent),rest=new T.Group()
  create(g,0);create(rest,1)
  const peak=rolled?new T.Group():null
  if(peak)create(peak,2)
  const sources=g.children.map((mesh,i)=>{
    const attr=m=>m.instanceMatrix||m.geometry.attributes.position
    const a=attr(mesh)
    mesh.frustumCulled=false;mesh.castShadow=true;mesh.receiveShadow=true
    a.setUsage(T.DynamicDrawUsage)
    return [a,a.array.slice(),attr(rest.children[i]).array,peak&&attr(peak.children[i]).array,mesh.geometry.attributes.normal&&!mesh.isInstancedMesh?mesh.geometry:null]
  })
  let from=0
  return (visible,lift)=>{
    g.visible=visible
    if(!visible||from===lift)return
    from=lift
    for(const [attr,rest,middle,crest,surface] of sources){
      const high=lift>1&&crest
      const a=high?middle:rest,b=high?crest:middle
      const array=attr.array,k=high?lift-1:lift
      for(let i=0;i<array.length;i++)array[i]=(1-k)*a[i]+k*b[i]
      attr.needsUpdate=true;surface?.computeVertexNormals()
    }
  }
}

export function movingLeaves(root,track,material){
  const actions=[]
  function build(group,coords,from,to,left,right,gate,index){
    const b=kit(group),vertices=[],uv=[],indices=[],roof=[],paint=[],tint=[],faces=[]
    const pieces=Math.ceil((to-from)/(gate?2.9:1))
    const point=(s,x,h=0)=>coords(s,x,h).toArray()
    // A poured anti-slip chevron has a flat wearing face, a dark cut edge
    // and a continuous nose. A rotated box would jut into the tyre path.
    const chevron=(s,x,n)=>{
      const w=gate?2.34:2.53,h=gate?1.72:1.3,d=.46
      const polygon=[[-w,0],[0,h],[w,0],[w,-d],[0,h-d],[-w,-d]]
      const i=paint.length/3
      for(const y of [-.012,.019])for(const [dx,ds] of polygon){
        paint.push(...point(s+ds,x+dx,y))
        const v=.73+.17*Math.sin(dx*29+ds*18+n)
        if(y>0)tint.push(v*1.48,v*.69,v*.089)
        else tint.push(.058,.032,.007)
      }
      for(let a=0;a<6;a++){
        const l=i+a,r=i+(a+1)%6
        faces.push(l,r,r+6,l,r+6,l+6)
      }
      for(const k of [i,i+6])faces.push(k,k+1,k+4,k,k+4,k+5,k+1,k+2,k+3,k+1,k+3,k+4)
    }
    for(let i=0;i<pieces;i++){
      const a=lerp(from,to,i/pieces),e=lerp(from,to,(i+1)/pieces),c=(a+e)*.5
      const l=left(a),r=right(a),u=left(e),v=right(e)
      const x1=left(c),x2=right(c),mid=(x1+x2)*.5
      for(const [s,x] of [[a,l],[a,r],[e,u],[e,v]]){
        vertices.push(...point(s,x))
        uv.push(x,s);roof.push(gate?rampHeight(gate,s)/-8.9:0)
      }
      const n=i*4
      indices.push(n,n+1,n+2,n+2,n+1,n+3)
      for(const side of [-1,1]){
        const x=side>0?r:l,y=side>0?v:u
        const edge=(h,size,color,power=0)=>b.beam(color,point(a,x,h),point(e,y,h),size,power)
        edge(-.244,.471,carbon)
        edge(-.853,.225,bronze)
        edge(.024,.061,bronze,.11)
        b.beam(iron,point(a,x,-.735),point(e,y,-.28),.153)
        if(!gate&&a>=1590){
          edge(-1.143,.171,iron)
          b.beam(rust,point(a,x,-.31),point(c,(x+y)*.5,-1.143),.126)
          b.beam(bronze,point(c,(x+y)*.5,-1.143),point(e,y,-.31),.127)
          b.beam(chrome,point(a,x,-1.151),point(a,x,-.221),.093)
        }
        if(gate||side<0&&index===0||side>0&&index===3){
          edge(.29,.392,iron)
          edge(.677,.158,chrome)
          b.beam(iron,point(a,x,.028),point(a,x,.882),.155)
          if(i%6===0)b.beam(lamp,point(a,x-side*.2,.428),point(a+.115,x-side*.2,.428),.059,.89)
        }
      }
      if(!gate){
        // Sheared tie plates and riveted seams remain visible on the concave side.
        if(i%3===0){
          b.beam(iron,point(a,l,-1.19),point(a,r,-1.19),.216)
          for(const x of [l+.4,l+2.14,r-2.14,r-.4]){
            b.beam(chrome,point(a,x,-1.33),point(a,x,-1.158),.14)
            b.beam(rust,point(a,x,-.24),point(a,x,-1.19),.124)
          }
        }
        for(const x of [l+.17,l+.46,r-.46,r-.17]){
          b.rod(chrome,point(a,x,.01),point(e,x,.01),.024)
          if(i===pieces-1)b.rod(rust,point(e,x,-.22),point(e+1.4,x+.11,-.16+.19*Math.sin(13*x)),.042)
        }
      }
      if(i%2===0){
        b.beam(rust,point(a,l,-.45),point(a,r,-.45),.571)
        b.beam(iron,point(a,l,-.88),point(a,r,-.88),.223)
      }
      if(gate?i%5===1||i>=pieces-9&&i%2===0:i>=pieces-30&&i%4===1){
        chevron(a+(gate?.54:.16),mid,i)
      }
    }
    const bright=gate?0xe59f2a:0xec9142
    for(const s of [from,to]){
      const l=left(s),r=right(s)
      b.beam(iron,point(s,l,-.456),point(s,r,-.456),.796)
      for(let i=0;i<17;i++){
        const x=lerp(l,r,(i+.5)/17)
        b.beam(i%2?carbon:bright,point(s,x-.126,-.734),point(s,x+.121,-.225),.329,.81)
      }
    }
    b.finish()
    const markings=new T.BufferGeometry()
    markings.setIndex(faces)
    markings.setAttribute('position',new T.Float32BufferAttribute(paint,3))
    markings.setAttribute('color',new T.Float32BufferAttribute(tint,3))
    markings.computeVertexNormals()
    group.add(new T.Mesh(markings,new T.MeshStandardMaterial({vertexColors:true,roughness:.69,metalness:.15,side:T.DoubleSide})))
    const geo=new T.BufferGeometry()
    geo.setIndex(indices)
    geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
    geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
    geo.setAttribute('deckDepth',new T.Float32BufferAttribute(roof,1))
    group.add(new T.Mesh(geo,material))
  }
  for(const gate of gates){
    const P=(s,x,h,f)=>track.at(s,x,h+rampHeight(gate,s,1-f))
    const update=articulate(root,(parent,phase)=>{
      build(parent,(s,x,h)=>P(s,x,h,phase),gate.s,gate.end,()=>gate.x+.18,s=>track.width(s),gate)
    })
    const index=gates.indexOf(gate)
    actions.push((s,g)=>update(s>=gate.s-657&&s<gate.end+71,1-(g?.leaves?.[index]??gateLift(gate,s))))
  }
  // The four existing lanes stay bolted to the approach. Only their
  // trailing 112 m bend upwards. The road, webbing, flanges, reflectors
  // and traction markings all use the same coordinates in both poses.
  const margin=s=>.025+.11*ss(s,1590,1695)
  for(let j=0;j<4;j++){
    const lift=articulate(root,(parent,phase)=>{
      const P=(s,x,h)=>bridgePoint(track,s,x,h,j,phase)
      build(parent,P,1590,bridgeBend.s,s=>j*7-14+margin(s),s=>j*7-7-margin(s),null,j)
    },true)
    actions.push((s,game)=>lift(s>=645&&s<1960,bridgeLift(j,game?.open??openAt(s))))
  }
  return (s,game)=>{for(const action of actions)action(s,game)}
}

// Build both portal types once, then reuse their indexed steel sections.
// An I-section follows the path of each member, including the curved
// haunches under the crossheads. The web and each flange have distinct
// exposure, with darker mill scale down in the corner fillets.
function towerPrototype(tall){
  const group=new T.Group(),caps=kit(group)
  const P=[],C=[],I=[],bolts=[]
  const Z=[0,0,1],X=[1,0,0],Y=[0,1,0],S=[-1,1]
  const finish=0x75665b,web=0x655753,flange=0x938271,oxide=0x804b34
  const color=new T.Color()
  const quad=(a,b,c,d,paint,f=1)=>{
    const k=P.length/3
    color.set(paint).multiplyScalar(f)
    P.push(...a,...b,...c,...d)
    for(let j=0;j<4;j++)C.push(color.r,color.g,color.b)
    I.push(k,k+1,k+2,k+2,k+3,k)
  }
  const solid=[[-1,-1,1],[1,-1,.74],[1,1,1],[-1,1,.77]]
  const section=[
    [-1,-1,1],[1,-1,1.39],[1,-.83,.89],[.19,-.83,.68],[.095,-.72,.52],
    [.095,.72,.68],[.19,.83,.86],[1,.83,1.32],[1,1,1],[-1,1,1.31],
    [-1,.83,.93],[-.19,.83,.73],[-.095,.72,.55],[-.095,-.72,.67],[-.19,-.83,.84],[-1,-.83,1.32]
  ]
  function sweep(path,axis,width,depth,paint,profile=section){
    const N=new T.Vector3(...axis),path3=path.map(p=>new T.Vector3(...p))
    const rings=path3.map((p,i)=>{
      const D=path3[Math.min(i+1,path.length-1)].clone().sub(path3[Math.max(i-1,0)]).normalize()
      const W=new T.Vector3().crossVectors(N,D).normalize()
      const H=new T.Vector3().crossVectors(D,W)
      return profile.map(([u,v])=>p.clone().addScaledVector(W,u*width*.5).addScaledVector(H,v*depth*.5).toArray())
    })
    for(let i=1;i<rings.length;i++)for(let j=0;j<profile.length;j++){
      const k=(j+1)%profile.length
      quad(rings[i-1][j],rings[i-1][k],rings[i][k],rings[i][j],paint,profile[j][2])
    }
    // Each girder has a bearing plate welded over its end.
    const k=profile===solid?2:8
    for(const end of [0,rings.length-1]){
      const r=rings[end]
      quad(r[0],r[1],r[k],r[k+1],paint,.63)
    }
  }
  const beam=(a,b,axis,w,d,c=web)=>sweep([a,b],axis,w,d,c)
  const plate=(a,b,axis,w,d,c=flange)=>sweep([a,b],axis,w,d,c,solid)
  function rivets(a,b,n,r=.053,axis=Z){
    const rot=new T.Quaternion().setFromUnitVectors(new T.Vector3(0,0,1),new T.Vector3(...axis))
    const scale=new T.Vector3(r,r,r*.67)
    for(let i=0;i<n;i++){
      const xyz=new T.Vector3(...a).lerp(new T.Vector3(...b),(i+.5)/n)
      bolts.push(new T.Matrix4().compose(xyz,rot,scale))
    }
  }
  const outer=tall?26.5:22.53
  const top=tall?104:28,inner=17.62,depth=tall?3.69:2.82
  const W=tall?1.98:1.37,D=tall?1.56:1.12
  const base=-12,rows=tall?11:5,pitch=(top-4-base)/rows
  for(const sign of S){
    for(const x of [inner,outer]){
      const u=sign*x
      for(const z of [depth,-depth]){
        beam([u,base,z],[u,top,z],Z,W,D,web)
        const face=z+Math.sign(z)*D*.5
        if(z>0){
          // Rolled lips and staggered rivet rows run up both sides.
          for(const dir of S){
            const l=u+dir*W*.41
            plate([l,base,face],[l,top,face],Z,.146,.074,finish)
            rivets([l,base,face+.038],[l,Math.min(32,top),face+.038],tall?88:57,.059)
          }
          plate([u,base,face],[u,top,face],Z,.118,.193,flange)
        }
      }
      // Built-up pylon side faces, cross-tied between both portals.
      for(let i=0;i<rows;i++){
        const y=base+i*pitch
        beam([u,y,-depth],[u,y+pitch,depth],X,.44,.39)
        beam([u-sign*.34,y,depth],[u-sign*.34,y+pitch,-depth],X,.34,.27,finish)
        plate([u,y,-depth],[u,y,depth],X,.53,.69)
      }
      for(const d of S)plate([u+W*.44*d,base,-depth],[u+W*.44*d,base,depth],X,.96,.21)
      // Stepped cast shoes transfer each column into a battered pier.
      for(const z of [-depth,depth]){
        for(const [y,w,h,c] of [[-12.72,W*1.65,.41,finish],[-12.28,W*1.47,.32,iron],[-11.81,W*1.24,.53,oxide]]){
          plate([u-w/2,y,z],[u+w/2,y,z],Z,h,w*.9,c)
        }
      }
    }
    for(const z of [-depth,depth])for(let i=0;i<rows;i++){
      const y=base+i*pitch
      const a=sign*inner,b=sign*outer,d=tall?.56:.35
      beam([a,y,z-d*.5],[b,y+pitch,z-d*.5],Z,d,d,web)
      beam([b,y,z+d*.5],[a,y+pitch,z+d*.5],Z,d,d,finish)
      beam([a,y,z],[b,y,z],Z,d*1.33,d,finish)
      if(z<0)continue
      const f=z+D*.5+.133
      for(const [x,dir] of [[a,sign],[b,-sign]]){
        const outerLip=x-dir*W*.55
        const p=x+dir*W*.66,q=x+dir*W*1.11
        // Six-sided gusset, with an angled weld at each diagonal.
        quad([outerLip,y-1.05,f],[p,y-1.05,f],[p,y+1.05,f],[outerLip,y+1.05,f],finish)
        quad([p,y-1.05,f],[q,y-.43,f],[q,y+.43,f],[p,y+1.05,f],web)
        plate([outerLip,y-1.04,f],[p,y-1.04,f],Z,.044,.048,flange)
        for(const side of S){
          plate([p,y+side*1.04,f],[q,y+side*.42,f],Z,.063,.06,flange)
          if(y<=27)rivets([outerLip,y+side*.88,f],[p,y+side*.88,f],7,.064)
        }
      }
      const m=(a+b)/2
      plate([m-.51,y+pitch/2,z+d],[m+.51,y+pitch/2,z+d],Z,.83,.12,finish)
    }
    // Concrete pier with a flared waterline and mitred corners.
    const u=sign*(inner+outer)/2,l=(outer-inner)/2+2.36
    for(const [a,b,w,k] of [[-35,-15,l+1,l],[-15,-13.22,l,l+.41],[-13.22,-12.89,l+.7,l+.7]]){
      const ring=(h,r)=>[[-r+1,6],[r-1,6],[r,5],[r,-5],[r-1,-6],[-r+1,-6],[-r,-5],[-r,5]].map(([x,z])=>[x+u,h,z])
      const A=ring(a,w),B=ring(b,k)
      for(let j=0;j<8;j++)quad(A[j],A[(j+1)%8],B[(j+1)%8],B[j],0x71665e,j%2?.84:1)
    }
    plate([u-l-.587,-13.04,0],[u+l+.587,-13.04,0],Z,.36,11.26,0x71685d)
  }
  // Distinct arched crossheads leave an open central silhouette. The
  // underside carries the inspection gallery and its diagonal floor beams.
  const crosshead=(h,drop,n)=>{
    const span=inner-.25
    const arch=(u,z)=>[span*Math.sin(u),h-1.19-drop*(1-Math.cos(u)),z]
    for(const sign of S){
      const z=sign*depth
      const arc=Array.from({length:n+1},(_,i)=>arch((i/n-.5)*Math.PI,z))
      sweep(arc,Z,.76,1.22,finish)
      beam([-outer,h,z],[outer,h,z],Z,1.88,1.63,web)
      beam([-outer,h+2.22,z],[outer,h+2.22,z],Z,.65,1.09,finish)
      for(let i=0;i<n;i++){
        const a=arc[i],b=arc[i+1]
        const A=[a[0],h,z],B=[b[0],h,z]
        quad(a,b,B,A,0x594943,i%4?.76:.9)
        if(i%2===0&&a[1]<h-1.44)plate(a,A,Z,.141,.77,finish)
      }
      for(let x=-24;x<24;x+=3){
        if(Math.abs(x+1.5)>outer)continue
        beam([x,h,z],[x+1.5,h+2.2,z],Z,.235,.28)
        beam([x+3,h,z],[x+1.5,h+2.2,z],Z,.224,.27)
      }
      // Outboard inspection rails and vertical stiffeners.
      const f=sign*(depth+.86)
      for(const d of [-.87,.86])plate([-outer,h+d,f],[outer,h+d,f],Z,.143,.23,flange)
      for(let i=-11;i<=11;i++){
        const x=i*span/11
        plate([x,h-.89,f],[x,h+.89,f],Z,.13,.21,finish)
        if(h<30&&sign>0)for(const d of S){
          const u=x+d*.159
          rivets([u,h-.78,f-.036],[u,h+.78,f-.036],5,.065)
        }
      }
      plate([-outer-.75,h+2.43,f],[outer+.75,h+2.43,f],Z,.176,1.15,web)
      for(let x=-outer;x<=outer;x+=2.15)plate([x,h+2.48,f],[x,h+3.71,f],Z,.071,.071)
      for(const y of [h+3,h+3.64])plate([-outer,y,f],[outer,y,f],Z,.061,.061)
    }
    for(let i=-5;i<=5;i++){
      const x=i*3.28
      beam([x,h-1,-depth],[x,h-1,depth],X,.37,.44)
      if(i<5)plate([x,h-.93,-depth],[x+3.28,h-.93,depth],Y,.265,.268,web)
      if(i%2===0&&h<30){
        plate([x-1.06,h-1.37,0],[x+1.06,h-1.37,0],Z,.41,.79,iron)
        caps.box(0xffd4a2,x,h-1.61,0,1.91,.103,.49,0,0,0,3.92)
      }
    }
  }
  crosshead(tall?18.5:18,tall?8.7:5.4,32)
  if(tall)crosshead(92,16.7,36)
  // Projecting cornices wrap around the head of each cable saddle.
  // The four stepped finials stand proud against the evening sky.
  for(const side of S){
    const c=side*(inner+outer)/2
    for(const x of [inner,outer]){
      const u=x*side
      for(const [y,r,d] of [[-.6,1.44,.9],[.1,1.58,.43],[.52,1.17,.531],[1,.924,.31]]){
        caps.cyl(finish,u,top+y,0,r,d)
      }
      caps.emit('cone',0x55483e,u,top+2.29,0,.896,2.37,.896)
      caps.cyl(iron,u,top+3.82,0,.089,2.1)
      caps.cyl(0xff4621,u,top+4.84,0,.208,.46,0,0,0,5.6)
      if(tall)for(const z of [-depth,depth]){
        plate([u,92,z],[u,104,z],Z,2.68,2.23,finish)
        for(const dir of S){
          const q=u+1.11*dir
          plate([q,92,z+1.16],[q,104,z+1.16],Z,.18,.27,flange)
        }
      }
    }
    if(!tall)plate([c-3.55,top-.8,0],[c+3.55,top-.8,0],Z,1.62,depth*2+1.3)
  }
  if(tall){
    for(const z of [-depth,depth]){
      plate([-outer,99.4,z],[outer,99.4,z],Z,6,.955,web)
      for(let x=-16.8;x<17;x+=1.53)plate([x,96.52,z],[x,102.52,z],Z,.25,1.52,finish)
      for(const h of [96.35,102.52,103.77])beam([-28,h,z],[28,h,z],Z,.738,1.86,finish)
    }
    plate([-27.61,103.61,0],[27.61,103.61,0],Z,.423,depth*2+1.36,iron)
  }
  caps.finish()
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.Float32BufferAttribute(P,3))
  geo.setAttribute('color',new T.Float32BufferAttribute(C,3))
  geo.setIndex(I)
  geo.computeVertexNormals()
  const skin=new T.Mesh(geo,weatheredSteel())
  skin.castShadow=skin.receiveShadow=true
  group.add(skin)
  const heads=new T.InstancedMesh(new T.SphereGeometry(1,7,4),
    new T.MeshStandardMaterial({color:0x807268,roughness:.54,metalness:.43}),bolts.length)
  bolts.forEach((m,i)=>heads.setMatrixAt(i,m))
  heads.name='Rivet heads'
  heads.receiveShadow=true
  group.add(heads)
  return group
}
function weatheredSteel(){
  const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:.63,metalness:.29,side:T.DoubleSide})
  mat.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec3 steelP;\n'+shader.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\nsteelP=position;')
    shader.fragmentShader=`
      varying vec3 steelP;
      float millHash(vec2 v){
        vec3 p=fract(v.xyx*vec3(.109,.137,.117));p+=dot(p.yxz,p+19.81);
        return fract((p.x+p.z)*p.y);
      }
      float scalePatch(vec2 v){
        vec2 a=floor(v),f=fract(v);f=f*f*(3.-2.*f);
        return mix(mix(millHash(a),millHash(a+vec2(1,0)),f.x),
          mix(millHash(a+vec2(0,1)),millHash(a+1.),f.x),f.y);
      }
    `+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec2 sheet=steelP.xy+vec2(.819,.131)*steelP.z;
      float closeUp=1.-smoothstep(.02,.28,length(fwidth(sheet)));
      float runoff=scalePatch(sheet*vec2(5.7,.31));
      float patina=scalePatch(sheet*1.43);
      float grain=scalePatch(sheet*vec2(38.,61.));
      float scaleRust=smoothstep(.54,.785,.37*runoff+.46*patina+.17*grain);
      diffuseColor.rgb*=.67+.38*patina+.29*runoff+.32*(grain-.5)*closeUp;
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.158,.052,.017),.54*scaleRust);
      diffuseColor.rgb*=.55+.45*smoothstep(-9.,8.,steelP.y);
    `).replace('#include <roughnessmap_fragment>',`
      #include <roughnessmap_fragment>
      roughnessFactor=clamp(roughnessFactor+.19*scaleRust+.16*(grain-.5)*closeUp,.32,.92);
    `)
  }
  return mat
}

export function spanStructure(root,track,area,wrecks){
  const trusses=[],{pose}=track,steel=0x534a46
  const V=(s,x,h)=>track.at(s,x,h).toArray()
  // Crossframes on the lower deck, with a clear overhead void at every leaf.
  for(let s=330;s<1470;s+=6){
    const {b}=area(s),gate=gates.find(g=>s+6>g.s&&s<g.end)
    const breach=wrecks.find(w=>w.s<1600&&s+6>w.s&&s<w.end)
    const end=s+6,max=breach?.side===1?-.03:gate?gate.x-.21:13.96,minX=breach?.side===-1?.03:-14.36
    const plane=(h,size,c,p=0)=>b.beam(c,V(s,minX,h),V(s,max,h),size,p)
    plane(-1.082,.54,rust)
    plane(-1.413,.177,bronze)
    plane(-.739,.253,iron)
    for(let k=minX>0?0:-12;k<=max;k+=3){
      b.beam(iron,V(s,k,-1.174),V(end,k,-1.174),.221)
      b.beam(chrome,V(s,k,-1.321),V(end,k,-1.321),.114)
      if(k+3<max)b.beam(steel,V(s,k,-1.133),V(end,k+3,-1.133),.119)
    }
    for(let i=0;i<3;i++){
      const x=-9.8+8.68*i
      if(x+1.73>max||x-1.73<minX)continue
      b.beam(iron,V(s,x-1.74,-1.52),V(s,x+1.74,-1.52),.264)
      if(s%12===6)b.beam(white,V(s,x-1.56,-1.688),V(s,x+1.56,-1.688),.105,4.71)
    }
    if(s%12!==6)continue
    for(const side of [-1,1]){
      const x=side*14.95,e=Math.min(1470,s+12)
      const w=wrecks.find(w=>w.s<1600&&s+12>w.s&&s<w.end&&w.side===side)
      const part=w?pose(node(root),s,x):null
      if(w){part.updateMatrixWorld();trusses.push({part,side,s,x,w})}
      const kitPart=w?kit(part):b
      const p=(station,h,o=0)=>{
        const a=track.at(station,x+side*o,h)
        return (w?part.worldToLocal(a):a).toArray()
      }
      const strut=(a,y,d,h,size,color=rust,offset=0)=>kitPart.beam(color,p(a,y,offset),p(d,h,offset),size)
      for(const y of [-9.75,-8.2,-1.42,-.54,.45])strut(s,y,e,y,.381,iron)
      for(let n=0;n<2;n++){
        const start=s+n*6,z=start+6
        strut(start,-8.68,start,.51,.604)
        strut(start,-8.71,z,-1.42,.396)
        strut(start,-1.42,z,-8.71,.369,rust,.24)
        for(const k of [-1,1])strut(start,-8.51,start,-1.38,.184,0xa06748,k*.391)
        for(let m=0;m<8;m++){
          const y=-8+m*.896
          kitPart.box(0x826048,...p(start,y,-.359),.083,.175,.244)
        }
      }
      for(let j=0;j<6;j++)strut(s+j*2,-1.52,s+j*2+2,.39,.118,bronze)
      if(w)kitPart.finish()
    }
  }
  const prototypes=[towerPrototype(false),towerPrototype(true)]
  const towers=[384,681,1014,1284,1464].map(s=>{
    const tower=prototypes[+(s===681||s===1284)].clone()
    track.pose(tower,s+3.5)
    root.add(tower)
    return {s,tower,heads:tower.getObjectByName('Rivet heads')}
  })
  // A bundled catenary carries all intermediate hangers. Its saddle heights
  // include the uphill grade and vary by station, unlike the deck coordinates.
  for(const [from,to,a,c,dip] of [[103,685,11,131,19],[685,1281,131,131,78],[1281,1560,131,21,17]]){
    const h=u=>a+(c-a)*u-4*dip*u*(1-u)
    for(let j=0;j<57;j++)for(const side of [-1,1]){
      const f=j/57,v=(j+1)/57,s=from+(to-from)*f,e=from+(to-from)*v,{b}=area(s)
      const y=h(f)-track.height(s),y2=h(v)-track.height(e),x=side*17.68
      // Galvanised strand bundle, paired inspection lines and banded sockets.
      const cable=(off,rise)=>[V(s,x+off,y+rise),V(e,x+off,y2+rise)]
      b.rod(0x473c34,...cable(0,0),.435)
      for(let k=0;k<9;k++){
        const a=2*Math.PI*k/9
        b.rod(k%2?0x514337:0x635548,...cable(.413*Math.cos(a),.413*Math.sin(a)),.063)
      }
      for(const i of [-1,1]){
        b.rod(0x917f6e,...cable(i*.46,.91),.033)
        b.rod(0x706451,V(s,x+i*.39,y+.27),V(s,x+i*.46,y+.91),.033)
      }
      const band=(d,h=0,offset=0)=>V(s+d,x+offset,y+(y2-y)*d/(e-s)+h)
      b.rod(0x574a3d,band(-.27),band(.27),.536)
      for(const k of [-1,1]){
        b.rod(0x8c7a69,band(k*.226-.036),band(k*.226+.036),.57)
        b.box(iron,...band(0,-.236,k*.439),.235,.395,.481)
        b.rod(chrome,band(0,-.194,k*.469),band(0,-.194,k*.61),.064)
      }
      if(y>4){
        const branch=side>0&&(s>=145&&s<330||s>1470&&s<1590)
        const h=branch?deckHeight(s,1):0
        b.rod(steel,V(s,x,y),V(s,x,h-1.31),.081)
        b.rod(chrome,V(s,x+.35,y),V(s,x+.35,h+.97),.045)
        b.beam(rust,V(s,x,h-1.25),V(s,side*13.72,h-.36),.741)
        b.beam(iron,V(s,x,h+1.57),V(s,side*14.22,h+.15),.38)
        b.beam(iron,V(s,x,h-1.23),V(s,x,h+1.63),.335)
        b.beam(bronze,V(s,x,h-1.03),V(s,side*14.12,h+.36),.195)
        if(branch||s<145){
          const z=side>0?deckHeight(e,1):0
          b.beam(rust,V(s,x,h-.56),V(e,x,z-.56),.297)
          b.beam(steel,V(s,x,h+.34),V(e,x,z+.34),.188)
          b.beam(iron,V(s,x,h-.56),V(e,x,z+.34),.143)
        }
      }
    }
  }
  for(const {s,x,w} of barriers){
    const g=track.pose(node(area(s).g),s,x,-8.89),b=kit(g)
    b.box(carbon,0,.79,0,w,1.51,1.67)
    b.box(iron,0,1.68,0,w+.07,.287,1.46)
    b.box(0x877468,0,.17,0,w+.2,.283,2.1)
    for(let k=-1;k<=1;k++)b.box(0x564945,k*w*.33,1.988,0,w*.28,.651,1.14,-.24)
    const n=Math.floor(w/.57)
    for(let i=0;i<n;i++){
      const u=(i-(n-1)/2)*(w-.17)/n
      for(const j of [0,1]){
        b.box(i%2?0x191b1e:stripe,u,.664+.723*j,.91,.59,.739,.152,0,0,(x>0?1:-1)*.407,.99)
      }
      b.box(steel,u,1.824,0,.176,.182,1.721)
      b.box(0x737375,u,.28,.991,.081,.062,.065)
      if(i%3===1)b.box(0xff5913,u,1.68,.821,.24,.148,.13,0,0,0,4.8)
    }
    for(const dir of [-1,1]){
      const u=(w/2-.269)*dir
      b.box(iron,u,1.064,1.011,.425,2.19,.366)
      for(let k=0;k<4;k++)b.box(0x987a64,u,.37+k*.49,1.226,.17,.13,.121)
      b.cyl(chrome,u,2.26,0,.16,.47)
      b.cyl(orange,u,2.55,0,.163,.31,0,0,0,4.21)
      b.box(iron,u,.25,1.22,.696,.328,.65)
    }
    b.finish()
  }
  // Merge guidance is painted onto the sloping road, with warning bollards
  // outside the two clear lanes. A driver can see both the exit and divider.
  for(const s of [1470,2480])for(const level of [0,1]){
    const dir=level?1:-1
    for(let j=0;j<8;j++){
      const station=s-55+j*6.51
      const b=area(station).b,x=-dir*(track.width(station)-1.1)*(1-j/8)
      const point=(q,u,h)=>V(q,u,h+deckHeight(q,level))
      for(const k of [-1,1]){
        b.beam(0xefad45,point(station+k*1.15,x-.55*dir,.036),point(station,x+1.19*dir,.036),.187,1.21)
        b.beam(0xe8c493,point(station+k*1.15,x-1.09*dir,.029),point(station,x+.65*dir,.029),.074,.97)
      }
    }
  }
  return station=>{
    for(const {s,tower,heads} of towers){
      tower.visible=s>station-72&&s<station+1540
      heads.visible=Math.abs(s-station)<154
    }
    for(const {part,side,s,x,w} of trusses){
      const t=Math.max(0,w.age-.1-(s-w.s)*.014)
      pose(part,s,x+side*Math.min(5,t*2.3),-Math.min(100,t*t*5.37))
      part.rotation.z=side*Math.min(1.9,t*1.22)
      part.rotation.x=-Math.min(.97,t*.42)
      part.visible=t<4
    }
  }
}
