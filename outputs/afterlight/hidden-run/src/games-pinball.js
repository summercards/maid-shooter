import * as T from 'three'
import {kit,put,node,ring,pi,tw,h,cos,sin,noise,smooth,V,basic} from './games-core.js'
import {SplatBuilder,randomStream} from './gaussian.js'
import {scoringPlate} from './games-golf.js'

// A closed, rounded, lobed island with a recessed waist and a raised grass edge.
export function bumperIsland(a,r,hero=false,flip=false){
  const geometry=new T.SphereGeometry(1,hero?84:44,hero?45:26),p=geometry.attributes.position
  for(let i=0;i<p.count;i++){
    const x=p.getX(i),y=p.getY(i),z=p.getZ(i),u=Math.pow(Math.abs(x),.89)*Math.sign(x)
    const width=.697+.776*smooth(Math.abs(u),.07,.718)
    const v=width*y+u*.135-.13*cos(3.5*u)+.147
    const l=z*.703-.381-.053*sin(v*5+u*3)-.085*u*u
    p.setXYZ(i,u*(flip?2.47:1.968),v,l)
  }
  geometry.computeVertexNormals()
  const body=new T.MeshPhongMaterial({color:0x286615,shininess:9,specular:0x172c34})
  body.onBeforeCompile=s=>{
    s.vertexShader='varying vec3 wp;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nwp=position;')
    s.fragmentShader='varying vec3 wp;\n'+noise+'\n'+s.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      float fibres=noise3(wp*91.)*.31+noise3(wp*181.)*.68;
      float raise=smoothstep(-.32,.19,wp.z);
      float green=1.-smoothstep(.629,.738,length(wp.xy*vec2(.528,1.)-vec2(.493,.34)));
      float rough=.44+.62*smoothstep(.33,.57,noise3(wp*5.4));
      float edgeRim=1.-smoothstep(.04,.36,abs(wp.z+.49));
      diffuseColor.rgb*=.38+fibres;
      diffuseColor.rgb+=vec3(.15,.195,.023)*(green*.781+.13)*raise;
      diffuseColor.rgb+=vec3(.112,.185,.009)*edgeRim*rough*rough;
      diffuseColor.rgb*=.31+.69*smoothstep(-.41,.239,wp.z);
      diffuseColor.rgb*=.44+.56*smoothstep(.72,1.34,length(wp.xy));
    `)
  }
  const mound=put(a,geometry,body);mound.scale.setScalar(r)
}
function paddle(parent,sign){
  const pivot=node(parent,1.652,.749*sign,1.423)
  const shape=new T.Shape()
  shape.absarc(0,0,.341,-pi/2,pi/2,false)
  shape.lineTo(-2.986,.203)
  shape.absarc(-2.986,0,.203,pi/2,3*pi/2,false)
  shape.closePath()
  for(const [z,depth,c] of [[-.279,.163,0x485464],[0,.176,0xe7ebda]]){
    put(pivot,new T.ExtrudeGeometry(shape,{depth,bevelEnabled:true,bevelSize:.061,bevelThickness:.058,bevelSegments:2,curveSegments:11}),new T.MeshPhongMaterial({color:c,specular:0x404a56}),0,0,z)
  }
  const k=kit(pivot)
  k.cyl(0x646772,0,0,-.454,.246,1.116,h)
  k.cyl(0x999395,0,0,.223,.203,.086,h)
  k.cyl(0x303a51,0,0,.286,.12,.044,h)
  k.cyl(0x989698,0,0,.318,.069,.031,h)
  k.box(0x8190a7,-1.517,.03,.235,2.274,.022,.014)
  for(const x of [-2.838,-.32])k.cyl(0x5c6874,x,.013,.239,.058,.053,h)
  k.finish()
  return pivot
}
export function pinball(root,ground){
  const targets=[],white=0xf4fcff
  function target(x,y,z,r,color,angle,turn,hero=false){
    const a=node(root,x,y,z,0,turn,angle),k=kit(a)
    bumperIsland(a,r,hero)
    scoringPlate(a,k,r,color,hero,targets.length)
    k.finish();targets.push(a)
    return a
  }
  // The trajectory is in world coordinates. All contacts are resolved from the
  // actual translated/rotated bumpers before constructing the trail geometry.
  const left=target(-10.9,5.76,19.4,2.731,0xf21349,1.082,.621)
  const mid=target(-4.803,10.42,.44,2.156,0xf4a231,-1.08,.351)
  const pads=node(root,26.1,8.912,-3.296,0,-.69,1.337)
  bumperIsland(pads,3.101,false,true)
  const face=node(pads,0,0,0,0,0,-1.337)
  const upper=paddle(face,1),lower=paddle(face,-1)
  target(-16.52,3.017,77,3.65,0xef4756,.59,.5)
  target(18.913,6.52,91.31,4.504,0x30a0fc,-.34,-.681)
  target(-15.1,14.223,-10.7,3.137,0x9859f2,.63,.76)
  target(1.16,24.871,-14.872,3.916,0x259eee,-.172,.35)
  target(17.619,21.617,-9.35,2.712,0x8542e1,-.35,-.224)
  target(37.567,-6.052,.423,3.58,0xfc8938,.086,-.97)
  target(28.11,27.381,7.42,3.628,0x05dcae,1.114,-.551)
  const goal=target(18,7,-10.5,2.32,0xf30976,.214,-.163,true),score=node(goal),w=kit(score)
  const glow=new SplatBuilder()
  glow.add(.1,0,1.74,1.37,1.32,.76,[0,0,0],2.72,1.12,.68,.69)
  glow.add(.25,0,1.76,4.17,.092,.19,[0,0,-.18],.63,.27,.28,.59)
  const celebrate=glow.finish(goal)
  w.text('100',0,5.21,1.1,1.63,white,2.28,.21,.29)
  w.text('POINTS',0,3.217,1.1,1.415,white,2.34,.18,.23);w.finish()
  const pos=(a,x,y,z)=>a.localToWorld(new V(x,y,z))
  const points=[
    new V(2.284,ground+.093,43.707),
    pos(left,.136,.02,1.925),
    pos(mid,0,-.082,1.521),
    pos(face,-.81,1.42,1.713),
    pos(face,.56,-.895,1.71),
    pos(goal,.823,.073,1.59)
  ]
  const times=[31.054,31.658,31.94,32.173,32.241,32.354],rng=randomStream(4841)
  const ball=put(root,new T.SphereGeometry(.129,16,9),basic(white,11))
  const sparks=points.map((v,i)=>{
    const cluster=node(root,...v.toArray()),f=kit(cluster)
    for(let j=0;j<(i?23:37);j++){
      const q=rng()*tw,R=(.143+rng()**2*1.291)*(i?1:.64),z=.034+rng()*.315
      f.beam(j%3?0xff9737:0xffefc1,[cos(q)*R,sin(q)*R,z],[cos(q)*R*1.301,sin(q)*R*1.33,z*1.236],.011+rng()*.016,3+rng()*12)
    }
    f.finish()
    const scatter=new SplatBuilder()
    scatter.add(0,0,.132,1.337,1.273,.64,[0,0,0],3.14,1.81,.587,.47)
    scatter.add(0,0,.21,.394,.373,.173,[0,0,0],7.24,4.65,1.75,.85)
    const update=scatter.finish(cluster)
    return t=>{
      const age=t-times[i],life=i===5?.341:.218
      cluster.visible=age>=0&&age<life
      if(!cluster.visible)return
      const power=1-smooth(age,.014,life)
      cluster.scale.setScalar(.133+smooth(age,0,.122)*1.231)
      cluster.position.y=v.y-5.239*age*age
      for(const c of cluster.children)if(c.material.isMeshBasicMaterial)c.material.color.setScalar(power)
      update(t,power)
    }
  })
  const trails=points.slice(1).map((v,i)=>{
    const from=points[i],delta=v.clone().sub(from)
    const mesh=put(root,new T.CylinderGeometry(.042,.019,1,8),basic(0xffdc9a,6.327))
    mesh.material.transparent=true;mesh.material.depthWrite=false
    mesh.quaternion.setFromUnitVectors(new V(0,1,0),delta.clone().normalize())
    const length=delta.length()
    return t=>{
      const u=T.MathUtils.clamp((t-times[i])/(times[i+1]-times[i]),0,1)
      if(t>=times[i]&&t<times[i+1])ball.position.copy(from).addScaledVector(delta,u)
      const tail=smooth(t,times[i+1]+.084,i===4?33.24:times[i+1]+.554)
      mesh.visible=u>tail
      if(!mesh.visible)return
      mesh.scale.y=(u-tail)*length
      mesh.position.copy(from).addScaledVector(delta,(u+tail)*.5)
      mesh.material.opacity=1-Math.sqrt(tail)
    }
  })
  return t=>{
    score.visible=t>=times[5];score.scale.setScalar(.01+.99*smooth(t,times[5],32.58))
    celebrate(t,smooth(t,times[5],32.46)*(.116+.78*smooth(t,32.91,33.24))*(1-smooth(t,33.249,33.405)))
    ball.visible=t>=times[0]&&t<times[5]
    for(let spark of sparks)spark(t)
    for(let trail of trails)trail(t)
    upper.rotation.z=-.259+.284*smooth(t,32.146,32.216)-.284*smooth(t,32.24,32.4)
    lower.rotation.z=.179-.421*smooth(t,32.221,32.293)+.421*smooth(t,32.329,32.528)
  }
}
