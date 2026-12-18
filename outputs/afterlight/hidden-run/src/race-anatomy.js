import * as T from 'three'
import {randomStream} from './gaussian.js'

export const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z)
export const {sin,cos,PI,sqrt,max,min,abs,pow}=Math
export const {smoothstep:ss,lerp,clamp}=T.MathUtils
export const tau=2*PI
export function joint(parent,name,x=0,y=0,z=0){
  const part=new T.Group()
  part.name=name;part.position.set(x,y,z);parent.add(part)
  return part
}

// Pigment and relief fields follow each anatomical segment in its own rest
// coordinates. A small, periodic field of numbers provides broad variation,
// fine directional fibres and crocodilian scales at independent frequencies.
export function hide(){
  const random=randomStream(401673),w=256,data=new Uint8Array(w*w*4)
  const cells=Array.from({length:16*16},()=>[.2+.6*random(),.2+.6*random(),.4+.6*random()])
  for(let y=0;y<w;y++)for(let x=0;x<w;x++){
    const i=4*(x+y*w),u=x/16,v=y/16
    let nearest=10,next=11,id=0
    for(let a=(u|0)-1;a<=(u|0)+1;a++)for(let b=(v|0)-1;b<=(v|0)+1;b++){
      const [j,k,l]=cells[(a&15)+16*(b&15)],dist=(u-a-j)**2+(v-b-k)**2
      if(dist<nearest){next=nearest;nearest=dist;id=l}
      else if(dist<next)next=dist
    }
    data[i]=255*random()
    data[i+1]=255*ss(sqrt(next)-sqrt(nearest),.028,.205)*(.9-.54*nearest)
    data[i+2]=255*id
    data[i+3]=255
  }
  const texture=new T.DataTexture(data,w,w)
  texture.wrapS=texture.wrapT=T.RepeatWrapping
  texture.magFilter=T.LinearFilter;texture.minFilter=T.LinearMipmapLinearFilter
  texture.generateMipmaps=true;texture.needsUpdate=true
  const clock={value:0}
  const mat=new T.MeshPhongMaterial({vertexColors:true,specular:0x4c4641,shininess:34})
  mat.onBeforeCompile=shader=>{
    shader.uniforms.grainField={value:texture}
    shader.uniforms.fibreClock=clock
    const prefix='varying vec3 restPoint,restAxis;varying float hideKind;\n'
    shader.vertexShader=prefix+'attribute float tissue;uniform float fibreClock;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      hideKind=tissue;restPoint=position;restAxis=normal;
      if(tissue>4.5 && tissue<5.5){
        float d=tissue-5.;
        transformed.xz+=vec2(.08,.057)*d*sin(dot(position,vec3(1.17,.96,1.85))+fibreClock*8.);
      }`)
    shader.fragmentShader=prefix+`
      uniform sampler2D grainField;
      vec3 pattern(vec3 p,vec3 w){
        return w.x*texture2D(grainField,p.yz).rgb+w.y*texture2D(grainField,p.xz).rgb+w.z*texture2D(grainField,p.xy).rgb;
      }
    `+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      vec3 r=restPoint;
      vec3 w=pow(abs(restAxis),vec3(5.));w/=max(.001,w.x+w.y+w.z);
      float pigment=pattern(.051*r,w).r;
      float detail=pattern(r*.48,w).r;
      float ridge=0.;
      if(abs(hideKind-3.)<.4){
        vec3 scale=pattern(r*.435+.006*pigment,w);
        float spot=pattern(r*.012,w).r;
        ridge=scale.g*.021+detail*.008;
        diffuseColor.rgb*=(.53+.26*scale.b+.39*scale.g+.12*detail)*(.55+.83*pigment);
        diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.42,.37,.32),smoothstep(.55,.71,spot));
      }else if(abs(hideKind-1.)<.42 || (hideKind>4.5 && hideKind<5.5)){
        float fibre=texture2D(grainField,vec2((r.x+r.z)*.83,r.y*.040)).r;
        diffuseColor.rgb*=.43+.75*fibre+.41*pigment;
        ridge=(fibre-.5)*.0032;
      }else if(hideKind<.5){
        ridge=(detail-.5)*.013+(pigment-.5)*.015;
        diffuseColor.rgb*=.54+.53*pigment+.35*detail;
      }else if(abs(hideKind-2.)<.5){
        diffuseColor.rgb*=.92+.16*detail;
      }
    `).replace('#include <normal_fragment_maps>',`
      #include <normal_fragment_maps>
      vec3 dx=dFdx(-vViewPosition),dy=dFdy(-vViewPosition);
      vec3 tx=cross(dy,normal),ty=cross(normal,dx);
      float determinantN=dot(dx,tx);
      vec3 bump=sign(determinantN)*(tx*dFdx(ridge)+ty*dFdy(ridge));
      normal=normalize(normal-bump/max(abs(determinantN),.00002));
    `).replace('#include <opaque_fragment>',`
      float rim=pow(1.-abs(clamp(dot(normal,normalize(vViewPosition)),-1.,1.)),3.);
      if(hideKind>4.5 && hideKind<5.5){
        outgoingLight=reflectedLight.directDiffuse+reflectedLight.indirectDiffuse;
        outgoingLight+=vec3(.124,.086,.058)*rim*(.4+pigment)*(.76+hideKind-5.);
        outgoingLight+=vec3(.023,.026,.034)*smoothstep(-.55,.97,normal.y)*(.3+detail);
      }else if(hideKind<1.5){
        outgoingLight-=.77*(reflectedLight.directSpecular+reflectedLight.indirectSpecular);
        outgoingLight+=rim*vec3(.083,.061,.049);
        outgoingLight+=vec3(.053,.061,.078)*smoothstep(-.49,.95,dot(normal,vec3(-.37,.87,.32)))*(.57+.59*pigment);
      }else if(abs(hideKind-4.)<.5)outgoingLight+=diffuseColor.rgb*.71;
      else if(abs(hideKind-3.)<.5)outgoingLight+=vec3(.053,.086,.073)*rim;
      #include <opaque_fragment>
    `)
  }
  return {mat,clock}
}

// All surfaces in one joint are batched into one indexed mesh. Profiles are
// [axial location, two radii, two optional offsets] evaluated as cubic curves.
export class Sculpt {
  constructor(root,mat,seed){
    this.root=root;this.mat=mat;this.random=randomStream(seed)
    this.pos=[];this.index=[];this.colors=[];this.kind=[]
    this.fibres=[];this.color=new T.Color()
  }
  vertex(x,y,z,color,kind,k=1){
    this.pos.push(x,y,z);this.kind.push(kind)
    this.colors.push(color.r*k,color.g*k,color.b*k)
  }
  rings(N,J,sample,color,kind=0,count=0,coat=.56){
    const start=this.pos.length/3
    this.color.set(color)
    for(let j=0;j<=J;j++)for(let i=0;i<N;i++){
      const a=i*tau/N,u=j/J,r=sample(u,cos(a),sin(a),a)
      this.vertex(r.x,r.y,r.z,this.color,kind,(r.shade??1)*(.945+this.random()*.11))
      if(j){
        const p=start+j*N+i,q=start+j*N+(i+1)%N
        this.index.push(p-N,p,q,p-N,q,q-N)
      }
    }
    if(count)this.fibres.push([start,N,J,count,coat,this.color.clone()])
    return this
  }
  loft(axis,rows,color,kind=0,N=24,sub=3,hair=0,length=.62,sculpt){
    const out=V(),n=rows.length-1,at=(i,j)=>rows[clamp(i,0,n)][j]??0
    const val=[0,0,0,0,0];let before=-1
    return this.rings(N,n*sub,(f,c,s,a)=>{
      if(before!==f){
        const i=min(n-1,f*n|0),t=f*n-i
        for(let j=0;j<5;j++){
          const A=at(i-1,j),B=at(i,j),C=at(i+1,j),D=at(i+2,j)
          val[j]=B+(C-B)*t*t*(3-2*t)+.5*t*(1-t)*((1-t)*(C-A)-t*(D-B))
        }
        before=f
      }
      const [d,r,w,h,k]=val
      if(axis==='y')out.set(h+c*max(.001,r),d,k+s*max(.001,w))
      if(axis==='z')out.set(h+c*max(.001,r),k-s*max(.001,w),d)
      if(axis==='x')out.set(d,h+c*max(.001,r),k-s*max(.001,w))
      out.shade=1
      if(sculpt)sculpt(out,f,c,s,a)
      return out
    },color,kind,hair,length)
  }
  mass(center,scale,color,kind=0,rotation=null,hair=0,length=.62,N=18){
    const out=V(),q=rotation?new T.Quaternion().setFromEuler(new T.Euler(...rotation)):null
    return this.rings(N,Math.max(7,N*2/3|0),(t,c,s)=>{
      const r=sin(t*PI)
      out.set(scale[0]*r*c,-cos(t*PI)*scale[1],scale[2]*r*s)
      if(q)out.applyQuaternion(q)
      out.x+=center[0];out.y+=center[1];out.z+=center[2]
      return out
    },color,kind,hair,length)
  }
  // Parallel-transport frame on a swept, tapering tendon, tusk or fold.
  tube(points,radius,color,kind=0,N=9,sub=3){
    const path=new T.CatmullRomCurve3(points.map(p=>V(...p)))
    const J=(points.length-1)*sub
    const tangent=V(),point=V(),v=V(),out=V(),u=V()
    let before=-1,r
    return this.rings(N,J,(t,c,s)=>{
      if(before!==t){
        path.getPoint(t,point);path.getTangent(t,tangent)
        if(t===0)abs(tangent.x)>.86?u.set(0,1,0):u.set(1,0,0)
        v.crossVectors(u,tangent).normalize()
        u.crossVectors(tangent,v).normalize()
        const k=t*(radius.length-1),i=min(radius.length-2,k|0)
        r=lerp(radius[i],radius[i+1],k-i)
        before=t
      }
      return out.copy(point).addScaledVector(u,c*r).addScaledVector(v,s*r)
    },color,kind)
  }
  finish(){
    const g=new T.BufferGeometry()
    const coverage=this.fibres.reduce((n,p)=>n+p[3],0)
    if(coverage){
      const base=new T.BufferGeometry()
      base.setAttribute('position',new T.Float32BufferAttribute(this.pos,3));base.setIndex(this.index);base.computeVertexNormals()
      const v=base.attributes.position,n=base.attributes.normal
      const rnd=this.random,O=V(),A=V(),B=V(),normal=V(),U=V(),W=V(),dir=V(),P=V(),tmp=V()
      for(const [start,N,J,count,length,tint] of this.fibres){
        for(let f=0;f<count;f++){
          const a=rnd()*N,b=(.024+.952*rnd())*J,i=a|0,j=b|0,ld=start+N*j+i,rd=start+N*j+(i+1)%N
          const interp=(attr,out)=>{
            A.fromBufferAttribute(attr,ld).lerp(tmp.fromBufferAttribute(attr,rd),a-i)
            B.fromBufferAttribute(attr,ld+N).lerp(tmp.fromBufferAttribute(attr,rd+N),a-i)
            out.lerpVectors(A,B,b-j)
          }
          interp(v,O);interp(n,normal);normal.normalize()
          const l=length*(.32+.77*rnd()),w=l*(.021+.05*rnd()),k=.46+rnd()**2*1.86
          dir.copy(normal).multiplyScalar(.66)
          dir.x+=.18*(rnd()-.5);dir.y+=-.64+.34*(rnd()-.5);dir.z+=.37*(rnd()-.63)
          dir.normalize()
          U.set(rnd()-.5,rnd()-.5,rnd()-.5).cross(dir).normalize()
          W.crossVectors(dir,U)
          O.addScaledVector(normal,-.018)
          const idx=this.kind.length
          for(let j=0;j<2;j++)for(let i=0;i<3;i++){
            const rr=j?w*.58:w
            P.copy(O).addScaledVector(U,cos(i*tau/3)*rr).addScaledVector(W,sin(i*tau/3)*rr)
            if(j)P.addScaledVector(dir,l*.49).addScaledVector(normal,l*.075)
            this.vertex(P.x,P.y,P.z,tint,j?5.19:5,k*(j?1.24:.59))
            if(j){
              const a=idx+i,b=idx+(i+1)%3
              this.index.push(a,b,b+3,a,b+3,a+3,a+3,b+3,idx+6)
            }
          }
          P.copy(O).addScaledVector(dir,l);P.y-=.075*l
          this.vertex(P.x,P.y,P.z,tint,5.395,k*1.72)
          this.index.push(idx,idx+2,idx+1)
        }
      }
      base.dispose()
    }
    g.setIndex(this.index)
    g.setAttribute('position',new T.Float32BufferAttribute(this.pos,3))
    g.setAttribute('color',new T.Float32BufferAttribute(this.colors,3))
    g.setAttribute('tissue',new T.Float32BufferAttribute(this.kind,1))
    g.computeVertexNormals();g.computeBoundingSphere()
    const mesh=new T.Mesh(g,this.mat)
    mesh.name=this.root.name+' • anatomy';this.root.add(mesh)
    this.pos=this.colors=this.index=this.fibres=this.kind=null
    return mesh
  }
}

const up=V(0,1,0),d=V(),pole=V()
export function aim(part,A,B,length){
  part.position.copy(A)
  d.subVectors(B,A)
  part.scale.y=d.length()/length
  part.quaternion.setFromUnitVectors(up,d.normalize())
}
export function bend(out,A,B,p,L,R){
  d.subVectors(B,A)
  const distance=max(.001,d.length())
  d.multiplyScalar(1/distance)
  const l=(L*L-R*R+distance*distance)/(2*distance)
  pole.copy(p).addScaledVector(d,-p.dot(d)).normalize()
  return out.copy(A).addScaledVector(d,l).addScaledVector(pole,sqrt(max(.21,L*L-l*l)))
}
