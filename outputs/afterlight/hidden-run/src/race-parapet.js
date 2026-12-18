import * as T from 'three'
import {sample} from './sample.js'

// Cross-sections from the road face out to the inspection walk. The shoulder
// is slip-formed concrete. Steel stand-offs carry a tubular handrail clear
// of the corrugated crash barrier. Geometry is batched by span, in metres.
const outer=[[-.308,-.37],[-.308,.066],[-.29,.105],[-.224,.184],[-.163,.327],
  [-.12,.604],[-.095,.64],[.158,.64],[.192,.605],[.217,.024],[.33,-.065],[.33,-.37]]
const centre=[[-.267,-.19],[-.267,.064],[-.239,.12],[-.156,.262],[-.114,.671],
  [-.084,.734],[.084,.734],[.114,.671],[.156,.262],[.239,.12],[.267,.064],[.267,-.19]]
const metal=0x594e45,scale=0x3d3935,chrome=0x9b9486,oxide=0x75462e
const form=new T.MeshStandardMaterial({vertexColors:true,roughness:.87,side:T.DoubleSide})
form.onBeforeCompile=p=>{
  p.vertexShader='varying vec2 casting;\n'+p.vertexShader.replace('#include <begin_vertex>',`
    #include <begin_vertex>
    casting=uv;`)
  p.fragmentShader=`varying vec2 casting;
    float pit(vec2 p){
      vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
      q+=dot(q,q.yzx+33.33);
      return fract((q.x+q.y)*q.z);
    }
    float stone(vec2 p){
      vec2 f=fract(p),q=floor(p);
      f=f*f*(3.-2.*f);
      return mix(mix(pit(q),pit(q+vec2(1,0)),f.x),mix(pit(q+vec2(0,1)),pit(q+1.),f.x),f.y);
    }
  `+p.fragmentShader.replace('#include <color_fragment>',`
    #include <color_fragment>
    vec2 p=casting;
    float detail=1.-smoothstep(.019,.13,length(fwidth(p)));
    float wet=stone(p*vec2(6.,.78));
    float cracks=stone(p*vec2(.55,3.8));
    float pores=stone(p*96.);
    float stain=stone(p*vec2(23.,2.67))*.51+.49*wet;
    float rust=smoothstep(.52,.77,stain)*smoothstep(.09,.66,p.y);
    float bottom=smoothstep(.028,.47,p.y);
    float joint=abs(mod(p.x,6.)-3.);
    float slot=1.-smoothstep(.009,.021+fwidth(p.x)*.52,joint);
    float bleed=1.-smoothstep(.045,.25,joint);
    float fixing=length(vec2(abs(mod(p.x,1.5)-.75),p.y-.41));
    float hole=1.-smoothstep(.019,.031+length(fwidth(p))*.34,fixing);
    ${sample?`
    float band=1.-smoothstep(540.,600.,p.x);
    float resolved=1.-smoothstep(.004,.022,length(fwidth(p)));
    pores=mix(pores,.49,band*(1.-.72*resolved));`:''}
    float salt=(pores-.49)*detail;
    diffuseColor.rgb*=mix(vec3(.55,.54,.53),vec3(.73,.71,.656),bottom)*
      (1.14+.47*(cracks-.5)+salt*.58-.27*wet-.22*bleed-.56*slot-.82*hole);
    diffuseColor.rgb*=mix(vec3(1.),vec3(.795,.484,.286),rust);
    diffuseColor.rgb+=vec3(.129,.108,.084)*smoothstep(.675,.82,pores)*detail;
  `)
}
export function parapets(track,area){
  const parts=new Map()
  function section(b,s,e,x,z,y,u,sign,level,divider){
    const group=area(s).g
    if(!parts.has(group))parts.set(group,{p:[],c:[],i:[],uv:[]})
    const {p,c,i,uv}=parts.get(group)
    const profile=divider?centre:outer
    const a=(dx,h,off=0)=>track.at(s+off,x+sign*dx,y+h).toArray()
    const end=(dx,h)=>track.at(e,z+sign*dx,u+h).toArray()
    const tint=.8+.155*Math.sin(Math.floor((s+3)/6)*29.1)
    for(let k=1;k<profile.length;k++){
      const [l,lo]=profile[k-1],[r,hi]=profile[k]
      const base=p.length/3
      for(const [d,h] of [[l,lo],[r,hi]]){
        p.push(...a(d,h),...end(d,h));uv.push(s,h,e,h)
        const f=(h<0?.38:h<.16?.52:h>.61?.91:.76)*tint*(level?.68:1)
        for(let j=0;j<2;j++)c.push(.404*f,.372*f,.341*f)
      }
      i.push(base,base+1,base+2,base+2,base+1,base+3)
    }
    const beam=(off,h,w,color)=>b.beam(color,a(off,h),end(off,h),w)
    const rail=(off,h,r,color)=>b.rod(color,a(off,h),end(off,h),r)
    const yaw=-track.angle(s)
    if(divider){
      rail(0,.744,.046,metal)
      if(s%9===0){
        b.box(0x25282a,...a(0,.782),.174,.119,.091,0,yaw)
        b.box(0xe5af55,...a(0,.793,-.055),.108,.048,.017,0,yaw,0,1.07)
      }
      return
    }
    // Drainage channel and anchor feet are occluded by the flare at road level.
    beam(-.387,.012,.038,0x403a35)
    beam(.226,.116,.145,scale)
    rail(.016,1.186,.049,metal)
    rail(.019,1.229,.014,chrome)
    if(s<102||s>=1590||s>862&&s<929||s>1229&&s<1299){
      beam(-.073,.816,.131,metal)
      rail(-.139,.882,.034,chrome)
    }
    if(s%3===0){
      const foot=(dx,h,w,l,d,color)=>b.box(color,...a(dx,h),w,l,d,0,yaw)
      foot(.012,.666,.243,.056,.287,scale)
      foot(.012,.936,.082,.561,.126,metal)
      foot(.013,1.155,.132,.087,.159,chrome)
      b.rod(oxide,a(-.025,1.074),a(-.127,.932),.046)
      b.rod(0x60574e,a(-.125,.894),a(-.202,.894),.046)
      if(s%9===0){
        b.box(0x373431,...a(-.151,.514),.083,.147,.079,0,yaw)
        b.box(sign<0?0xd8c7ad:0xcb6e3c,...a(-.17,.523,-.047),.071,.082,.018,0,yaw,0,1.06)
        b.box(0x181a19,...a(-.378,.004),.189,.014,.752,0,yaw)
        for(let j=0;j<8;j++)b.box(scale,...a(-.375,.019,j*.083-.286),.164,.026,.026,0,yaw)
      }
    }
    if(s<=1590&&!level){
      // Exposed open lattice on the outer ledge. Cables terminate in iron
      // clevises beyond a perforated walkway rather than in the water.
      rail(1.18,1.411,.044,oxide)
      beam(1.18,.855,.064,metal)
      beam(1.18,.182,.122,oxide)
      b.beam(scale,a(.72,-.124),end(.72,-.124),.88,0,.097)
      b.beam(metal,a(1.18,.182),end(1.18,.855),.049)
      b.beam(metal,a(1.18,.855),end(1.18,.182),.049)
      if(s%3===0)b.rod(metal,a(1.18,.041),a(1.18,1.412),.048)
    }
    if(s%36===0&&!level){
      const pole=(off,h)=>a(off,h)
      b.cyl(metal,...pole(.155,4.36),.092,8.72)
      for(const [h,r,d,col] of [[1.11,.167,.93,scale],[1.61,.149,.082,oxide],[1.69,.131,.094,chrome],[7.57,.124,.198,metal],[8.62,.117,.24,oxide]])b.cyl(col,...pole(.155,h),r,d)
      const bend=t=>pole(.155-2.29*(1-Math.cos(t)),8.39+1.62*Math.sin(t))
      for(let k=0;k<9;k++)b.rod(metal,bend(k*Math.PI/18),bend((k+1)*Math.PI/18),.066)
      b.rod(metal,pole(.157,7.614),pole(-1.25,9.88),.038)
      b.rod(metal,bend(Math.PI*.5),pole(-2.92,10.01),.069)
      for(let k=0;k<6;k++){
        const t=k/5
        b.box(k<3?scale:metal,...pole(-2.595-t*.93,10.033-.073*t),.204,.166+.106*Math.sin(t*3.14159),.21+.275*Math.sin(t*3.14159),0,yaw)
      }
      b.box(0xffe4b5,...pole(-3.095,9.871),.736,.044,.356,0,yaw,0,1.54)
    }
  }
  function finish(){
    for(const [group,data] of parts){
      const geo=new T.BufferGeometry()
      for(const [name,array,n] of [['position',data.p,3],['color',data.c,3],['uv',data.uv,2]])geo.setAttribute(name,new T.Float32BufferAttribute(array,n))
      geo.setIndex(data.i);geo.computeVertexNormals()
      const mesh=new T.Mesh(geo,form)
      mesh.name='Cast parapet • joints and drainage';group.add(mesh)
    }
    parts.clear()
  }
  return {section,finish}
}
