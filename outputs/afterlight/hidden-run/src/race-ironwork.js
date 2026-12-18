import * as T from 'three'
import {gates,deckHeight} from './race-decks.js'
import {randomStream} from './gaussian.js'

const {PI}=Math
const iron=0x554641,oxide=0x824730,zinc=0xb1a48c,steel=0x717174,dark=0x282426
function section(points){
  const shape=new T.Shape(points.map(([x,y])=>new T.Vector2(x,y)))
  return new T.ExtrudeGeometry(shape,{depth:1,bevelEnabled:false}).translate(0,0,-.5)
}
// Roll-formed W-beam, rolled I-section and a cropped triangular gusset.
const guard=section([[-.42,-.5],[.22,-.41],[.48,-.23],[.12,0],[.48,.23],[.22,.41],
  [-.42,.5],[-.42,.4],[.13,.33],[.32,.23],[-.06,0],[.32,-.23],[.13,-.33],[-.42,-.4]])
const beam=section([[-.5,-.5],[.5,-.5],[.5,-.4],[.076,-.4],[.076,.4],[.5,.4],
  [.5,.5],[-.5,.5],[-.5,.4],[-.076,.4],[-.076,-.4],[-.5,-.4]])
const gusset=section([[-.5,.5],[.5,.5],[.5,.29],[-.27,-.5],[-.5,-.5]])
const tube=new T.CylinderGeometry(.5,.5,1,8).rotateX(PI/2)
const cap=new T.CylinderGeometry(.416,.5,1,6).rotateX(PI/2)
const coating=new T.MeshPhongMaterial({color:0xffffff,shininess:16,specular:0x585044})
coating.onBeforeCompile=s=>{
  s.vertexShader='varying vec3 plateP;\n'+s.vertexShader.replace('#include <begin_vertex>',`
    #include <begin_vertex>
    plateP=(instanceMatrix*vec4(position,1.)).xyz;
  `)
  s.fragmentShader=`
    varying vec3 plateP;
    float mill(vec3 v){
      v=fract(v*.1031);v+=dot(v,v.yxz+33.33);
      return fract((v.x+v.y)*v.z);
    }
    float scaleRust(vec3 p){
      vec3 u=fract(p);u=u*u*(3.-2.*u);
      vec3 i=floor(p),d=vec3(1,0,0);
      return mix(mix(mill(i),mill(i+d),u.x),mix(mill(i+d.yxy),mill(i+d+d.yxy),u.x),u.y);
    }
  `+s.fragmentShader.replace('#include <opaque_fragment>',`
    vec2 uv=vec2(plateP.z+.93*plateP.x,plateP.y);
    float wear=scaleRust(vec3(uv*vec2(2.2,1.1),5.));
    float streak=scaleRust(vec3(uv*vec2(21.,.83),17.));
    float scratch=scaleRust(vec3(uv*vec2(4.,87.),8.));
    float chips=smoothstep(.58,.83,.34*streak+.52*wear+.22*scratch);
    float detail=1.-smoothstep(.028,.29,length(fwidth(uv)));
    outgoingLight*=mix(.85,.65+.32*wear+.35*scratch,detail);
    outgoingLight=mix(outgoingLight,outgoingLight*vec3(.93,.394,.179),chips);
    #include <opaque_fragment>
  `)
}

export function ironwork(root,track){
  const chunks=new Map(),rng=randomStream(64112)
  const q=new T.Quaternion(),m=new T.Matrix4(),c=new T.Color()
  const zAxis=new T.Vector3(0,0,1),v=new T.Vector3(),pos=new T.Vector3(),scale=new T.Vector3()
  const P=(s,x,y)=>track.at(s,x,y)
  let sets
  function add(type,p,w,h,d,color){
    let list=sets.get(type)
    if(!list)sets.set(type,list=[])
    m.compose(p,q,scale.set(w,h,d))
    c.set(color).multiplyScalar(.77+rng()*.37)
    list.push(...m.elements,c.r,c.g,c.b)
  }
  function run(type,a,b,w,h,color){
    v.subVectors(b,a)
    const d=v.length()
    v.normalize()
    // Keep the up vector stable when a straight approaches world -Z.
    // Longitudinal sections are symmetric under reversal of their axis.
    if(v.z<-.9)v.negate()
    q.setFromUnitVectors(zAxis,v)
    add(type,pos.lerpVectors(a,b,.5),w,h,d,color)
  }
  for(let s=102;s<1590;s+=6){
    const key=Math.floor(s/144)
    sets=chunks.get(key)
    if(!sets)chunks.set(key,sets=new Map())
    const span=s>=330&&s<1470
    for(const sign of [-1,1]){
      // Keep the complete lifting leaf and the two falling truss bays clear.
      if(sign===1&&(gates.some(g=>s+6>=g.s-1&&s<=g.end+1)||s>=864&&s<=918)||
        sign===-1&&s>=1236&&s<=1290)continue
      const x=14*sign
      for(const level of span?[0,1]:[+(s>=144&&sign===1)]){
        const rail=(u,a,h)=>P(u,x+a*sign,h+deckHeight(u,level))
        // Folded galvanized barrier lies inside the envelope of the curb.
        run(guard,rail(s,-.128,.839),rail(s+6,-.128,.839),.133,.337,zinc)
        run(beam,rail(s+2.94,.037,.098),rail(s+2.94,.037,1.159),.199,.168,iron)
        for(const h of [.775,.946]){
          run(cap,rail(s+2.94,-.145,h),rail(s+2.94,-.233,h),.071,.071,dark)
        }
      }
      if(!span)continue
      const point=(offset,h,d=0)=>P(s+d,sign*(14+offset),h)
      // Insulated longitudinal water main with stepped clamping flanges.
      for(const [off,h,r,col] of [[.24,-2.33,.267,oxide],[.48,-2.8,.135,steel]]){
        run(tube,point(off,h),point(off,h,6),r,r,col)
        run(tube,point(off,h,.11),point(off,h,.31),r*1.53,r*1.53,zinc)
      }
      if(s%12!==6)continue
      const angle=-track.angle(s)
      // Knee stiffeners transfer loads from the crossframe to the column.
      for(const edge of [-1,1]){
        q.setFromEuler(new T.Euler(0,angle+(edge>0?0:PI),0,'YXZ'))
        add(gusset,point(.67,-2.27,.69*edge),1.94,1.96,.146,oxide)
      }
      run(beam,point(.44,-4.615),point(-2.63,-1.62),.207,.365,iron)
      run(beam,point(.625,-7.62),point(.625,-1.51),.318,.473,steel)
      for(const h of [-6.96,-4.36,-1.93]){
        run(tube,point(.327,h),point(.316,h+.36),.459,.459,iron)
        for(const d of [-.139,.139])run(cap,point(.23,h+.181,d),point(.048,h+.181,d),.104,.104,zinc)
      }
      // Ceiling service conduits and pendants stay above the tram roof.
      const cx=sign*11.36
      for(const a of [-.166,.166]){
        run(tube,P(s,cx+a,-1.741),P(s+6,cx+a,-1.741),.146,.146,steel)
        if(!(sign>0&&(gates.some(g=>s+12>=g.s-1&&s<=g.end+1)||s+6>=864&&s<918)||
          sign<0&&s+6>=1236&&s<1290)){
          run(tube,P(s+6,cx+a,-1.741),P(s+12,cx+a,-1.741),.146,.146,steel)
        }
      }
      for(const a of [-1,1]){
        const u=sign*9.8+a*1.34
        run(tube,P(s,u,-1.07),P(s,u+a*.24,-1.741),.096,.096,iron)
      }
    }
  }
  const batches=[]
  for(const [key,types] of chunks){
    const node=new T.Group()
    node.name='Riveted steelwork '+key
    root.add(node)
    for(const [geom,arr] of types){
      const mesh=new T.InstancedMesh(geom,coating,arr.length/19)
      for(let k=0;k<mesh.count;k++){
        mesh.setMatrixAt(k,m.fromArray(arr,k*19))
        mesh.setColorAt(k,c.fromArray(arr,k*19+16))
      }
      mesh.receiveShadow=true
      mesh.computeBoundingSphere()
      node.add(mesh)
    }
    batches.push([node,key*144])
  }
  const draw=(s,t)=>{for(const [node,start] of batches)node.visible=s>=start-322&&s<start+181}
  draw(0,0)
  return draw
}
