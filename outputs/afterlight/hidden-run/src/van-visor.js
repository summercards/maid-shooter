import * as T from 'three'

const H=Math.PI/2
const mix=T.MathUtils.lerp
const ramp=(v,a,b)=>T.MathUtils.smootherstep(v,a,b)

function opticalGlass(clock,power){
  return new T.ShaderMaterial({
    uniforms:{clock,power},
    vertexShader:`
      varying vec2 p,eye;
      void main(){
        p=uv*2.-1.;
        vec4 v=modelViewMatrix*vec4(position,1.);
        eye=(inverse(mat3(modelViewMatrix))*normalize(-v.xyz)).xy;
        gl_Position=projectionMatrix*v;
      }`,
    fragmentShader:`
      varying vec2 p,eye;
      uniform float clock,power;
      float band(float v,float w){return 1.-smoothstep(0.,w,abs(v));}
      float arc(vec2 q,float r,float w){return band(length(q)-r,w);}
      float gauss(vec2 q){return exp(-dot(q,q));}
      void main(){
        float r=length(p);if(r>1.)discard;
        vec2 q=p+eye*.32;
        float a=atan(q.y,q.x);
        float d=length(q);
        float pulse=.5+.5*sin(clock*2.3);
        vec3 cyan=vec3(.025,.536,1.24),gold=vec3(1.6,.68,.21),violet=vec3(.59,.13,.68);
        vec3 body=vec3(.005,.013,.028);
        // Compound Fresnel optics, focus rings and subsurface ghost reflections.
        float f=pow(r,2.);
        float iris=band(d-.68,.44)*(1.+.14*sin(d*150.+a*.0)+.035*cos(a*26.));
        vec3 glass=body+iris*(cyan*.128+violet*.065);
        glass+=cyan*(arc(q,.746,.016)*.39+arc(q,.628,.032)*.136+arc(q,.334,.025)*.065);
        glass+=mix(cyan,violet,.5+.5*sin(a+3.*d))*arc(q,.829,.092)*.28;
        glass+=cyan*band(d-.562,.025)*max(0.,cos(1.7*a+.4+clock*.27))*(.36+.31*pulse);
        glass+=cyan*gauss((q-vec2(.21,-.69))*vec2(2.,4.))*.44;
        glass+=violet*gauss((q-vec2(-.29,-.73))*vec2(1.86,5.))*.55;
        glass+=cyan*(.02+.13*f)*(1.+.39*cos(176.*r))*f;
        glass+=mix(violet,cyan,.5+.5*sin(14.*r-3.*a))*.63*arc(p,.935,.044);
        // Strips in the van ceiling reflected in the curved optical coating.
        vec2 v=p+eye*.67;
        v.y+=v.x*v.x*.27;
        float strip=band(v.y-.593-.135*v.x,.053)*band(v.x+.082,.746);
        float stripB=band(v.y-.693-.138*v.x,.019)*band(v.x-.25,.494);
        float ticks=smoothstep(.0,.06,fract(v.x*6.87))*smoothstep(.0,.06,1.-fract(v.x*6.87));
        glass+=gold*(strip+stripB*.76)*(1.23+ticks*.95);
        glass+=gold*gauss(vec2((v.y-.592-.135*v.x)*7.,v.x*1.77))*.13;
        glass+=cyan*gauss((v-vec2(-.56,.551))*vec2(4.,5.))*.91;
        glass+=vec3(.61,.96,1.1)*band(v.y-.25+.49*v.x,.056)*band(v.x+.477,.4)*1.54;
        glass+=vec3(1.)*gauss((v-vec2(-.513,.494))*34.)*3.;
        glass+=violet*.38*gauss((v-vec2(.441,-.434))*11.);
        glass+=gold*.3*gauss((v-vec2(.401,-.353))*22.);
        glass*=1.-smoothstep(.895,1.,r)*.91;
        // A blue wake of light follows the player's gaze inside each lens.
        vec2 u=q+vec2(sin(clock*.957),sin(clock*1.24))*.049;
        vec3 center=cyan*gauss(u*2.47)*(.056+.083*pulse);
        center+=cyan*(arc(u,.116,.012)+arc(u,.175,.005))*.61;
        center+=vec3(1.55,2.09,2.3)*gauss(u*25.);
        center+=cyan*gauss(u*vec2(5.,54.))*.63;
        glass+=center+power*cyan*(gauss(u*2.6)*1.2+arc(u,.42+.178*power,.098)*.34);
        gl_FragColor=vec4(glass*(.62+.38*power),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  })
}

export function buildVisor(scene,tools){
  const {group,mat,put,box,cyl,ring,sphere,plane,tube,batch,decal,bolt,maps,M}=tools
  const {black,seal,void:gap,iron,dull,chrome,orange,cream,leather,cloth,cable,amber,cool,led}=M
  const ceramic=mat(0xe1dccc,.31,.365,false,.000031)
  const graphite=mat(0x353c44,.39,.58,false,.000041)
  const alloy=mat(0x96989c,.78,.28,false,.000041)
  const padded=mat(0x302f32,.05,.943,true,.000126)
  const bronze=mat(0xb06b39,.56,.42,false,.000074)
  const suede=mat(0x453733,.03,.744,true,.000142)
  const seams=mat(0x9b7760,.1,.702,true,.000037)
  const jacket=mat(0x53655f,.06,.788,true,.0003)
  const power={value:0}
  const optics=opticalGlass(maps.lamps,power)
  const body=group(scene)
  // Each socket follows a softly curved moulding. The nose opening continues through the shell.
  const contour=[
    [-.126,.016],[-.119,.043],[-.097,.056],[-.045,.061],[0,.059],[.045,.061],[.097,.056],
    [.119,.043],[.126,.016],[.12,-.037],[.099,-.051],[.057,-.058],[.034,-.057],
    [.024,-.047],[.015,-.024],[.008,-.016],[0,-.014],[-.008,-.016],[-.015,-.024],
    [-.024,-.047],[-.034,-.057],[-.057,-.058],[-.099,-.051],[-.12,-.037]
  ]
  const shape=new T.Shape()
  shape.moveTo(-.126,.016)
  shape.splineThru([...contour.slice(1),contour[0]].map(([x,y])=>new T.Vector2(x,y)))
  shape.closePath()
  function shell(m,z,depth,bevel,scale=1){
    const piece=put(body,new T.ExtrudeGeometry(shape,{curveSegments:4,depth,steps:1,bevelEnabled:true,bevelSize:bevel,bevelThickness:bevel,bevelSegments:3}),m,0,0,z)
    piece.scale.set(scale,scale,1)
  }
  shell(graphite,-.069,.044,.009,.991)
  shell(ceramic,-.033,.024,.006,1.018)
  shell(black,-.013,.025,.004)
  shell(graphite,.009,.006,.002,.957)
  const edge=(m,z,rad,k)=>{
    const path=new T.CatmullRomCurve3(contour.map(([x,y])=>new T.Vector3(x*k,y*k,z+x*x*.65)),true)
    put(body,new T.TubeGeometry(path,136,rad,12,true),m)
  }
  edge(iron,.012,.005,1.006)
  edge(padded,.019,.0097,.984)
  edge(black,.024,.0063,.973)
  edge(seal,.025,.00128,.921)
  edge(dull,.026,.000529,1.046)
  // Fabric head strap, adjustment buckle and stitched trim.
  for(const s of [-1,1]){
    const strut=group(body,.094*s,.046,-.04,0,0,-s*.56)
    box(strut,black,0,.003,0,.039,.048,.033,.009)
    box(strut,alloy,0,.017,.013,.041,.013,.015,.004)
    const pts=[[.129*s,.008,-.022],[.143*s,.014,-.046],[.121*s,.067,-.096],[.072*s,.088,-.139],[s*.002,.097,-.151]]
    for(let i=0;i<7;i++)tube(body,i===0||i===6?graphite:seal,pts.map(([x,y,z])=>[x,y+(i-3)*.004,z]),.004,24)
    tube(body,bronze,pts.map(([x,y,z])=>[x,y+.011,z+.004]),.000644)
  }
  const hinge=group(body,0,.081,-.116,0,.313)
  box(hinge,seal,0,.003,0,.042,.046,.113,.006)
  box(hinge,iron,0,.023,.009,.047,.012,.023,.004)
  box(hinge,orange,0,.026,.005,.031,.009,.009,.003)
  box(body,ceramic,0,.057,-.034,.047,.023,.062,.007)
  box(body,black,0,.063,-.019,.028,.018,.021,.006)
  box(body,orange,0,.068,-.011,.016,.013,.017,.005)
  // Optics modules. Machined ferrules, calibration marks, tiny edge screws and IR illuminators.
  for(const s of [-1,1]){
    const a=group(body,s*.055,0,.015,-s*.042)
    cyl(a,gap,0,0,.002,.05,.01,H,0,0,72)
    cyl(a,graphite,0,0,.008,.046,.012,H,0,0,80)
    ring(a,alloy,0,0,.011,.045,.00158,0,0,0,88)
    ring(a,bronze,0,0,.014,.0429,.00217,0,0,0,88)
    ring(a,black,0,0,.0145,.0402,.00285,0,0,0,88)
    ring(a,dull,0,0,.016,.0387,.00102,0,0,0,88)
    ring(a,seal,0,0,.0165,.0378,.000716,0,0,0,88)
    const lens=put(a,new T.SphereGeometry(.03765,64,36),optics,0,0,.0169)
    const surface=lens.geometry.attributes
    for(let i=0;i<surface.position.count;i++)surface.uv.setXY(i,surface.position.getX(i)/.0753+.5,surface.position.getY(i)/.0753+.5)
    lens.scale.z=.076
    for(let i=0;i<64;i++){
      const r=i*Math.PI/32
      box(a,i%8?iron:cream,.04692*Math.cos(r),.04692*Math.sin(r),.011215,i%8?.00167:.0026,.00072,.0006,.00025,0,0,r)
    }
    for(let j=0;j<3;j++){
      const x=(.103+.0016*j)*s
      box(body,j===2?led:iron,x,.0075*j-.0075,.018,.009,.00255,.003,.0008)
    }
    for(const sign of [-1,1]){
      bolt(body,s*.096,sign*.031,.016,.0026)
      bolt(body,s*.019,sign*.014+.021,.016,.0019)
    }
    box(body,iron,s*.112,.006,-.014,.041,.057,.079,.011)
    box(body,ceramic,s*.122,.006,-.013,.029,.053,.073,.009)
    box(body,orange,s*.132,.014,-.012,.013,.027,.041,.005)
    cyl(body,graphite,s*.13,.011,-.012,.018,.016,0,0,H,40)
    cyl(body,alloy,s*.137,.011,-.012,.015,.016,0,0,H,40)
    tube(body,black,[[s*.117,-.033,.005],[s*.125,-.053,-.013],[s*.121,-.105,-.024],[s*.089,-.127,-.054],[s*.047,-.117,-.059],[s*.039,-.047,-.052]],.0032)
  }
  box(body,gap,0,.022,.017,.021,.039,.007,.003)
  cyl(body,alloy,0,.03,.021,.006,.004,H,0,0,32)
  cyl(body,black,0,.03,.023,.0046,.003,H,0,0,32)
  cyl(body,cool,0,.03,.025,.0022,.001,H)
  for(let i=0;i<3;i++)box(body,amber,0,.01+.0042*i,.021,.008,.00134,.002,.00046)
  decal(body,' A  /  L ',0,.0457,.018,.034,.0088,'#d1cdbb','#17191e',4)
  const hands=[]
  // Double-layered gloves, gripping the shell from either side.
  for(const s of [-1,1]){
    const h=group(scene,.149*s,-.009,-.014);hands.push(h)
    // Wrist and back of the hand.
    sphere(h,suede,.018*s,-.018,-.007,.037,.06,.045,s*.33,-.141,0,26)
    sphere(h,black,.034*s,-.035,-.008,.033,.049,.046,s*.596,0,0,24)
    sphere(h,graphite,.047*s,-.031,.009,.023,.036,.035,s*.46)
    sphere(h,padded,.026*s,-.021,.013,.025,.044,.038,s*.32)
    // Four curled fingers. Each has three grip sections and a thin contrasting seam.
    for(let i=0;i<4;i++){
      const rad=[.0148,.0152,.014,.0125][i]
      const y=.033-i*.024
      const shift=[.001,.002,.007,.015][i]
      const finger=group(h,shift*s,y,-.012,0,.11-i*.022,-s*.102)
      const points=[[.028*s,-.005,.012],[.025*s,.002,-.027],[.016*s,.009,-.054],[-.01*s,.012,-.069],[-.028*s,.009,-.072]]
      tube(finger,i===0?suede:padded,points,rad,19,14)
      sphere(finger,seal,-.028*s,.009,-.072,rad,rad,rad)
      sphere(finger,seal,.023*s,.002,-.019,rad*1.04,rad,rad)
      for(let k=0;k<2;k++)ring(finger,k?black:graphite,.023*s,.003,-.015-.004*k,rad*.976,.00139,0,s*.12)
      if(i<3)tube(finger,seams,points.map(([x,y,z])=>[x,y+rad*.93,z]),.00072)
    }
    // The thumb lies across the near side of the visor.
    const thumb=group(h,0,0,0,0,s*.056,s*.063)
    tube(thumb,suede,[[.022*s,-.057,.017],[.004*s,-.035,.037],[-.008*s,-.016,.047],[-.017*s,.011,.053],[-.023*s,.03,.055]],.01655,22,18)
    sphere(thumb,suede,-.022*s,.024,.055,.01655,.026,.0169,s*.348,.055,0,24)
    sphere(thumb,padded,-.021*s,.025,.066,.015,.024,.011,s*.348,.055,0,22)
    sphere(thumb,black,-.019*s,.026,.071,.0126,.0183,.0073,s*.348,.055,0,22)
    for(let i=0;i<3;i++)ring(thumb,i===1?graphite:seal,(-.013+.0016*i)*s,.004-i*.004,.053-i*.001,.0164,.0016,H,0,s*.354,28)
    tube(thumb,seams,[[-.036*s,.024,.061],[-.032*s,.04,.061],[-.022*s,.048,.061],[-.011*s,.041,.067],[-.005*s,.024,.066],[.001*s,.006,.062]],.00074)
    for(let i=0;i<7;i++){
      const a=.84+i*.29
      const b=.95+i*.29
      tube(thumb,seams,[[s*(-.019+.0134*Math.cos(a)),.026+.0189*Math.sin(a),.069],[s*(-.019+.0134*Math.cos(b)),.026+.0189*Math.sin(b),.069]],.00049,2,5)
    }
    for(let i=0;i<5;i++){
      const x=i*.0037
      tube(thumb,seal,[[s*(-.027+x),.017,.076],[s*(-.025+x),.026,.078],[s*(-.025+x),.031,.077]],.00058,5,5)
    }
    tube(thumb,seams,[[.032*s,-.051,.036],[.017*s,-.028,.043],[.01*s,-.008,.05],[.007*s,.002,.05]],.00093)
    // Insulated sleeve, rolled knit cuff, straps and the pull tab.
    const wrist=group(h,.053*s,-.084,.002,0,-.314,s*.52)
    const sleeve=tube(wrist,jacket,[[0,-.022,0],[0,-.073,.002],[-.017*s,-.146,.017],[-.048*s,-.235,.067],[-.138*s,-.323,.173],[-.185*s,-.372,.306],[-.191*s,-.319,.496]],1,106,48)
    const geo=sleeve.geometry
    const {position,normal,uv}=geo.attributes
    const stitches=[]
    for(let i=0;i<position.count;i++){
      const d=uv.getX(i), a=uv.getY(i)*Math.PI*2
      const wrinkle=Math.sin(d*134+Math.sin(a*3.3+d*11)+s*.7)+Math.sin(d*70+Math.sin(a*2+d*23)*2)*.87+Math.sin(d*245-1.35*Math.sin(a*3.5+d*13))*.23
      const rad=.054+.016*ramp(d,.01,.24)+.011*ramp(d,.36,.75)+.0036*wrinkle+.002*Math.cos(a*6+d*7)
      const pt=new T.Vector3().fromBufferAttribute(position,i).addScaledVector(new T.Vector3().fromBufferAttribute(normal,i),rad-1)
      position.setXYZ(i,pt.x,pt.y,pt.z)
      if(i%49===11 && d<.36)stitches.push(pt.toArray())
    }
    geo.computeVertexNormals()
    tube(wrist,seal,stitches,.002,51)
    for(let i=0;i<stitches.length-1;i+=2)tube(wrist,seams,[stitches[i],stitches[i+1]],.00243,2)
    cyl(wrist,black,0,.004,0,.043,.074,0,0,0,40,.057)
    for(let i=0;i<8;i++)ring(wrist,i===2?orange:seal,0,.031-i*.009,0,.046+i*.0016,.00499,H,0,0,48)
    box(wrist,graphite,0,-.009,.048,.058,.043,.017,.006)
    box(wrist,alloy,0,-.009,.056,.054,.034,.012,.004)
    box(wrist,seal,0,-.009,.061,.047,.026,.008,.003)
    box(wrist,orange,0,-.009,.067,.034,.012,.006,.002)
    if(s<0)box(wrist,led,0,-.009,.07,.023,.004,.003)
  }
  // Interleaved milled jaws, the IPD dial and its stationary pointer.
  for(const s of [-1,1]){
    const thumbWheel=group(body,.054*s,.061,-.012)
    cyl(thumbWheel,iron,0,.001,0,.013,.009,0,0,0,40)
    cyl(thumbWheel,bronze,0,.004,0,.012,.0016,0,0,0,40)
    cyl(thumbWheel,seal,0,.006,0,.0094,.003,0,0,0,40)
    for(let j=0;j<32;j++){
      const a=Math.PI*j/16
      box(thumbWheel,j%8===0?cream:dull,.0129*Math.sin(a),.0007,.0129*Math.cos(a),.00103,.006,.0014,.00021,0,a)
    }
    for(let j=0;j<22;j++){
      const a=j*.069-.71
      const r=.0505
      box(body,j===11?orange:alloy,s*.055+r*Math.sin(a),r*Math.cos(a),.0215,.00052,j%5?.00113:.00214,.00046,0,0,0,-a)
    }
    const bar=group(body,.109*s,-.017,.022)
    box(bar,black,0,0,0,.015,.009,.008,.003)
    for(let j=-2;j<=2;j++)box(bar,dull,j*.00225,0,.004,.00069,.004,.00082,.0002)
    for(let j=0;j<33;j++){
      const a=j*.047
      const x=s*(.086+.035*Math.cos(a)),y=.016+.036*Math.sin(a)
      box(body,suede,x,y,.037+.004*Math.cos(a),.00059,.0011,.00083,.00016,0,0,s*a)
    }
  }
  batch(body,false)
  for(const h of hands){batch(h,false);body.add(h)}
  // The webbing pays out behind the shell and bends around the hand.
  // A closed section preserves the two woven edges at all extension lengths.
  const web=group(body),buckle=group(web)
  box(buckle,graphite,0,.002,0,.049,.011,.033,.004)
  box(buckle,alloy,0,-.003,.012,.045,.009,.015,.003)
  box(buckle,seal,0,-.004,.019,.036,.005,.005,.002)
  for(let i=-3;i<=3;i++)box(buckle,iron,.004*i,-.005,.022,.002,.005,.002,.0003)
  for(const s of [-1,1]){
    box(buckle,bronze,s*.024,0,.003,.005,.012,.034,.002)
    cyl(buckle,dull,s*.024,0,.021,.003,.003,H)
  }
  batch(buckle,false)
  const bands=[]
  for(const [m,offset,z,w,d] of [[seal,0,0,.0055,.029],[dull,.0002,.013,.0058,.0011],[seams,.0001,.015,.0023,.00092],[dull,.0002,-.013,.0058,.0011]]){
    const p=new T.BoxGeometry(1,1,1,72,1,1)
    put(web,p,m).frustumCulled=false
    bands.push({p,rest:p.attributes.position.clone(),offset,z,w,d})
  }
  function flex(amount){
    const drop=.014+.176*amount,deep=-.055+.039*amount
    web.visible=amount>.001
    if(!web.visible)return
    buckle.position.set(0,-.024-drop,deep)
    for(const {p,rest,offset,z,w,d} of bands){
      const points=p.attributes.position
      for(let i=0;i<points.count;i++){
        const a=rest.getX(i)*Math.PI,dx=Math.sin(a),dy=Math.cos(a)
        const side=rest.getY(i)*w+offset
        points.setXYZ(i,(.122-side)*dx,-.024-(drop-side)*dy,-.035+(deep+.035)*dy+z+d*rest.getZ(i))
      }
      points.needsUpdate=true;p.computeVertexNormals()
    }
  }
  const glow=new T.PointLight(0x96d5ff,.016,.314,1.83)
  glow.position.set(-.019,.055,.138)
  body.add(glow)
  function update({camera,time,wear,t=-1,inspect=0}){
    const grip=ramp(t,3.15,3.94)*(1-ramp(t,7.48,8.09))
    const pull=ramp(t,3.78,4.7)*(1-ramp(t,6.78,7.57))*(.977+.023*Math.cos(5*t))
    const check=ramp(t,2.04,3.16)*(1-ramp(t,3.73,4.71))
    const wrist=hands[1]
    // Both hands stay locked to the shell until the right hand pulls the strap.
    const reach=Math.sin(grip*Math.PI)
    wrist.position.set(.149-.153*grip,-.009-.059*grip-.156*pull-.053*reach,-.014+.035*grip+.018*pull+.087*reach)
    wrist.rotation.set(-.17*reach,.1*reach,-.82*grip)
    flex(pull)
    const rise=ramp(wear,.13,.898)
    const brace=ramp(wear,0,.247)*(1-ramp(wear,.24,.57))
    const draw=ramp(wear,.302,.995)
    power.value=ramp(wear,.122,.771)*(1-ramp(wear,.704,.915))
    glow.intensity=.016+.021*power.value
    body.position.set(
      camera.position.x+(-.007+.003*Math.cos(time*1.28))*(1-rise)-.055*ramp(wear,.56,.862),
      camera.position.y+mix(-.144+.0025*Math.sin(time*1.762),-.001,rise)-brace*.018,
      camera.position.z+mix(-.361+.003*Math.sin(time*.827),-.047,draw)-brace*.028
    )
    body.rotation.set(mix(-.407+.018*Math.sin(time*1.217),-.011,rise)+brace*.09,
      (.076+.013*Math.sin(time*.862))*(1-rise),(-.058+.017*Math.cos(time*1.044))*(1-rise)+brace*.121,'YXZ')
    body.position.y+=.007*inspect+.042*check+.128*pull+.021*grip
    body.position.z+=.021*inspect-.024*check-.022*pull
    body.rotation.x+=.071*inspect+.27*check+.2*pull
    body.rotation.y+=inspect*(.18*Math.cos((t-.46)*1.73)-.05)+.12*pull+.13*Math.sin(t*2.36)*check
    body.rotation.z+=inspect*(.06+.066*Math.sin(t*2.02))+.18*pull
  }
  return {update}
}
