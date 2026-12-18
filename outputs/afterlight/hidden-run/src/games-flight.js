import * as T from 'three'
import {node,kit,put,pi,h,tw,cos,sin,lerp,V} from './games-core.js'

// Closed airfoil. Rib spacing, sail tension, camber, leading edge and trailing
// seam are derived from the same profile so no stay ever floats above the sail.
export function glider(root,palette=0){
  const g=node(root),b=kit(g,new T.MeshPhongMaterial({specular:0x6a8093,shininess:33}))
  const c=[0xbadd3b,0xb80e26,0x203967][palette],dark=0x122035,trim=palette===1?0xffefe3:0x142653,
    lamp=[0xd7ff55,0xffd5be,0x6aedff][palette],silver=0xcadae5,suit=[0x3c6f78,0xf1dec8,0x1c2545][palette]
  const wing=new T.BufferGeometry(),points=[],colors=[]
  const corners=[0,1,2,0,2,3]
  for(const side of [-1,1]){
    function sail(u,v,s=1){
      const edge=Math.sqrt(1-Math.pow(u,32)),chord=(2.13-u*.78)*(.67+.33*edge)
      const bow=.14*sin(pi*v)*(1-.37*u)+.025*sin(pi*v)*Math.abs(sin(u*8*pi))
      const thickness=.113*(.32+.68*edge)*Math.sqrt(v)*(1-v)*2.61+.008
      return [side*u*5,.37-.331*u+.12*sin(u*pi)+bow+s*thickness,-1.26+1.58*u+v*chord+.08*powTip(u)]
    }
    function powTip(u){return u**8}
    function quad(a,b,c,d,col,strength=1){
      const q=new T.Color(col).multiplyScalar(strength),verts=[a,b,c,d]
      for(let j of corners){points.push(...verts[j]);colors.push(q.r,q.g,q.b)}
    }
    for(let i=0;i<64;i++){
      const u=i/64,v=(i+1)/64
      for(let j=0;j<24;j++){
        const d=(1-cos(j*pi/24))*.5,e=(1-cos((j+1)*pi/24))*.5
        const panel=palette===1?((i>38&&i<53&&j>8&&j<20)||j===5):j>6&&j<10||i>59
        const tone=j<=3||j>=22||i<2?dark:j===4||j===21?lamp:panel?trim:c
        const factor=1-.093*(i%8===0)-.09*(i%16>7)+.054*cos(j*pi/18)
        quad(sail(u,d),sail(u,e),sail(v,e),sail(v,d),tone,factor)
        quad(sail(u,d,-1),sail(v,d,-1),sail(v,e,-1),sail(u,e,-1),tone,factor*.837)
        if(i===63)quad(sail(v,d,1),sail(v,e,1),sail(v,e,-1),sail(v,d,-1),dark)
      }
      if(i%4===0){
        b.rod(dark,sail(u,0),sail(u+.0625,0),.047)
        b.rod(lamp,sail(u,.017),sail(u+.0625,.017),.018,.018,1.76)
        b.rod(dark,sail(u,1),sail(u+.0625,1),.019)
      }
      if(i%8===0){
        for(let j=0;j<8;j++){
          b.rod(0x475566,sail(u,j/8,-1),sail(u,(j+1)/8,-1),.014)
          b.rod(0xd9eff7,sail(u,j/8,1),sail(u,(j+1)/8,1),.007)
        }
      }
    }
    const join=[side*.799,-1.079,-.326],top=[0,.318,-.278],spar=sail(.747,.2,-1)
    b.rod(silver,top,join,.027)
    b.rod(0x73859a,spar,join,.009)
    b.rod(silver,sail(.361,.56,-1),join,.007)
    b.rod(silver,[0,.36,.83],join,.008)
    b.rod(silver,[0,1.165,-.18],sail(.76,.17,1),.008)
    b.rod(silver,[0,1.165,-.18],sail(.33,.92,1),.006)
    b.ball(0xe6efff,...join,.061,.055,.061)
    b.ball(side<0?0xff1927:0x34ff9e,...sail(1,.14),.053,.039,.068,5)
    b.rod(0x202938,[side*.643,-1.079,-.326],[side*.334,-1.079,-.326],.034)
  }
  b.rod(silver,[-.801,-1.079,-.326],[.801,-1.079,-.326],.023)
  b.rod(dark,[0,.32,-1.27],[0,.31,1.14],.052)
  b.rod(silver,[0,.318,-.278],[0,1.165,-.18],.02)
  b.rod(silver,[0,1.165,-.18],[0,.31,1.14],.007)
  b.ball(lamp,0,.312,1.104,.066,.057,.068,3.25)
  const seat=node(g),p=kit(seat,new T.MeshPhongMaterial({specular:0x8496ab,shininess:22}))
  const leather=0x181d2c,black=0x101522
  // Prone harness, buckles, flight suit and helmet with segmented visor.
  p.limb(suit,[0,-.578,-.269],[0,-.814,.425],.293,.211)
  p.limb(leather,[0,-.713,.091],[0,-.882,.736],.245,.181)
  p.ball(black,0,-.494,-.301,.164,.149,.168)
  p.ball(silver,0,-.525,-.489,.201,.215,.21)
  p.ball(0x0b243f,0,-.55,-.577,.205,.151,.173)
  p.ball(c,0,-.425,-.482,.185,.137,.181)
  p.rod(0x74f3ff,[-.082,-.51,-.732],[.082,-.51,-.732],.011,.011,1.42)
  p.limb(black,[0,-.425,-.179],[0,-.536,.391],.213,.13)
  p.limb(c,[0,-.35,-.148],[0,-.451,.352],.153,.057)
  for(let i=-2;i<=2;i++)p.rod(i===2?lamp:dark,[-.094,-.384-i*.021,.1+i*.095],[.094,-.384-i*.021,.1+i*.095],.012,.012,i===2?2:0)
  const boots=[]
  for(const s of [-1,1]){
    p.ball(dark,s*.188,-.535,-.472,.047,.081,.071)
    const shoulder=[s*.241,-.574,-.123],elbow=[s*.426,-.83,.019],hand=[s*.462,-1.079,-.326]
    p.limb(suit,shoulder,elbow,.113)
    p.ball(c,...shoulder,.112,.107,.128)
    p.ball(black,...elbow,.089,.076,.093)
    p.limb(suit,elbow,hand,.087)
    p.ball(leather,...hand,.081,.07,.089)
    p.ball(c,s*.469,-1.039,-.35,.064,.054,.07)
    p.rod(black,[s*.19,-.425,-.212],[s*.142,-.671,.47],.034)
    p.rod(0xa8c0ce,[s*.15,-.409,-.153],[0,.307,-.078],.017)
    p.rod(black,[s*.136,-.547,.339],[0,.337,.075],.021)
    for(let i=0;i<3;i++)p.box(i===1?silver:dark,s*.201,-.585,.145+i*.07,.052,.059,.062)
    const leg=node(seat,s*.123,-.843,.482),l=kit(leg)
    l.limb(leather,[0,0,0],[s*.074,-.051,.447],.137,.128)
    l.limb(suit,[s*.07,-.041,.41],[s*.115,.078,.887],.103,.096)
    l.ball(dark,s*.071,-.078,.418,.106,.103,.129)
    l.rod(c,[s*.177,-.023,.427],[s*.182,.069,.771],.022)
    l.limb(black,[s*.115,.08,.76],[s*.119,.104,1.001],.091,.101)
    l.limb(leather,[s*.119,.137,.944],[s*.13,-.119,1.069],.093,.099)
    l.limb(0x475267,[s*.114,.141,1.023],[s*.13,-.132,1.142],.089,.043)
    for(let j=0;j<5;j++)l.box(dark,s*.123,.1-.05*j,1.077+j*.021,.127,.018,.023)
    l.finish();boots.push(leg)
  }
  wing.setAttribute('position',new T.Float32BufferAttribute(points,3))
  wing.setAttribute('color',new T.Float32BufferAttribute(colors,3));wing.computeVertexNormals()
  const fabric=new T.MeshPhongMaterial({vertexColors:true,side:T.DoubleSide,specular:0x293949,shininess:16})
  put(g,wing,fabric)
  b.finish();p.finish()
  g.traverse(o=>{
    if(!o.isMesh)return
    o.material.fog=false
    if(o.material.isMeshPhongMaterial||o.material.isMeshLambertMaterial)o.material.onBeforeCompile=shader=>{
      shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>','outgoingLight+=diffuseColor.rgb*.329;\n#include <opaque_fragment>')
    }
  })
  g.userData.pose=t=>{
    seat.rotation.z=.049*sin(t*5+palette)
    boots.forEach((leg,i)=>{leg.rotation.x=.274*sin(t*6+i*2.4+palette)-.211;leg.rotation.y=(i-.5)*.191+.081*sin(t*3.547+i)})
  }
  return g
}
