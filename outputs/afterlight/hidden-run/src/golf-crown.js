import * as T from 'three'
import {put,tw,sin,cos,lerp,smooth,noise,V} from './games-core.js'
import {randomStream} from './gaussian.js'

// The grass, leaves and overhanging clusters are closed, faceted solids.
// Their axes and colours vary per instance, with separate detail near the tee.
function foliage(root){
  const leaf=new T.BufferGeometry(),pos=[],faces=[]
  for(const [y,r,lean] of [[0,.05,0],[.39,1,.07],[.72,.72,.19],[1,.016,.49]]){
    const k=pos.length/3
    pos.push(-r,y,lean, 0,y,lean-.27*r, r,y,lean, 0,y,lean+.26*r)
    if(k)for(let i=0;i<4;i++){
      const a=k+i,b=k+(i+1)%4
      faces.push(a-4,a,b,b,b-4,a-4)
    }
  }
  faces.push(0,1,2,2,3,0,12,15,14,14,13,12)
  leaf.setAttribute('position',new T.Float32BufferAttribute(pos,3))
  leaf.setIndex(faces);leaf.computeVertexNormals()
  const mesh=new T.InstancedMesh(leaf,new T.MeshLambertMaterial({side:T.DoubleSide}),26000)
  const obj=new T.Object3D(),color=new T.Color()
  let count=0
  root.add(mesh)
  return {
    add(x,y,z,w,l,r,a,color0,shine){
      obj.position.set(x,y,z);obj.scale.set(w,l,w)
      obj.rotation.set(r,a,0,'YXZ');obj.updateMatrix()
      mesh.setMatrixAt(count,obj.matrix)
      mesh.setColorAt(count++,color.set(color0).multiplyScalar(shine))
    },
    finish(){
      if(count>mesh.count)throw Error('Invalid leaf count')
      mesh.count=count;mesh.computeBoundingSphere()
    }
  }
}

// Each bumper has an extruded aluminium rim, enamel inset and rubber return.
function bumper(root,b,x,y,z,sign){
  const shape=new T.Shape()
  shape.moveTo(-1.95,-.43);shape.lineTo(1.95,-.43)
  shape.bezierCurveTo(2.66,-.41,2.64,.39,1.88,.54)
  shape.lineTo(-1.93,.54);shape.bezierCurveTo(-2.74,.46,-2.72,-.38,-1.95,-.43)
  const base=new T.Group()
  base.position.set(x,y,z);base.rotation.y=.123*sign;root.add(base)
  for(const [sy,h,col,w,l] of [[-.36,.31,0x1d2032,1,1],[0,.09,0xd8dfed,1.01,1.04],[.094,.052,0x99223b,.89,.66]]){
    const geo=new T.ExtrudeGeometry(shape,{curveSegments:10,depth:h,bevelSize:.061,bevelThickness:.038,bevelSegments:3})
    const panel=put(base,geo,new T.MeshPhongMaterial({color:col,specular:0xcccccc,shininess:47}),0,sy,0,-Math.PI/2)
    panel.scale.set(w,l,1)
  }
  for(const s of [-1,1]){
    const mount=[x+s*1.65,y-.27,z-sign*s*.208]
    b.rod(0x606268,mount,[mount[0],y-1.65,mount[2]-2.93],.107)
    b.rod(0x353940,mount,[mount[0]-.42*s,y-.58,mount[2]-2.49],.087)
  }
}

export function courseBuilder(root,b){
  const geo=new T.BufferGeometry(),points=[],colors=[],index=[],cover=[]
  const leaf=foliage(root),r=randomStream(551788)
  const grass=new T.Color(0x40731f),fair=new T.Color(0x9ab943),sand=new T.Color(0xd7c496)
  const rock=new T.Color(0x393341),iron=new T.Color(0x715344),moss=new T.Color(0x284623)
  function island(x,y,z,s,tree){
    const hero=x===0,phi=r()*tw,N=hero?176:72,J=hero?50:24,K=hero?32:17
    const shape=a=>1+.124*sin(a*3+phi)+.053*sin(a*5-phi)+.025*sin(a*9+2*phi)
    const spot=(u,v)=>hero?1-smooth(Math.hypot((u-.147)*.78,(v-.424)*1.08),.319,.608):0
    function turf(u,v){
      const m=u*u+v*v
      const f=.227-.114*m-.075*m*m+.032*sin(8*u+phi)*sin(5*v-phi)+.025*sin(7*v)
      return lerp(f,.19,spot(u,v))
    }
    const ground=y+.19*s
    for(let j=0;j<=J+K;j++){
      const start=points.length/3
      for(let i=0;i<N;i++){
        const a=i*tw/N,base=shape(a),k=(j-J)/K
        const U=base*cos(a),W=.863*base*sin(a)
        const q=Math.min(j/J,1)
        let u=q*U,v=q*W,f=turf(u,v),col
        if(k<=0){
          const g=Math.max(spot(u,v),1-smooth(Math.hypot(u+.192,v+.022),.442,.527))
          const bunker=1-smooth(Math.hypot((u+.452)*.81,(v-.142)*1.481),.15,.182)
          col=grass.clone().lerp(fair,g).lerp(sand,bunker)
          const shadow=hero?.64*Math.exp(-(((u-.372)*4)**2+((v-.474)*13)**2))+.5*Math.exp(-(((u-.66)*4)**2+((v+.043)*4)**2)):0
          col.multiplyScalar((.873+.057*cos((u-v)*33)+.055*r()+.599*spot(u,v))*(1-shadow)*(1-.13*smooth(q,.87,1)))
          f-=bunker*.031
        }else{
          const strata=sin(11*k+phi+.54*sin(5*a))*.042+.018*sin(42*k+2*sin(a*3))
          const fissure=.054*sin(12*a+phi+1.2*k)+.026*cos(23*a+1.1*k)+.018*cos(43*a-1.3*k)
          const fall=(.994-.17*k-.18*k**3)*(1-smooth(k,.804,1))
          const t=fall+smooth(k,0,.072)*(1-smooth(k,.76,1))*(strata+fissure+(r()-.5)*.046)
          u*=t;v*=t
          f=lerp(f,-.69,k)+(.043*cos(6*a+phi)+.071*sin(a*3+phi)-.13)*sin(k*Math.PI)+.032*(r()-.5)*sin(k*Math.PI)
          const damp=smooth(.251+.087*sin(13*a)+.12*sin(7*a)-k,0,.21)
          col=rock.clone().lerp(iron,.43+.34*sin(36*k+3*cos(a*2+phi))).lerp(moss,damp)
          col.multiplyScalar((.58+.63*r()+.23*cos(98*k+sin(9*a)))*(1-.46*smooth(k,.44,.92)))
        }
        points.push(x+u*s,y+f*s,z+v*s);colors.push(col.r,col.g,col.b);cover.push(k)
        if(j>0){
          const a=start+i,c=start+(i+1)%N
          index.push(a-N,c-N,a,a,c-N,c)
        }
      }
    }
    for(let j=0;j<(hero?4100:200);j++){
      const a=r()*tw,t=shape(a)*Math.sqrt(r()),u=cos(a)*t,v=.863*sin(a)*t
      if(Math.hypot((u+.452)*.81,(v-.142)*1.481)<.173)continue
      const w=.007+r()*.014,h=(.029+.069*r())*(1-.42*spot(u,v))
      leaf.add(x+u*s,y+s*turf(u,v)-.014,z+v*s,w,h,.32*r(),r()*tw,spot(u,v)>.2?0xa4be3f:0x5c932c,.72+r()*.58)
    }
    // Hanging mats and slender roots break up the edge of the sod.
    for(let i=0;i<(hero?64:16);i++){
      const a=tw*r(),t=shape(a),u=t*cos(a),v=.863*t*sin(a),f=turf(u,v)
      const H=.049+r()**2*.284,len=hero?26:9
      for(let j=0;j<len;j++){
        const d=j/len,depth=1+.018*r()-.068*d*d
        leaf.add(x+s*(depth*u+(.5-r())*.047),y+s*(f-H*d),z+s*(depth*v+(.5-r())*.047),
          s*(.006+.009*r()),s*(.027+.054*r()),2.44+r()*.89,tw*r(),0x47762a,(1-.5*d)*(.61+r()))
      }
    }
    if(tree){
      const u=hero?.687:.496,v=-.197,X=x+u*s,Z=z+v*s,F=y+s*turf(u,v)
      const pt=(i,j,k)=>[X+i*s,F+j*s,Z+k*s]
      for(let i=0;i<6;i++)b.limb(0x493623,pt(0,.068,0),pt(.105*sin(i),-.056,.13*cos(i)),s*.017)
      b.limb(0x46372c,pt(0,-.056,0),pt(.014,.391,0),s*.037)
      for(let j=0;j<12;j++){
        const a=j*2.4,t=.147*r()+.09,dx=t*cos(a),dz=t*sin(a)
        const dy=.387+.253*r(),start=pt(.007,.16+.2*r(),0),fork=pt(.62*dx,.77*dy,.61*dz)
        b.limb(0x4d3825,start,fork,s*.019)
        b.limb(0x4b392d,fork,pt(dx,dy,dz),s*.012)
        for(let n=0;n<5;n++){
          const A=n*1.257+dx,ox=dx+.095*cos(A),oz=dz+.105*sin(A),oy=dy+.086*(r()-.22)
          b.rod(0x44311c,pt(dx,dy,dz),pt(ox,oy,oz),s*.004)
          const rad=.051+.029*r()
          b.ball(0x25451f,...pt(ox,oy,oz),s*rad*.79,s*.62*rad,s*rad*.79)
          for(let i=0;i<(hero?87:9);i++){
            const a=r()*tw,q=2*r()-1,l=Math.sqrt(1-q*q)
            const L=rad*(.78+.59*r()),w=(hero?.006:.009)+.009*r()
            leaf.add(...pt(ox+L*l*sin(a),oy+L*q*.86,oz+L*l*cos(a)),
              s*w,s*w*3.42,.64+1.36*r(),a,q>.54?0x699753:q>-.17?0x428339:0x245126,.89+r()*.52)
          }
        }
      }
    }
    if(hero){
      bumper(root,b,-2.67,ground-.27,45.13,-1)
      bumper(root,b,3.36,ground-.27,45.11,1)
      return ground
    }
    const u=-.412,v=-.28,X=x+u*s,Z=z+v*s,F=y+turf(u,v)*s
    b.cyl(0x191f24,X,F-.022*s,Z,.024*s,.062*s)
    for(let j=0;j<7;j++)b.cyl(j%2?0xfaf9df:0x92142a,X,F+(j+.49)*.04*s,Z,.0037*s,.04*s)
    for(let j=0;j<12;j++){
      b.box(0xdd1c32,X-(j+.5)*.011*s,F+(.243+j*.002)*s,Z+sin(j*.489)*.014*s,.014*s,(.074-j*.0056)*s,.008*s,0,cos(j*.489)*.36,0)
    }
  }
  function finish(){
    leaf.finish()
    geo.setIndex(index)
    for(const [name,array] of [['position',points],['color',colors],['depthBelow',cover]])geo.setAttribute(name,new T.Float32BufferAttribute(array,name==='depthBelow'?1:3))
    geo.computeVertexNormals()
    const mat=new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide})
    mat.onBeforeCompile=s=>{
      s.vertexShader='attribute float depthBelow;varying vec4 pt;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\npt=vec4(position,depthBelow);')
      s.fragmentShader='varying vec4 pt;\n'+noise+'\n'+s.fragmentShader.replace('#include <color_fragment>',`
        #include <color_fragment>
        float fine=noise3(pt.xyz*37.)-.5;
        float strat=noise3(pt.xyz*vec3(.81,6.9,.81));
        float chips=noise3(pt.xyz*vec3(5.41,.89,5.41)+strat*1.74);
        float cliff=smoothstep(.001,.063,pt.w);
        float light=mix(1.+fine*.38,.34+.76*chips+.57*strat+.38*fine,cliff);
        vec2 foot=(pt.xz-vec2(2.798,42.31))*vec2(3.,3.5);
        vec2 toe=(pt.xz-vec2(3.538,42.87))*vec2(3.,3.5);
        light*=1.-.76*exp(-dot(foot,foot))-.69*exp(-dot(toe,toe));
        diffuseColor.rgb*=light;
      `)
    }
    put(root,geo,mat)
  }
  return {island,finish}
}
