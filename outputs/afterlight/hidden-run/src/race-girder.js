import * as T from 'three'

// The upper approach has a free edge at x=0 until the overhead deck
// closes at 330 m. Everything below the fascia stays west of that seam.
export function sideGirder(root,track){
  const pos=[],color=[],idx=[],metal=[]
  const V=T.Vector3,X=new V(1,0,0),up=new V(0,1,0),tint=new T.Color()
  const web=0x915039,angle=0x6c4434,lip=0xbb8260,iron=0x453733,cap=0x9c866e
  const at=(s,x,h)=>track.at(s,x,h)
  function quad(a,b,c,d,paint,m=.33){
    const i=pos.length/3
    tint.set(paint)
    for(const p of [a,b,c,d]){
      pos.push(p.x,p.y,p.z)
      color.push(tint.r,tint.g,tint.b)
      metal.push(m)
    }
    idx.push(i,i+1,i+2,i+2,i+3,i)
  }
  // Preserve the section orientation of rolled bars on the changing
  // grade. x-axis is the web normal unless the member spans the deck.
  function bar(a,b,w,h,c,m){
    const t=b.clone().sub(a).normalize()
    const v=t.clone().cross(Math.abs(t.x)>.9?up:X).normalize()
    const u=v.clone().cross(t).multiplyScalar(w*.5)
    v.multiplyScalar(h*.5)
    const ring=o=>[[1,1],[-1,1],[-1,-1],[1,-1]].map(([x,y])=>
      o.clone().addScaledVector(u,x).addScaledVector(v,y))
    const l=ring(a),r=ring(b)
    for(let i=0;i<4;i++){
      const j=(i+1)%4
      quad(l[i],l[j],r[j],r[i],c,m)
    }
    quad(...l.reverse(),c,m)
    quad(...r,c,m)
  }
  function stud(s,h,x){
    const center=at(s,x,h)
    const outline=(r,k)=>center.clone().addScaledVector(up,r*Math.sin(k*Math.PI/3))
      .addScaledVector(new V(0,0,1),r*Math.cos(k*Math.PI/3))
    const face=outline(0,0).addScaledVector(X,.035)
    for(let k=0;k<6;k++){
      const a=outline(.038,k),b=outline(.038,k+1)
      const c=outline(.025,k+1).addScaledVector(X,.035),d=outline(.025,k).addScaledVector(X,.035)
      quad(a,d,c,b,cap,.54)
      if(k%2===0)quad(d,face,outline(.025,k+2).addScaledVector(X,.035),c,cap,.54)
    }
  }
  for(let s=180;s<330;s+=6){
    const p=(x,h,d=0)=>at(s+d,x,h)
    const span=(x,y,w,h,c)=>bar(p(x,y),p(x,y,6),w,h,c)
    // Flange, edge cladding and rolled drainage lip over the slab joint.
    span(.026,-.528,.044,.736,s%24?web:0x844c39)
    span(-.043,-.18,.327,.091,angle)
    span(.124,-.224,.033,.085,lip)
    span(-.082,-.902,.451,.126,angle)
    span(.148,-.885,.044,.059,lip)
    span(-.29,-2.388,.419,.15,angle)
    span(-.08,-2.344,.052,.076,lip)
    span(-13.58,-2.388,.41,.15,angle)
    // Through-depth Warren panels and the transverse floor beam.
    for(const x of [-.296,-13.58]){
      bar(p(x,-.94),p(x,-2.39),.226,.243,iron)
      for(const d of [0,6]){
        bar(p(x,-.96,d),p(x,-2.36,3),.217,.179,angle)
        bar(p(x+.114,-.96,d),p(x+.114,-2.36,3),.041,.223,web)
      }
    }
    bar(p(-13.87,-1.08),p(-.235,-1.08),.386,.204,iron)
    bar(p(-13.67,-2.35),p(-.281,-2.35),.136,.225,angle)
    for(const x of [-10.79,-7,-3.21])span(x,-1.033,.201,.292,iron)
    bar(p(-.33,-2.29),p(-3.21,-1.18),.181,.163,web)
    bar(p(-13.61,-2.29),p(-10.79,-1.18),.181,.163,web)
    // Cropped gussets and bolt groups face traffic on the lower deck.
    quad(p(-.159,-2.335,2.32),p(-.159,-1.972,2.686),
         p(-.159,-1.972,3.314),p(-.159,-2.335,3.68),web)
    for(const d of [2.86,3.14])stud(s+d,-2.187,-.158)
    for(const d of [0,3]){
      bar(p(.068,-.507,d-.24),p(.068,-.507,d+.24),.038,.631,angle)
      bar(p(.122,-.207,d),p(.122,-.838,d),.083,.066,lip)
      for(const delta of [-.161,.161])for(const h of [-.306,-.704])stud(s+d+delta,h,.088)
    }
  }
  // The cap beams bear on paired, tapered masonry caissons. Depths are
  // measured from the water surface, independently of the deck grade.
  for(const s of [222,294]){
    const p=(x,y,d=0)=>at(s+d,x,y)
    const base=track.height(s)
    bar(p(-14,-3.09),p(-.13,-3.09),.826,2.01,0x827365,0)
    bar(p(-13.92,-3.58),p(-.23,-3.58),.185,1.89,0x514e48,0)
    for(const x of [-13.33,-.56]){
      bar(p(x,-2.546,-.44),p(x,-2.546,.44),.84,.187,iron)
      bar(p(x,-2.654,-.53),p(x,-2.654,.53),.964,.059,cap)
    }
    for(const x of [-11.92,-2.16]){
      const profile=[[-1.1,1.31,0x474039],[.63,1.31,0x4c433b],[.81,1.24,0x826c53],
        [1.32,1.13,0x846f61],[base-5.1,.871,0x9b8f7c],[base-3.91,1.45,0x8d7966],
        [base-3.57,1.45,0x776451]]
      const ring=([y,r],k)=>p(x+r*Math.cos(k*Math.PI/8),y-base,r*1.18*Math.sin(k*Math.PI/8))
      for(let j=1;j<profile.length;j++)for(let i=0;i<16;i++){
        const a=profile[j-1],b=profile[j]
        quad(ring(a,i),ring(a,i+1),ring(b,i+1),ring(b,i),b[2],0)
      }
    }
  }
  const geo=new T.BufferGeometry()
  geo.setIndex(idx)
  for(const [key,data,stride] of [['position',pos,3],['color',color,3],['steel',metal,1]])
    geo.setAttribute(key,new T.Float32BufferAttribute(data,stride))
  geo.computeVertexNormals()
  geo.computeBoundingSphere()
  const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:.61,metalness:1,side:T.DoubleSide})
  mat.onBeforeCompile=shader=>{
    shader.vertexShader='attribute float steel; varying vec4 mill;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>','#include <begin_vertex>\n mill=vec4(position,steel);')
    shader.fragmentShader=`
      varying vec4 mill;
      float rolled(vec3 p){
        vec3 m=fract(p*.1031);m+=dot(m,m.yxz+33.33);
        return fract((m.x+m.y)*m.z);
      }
    `+shader.fragmentShader.replace('#include <metalnessmap_fragment>',
      '#include <metalnessmap_fragment>\n metalnessFactor=mill.w;').replace('#include <color_fragment>',`
      #include <color_fragment>
      vec3 p=mill.xyz;
      float runoff=rolled(floor(p*vec3(6.,.39,6.)));
      float speck=rolled(floor(p*29.));
      float focus=1.-smoothstep(.024,.19,length(fwidth(p)));
      diffuseColor.rgb*=1.+(.38*(runoff-.5)+.31*(speck-.5))*focus;
    `)
  }
  const mesh=new T.Mesh(geo,mat)
  mesh.name='East River approach · riveted edge truss and caissons'
  mesh.castShadow=mesh.receiveShadow=true
  root.add(mesh)
  return mesh
}
