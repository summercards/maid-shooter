import * as T from 'three'
import {blockBatch} from './race-stone.js'
import {randomStream} from './gaussian.js'

const {sin,cos,PI,max,abs,pow}=Math
const tau=PI*2
const V=(...a)=>new T.Vector3(...a)
const green=0x5a907e,shadow=0x3b675e,rim=0x7fa994,verdigris=0x719d86,bronze=0x55796b
const smooth=T.MathUtils.smoothstep

// Surface-of-revolution sections and swept variable-radius strands share
// a single indexed copper mesh. The seams on a strand stay at the back.
function copperwork(parent){
  const positions=[],indices=[],colors=[]
  const c=new T.Color()
  function patch(rows,cols,col,point){
    const start=positions.length/3
    c.set(col)
    for(let i=0;i<=rows;i++)for(let j=0;j<=cols;j++){
      const u=i/rows,v=j/cols
      const [x,y,z,tone=1]=point(u,v,i,j)
      positions.push(x,y,z)
      colors.push(c.r*tone,c.g*tone,c.b*tone)
      if(!i||!j)continue
      const a=start+i*(cols+1)+j
      indices.push(a-cols-2,a-cols-1,a,a-cols-2,a,a-1)
    }
  }
  function loft(profile,col,shape=null,cols=34,samples=4){
    const path=new T.CatmullRomCurve3(profile.map(([h,a,b])=>V(a,h,b)),false,'catmullrom',.39)
    const axis=new T.CatmullRomCurve3(profile.map(([h,a,b,x=0,z=0])=>V(x,h,z)),false,'catmullrom',.39)
    let p,origin
    patch((profile.length-1)*samples,cols,col,(u,v,i,j)=>{
      if(!j){p=path.getPoint(u);origin=axis.getPoint(u)}
      const a=tau*(v-.5),x=origin.x+p.x*sin(a),z=origin.z+p.z*cos(a)
      return shape?shape(x,p.y,z,a,u):[x,p.y,z]
    })
  }
  function strand(path,col,cols=8,samples=4){
    const curve=new T.CatmullRomCurve3(path.map(([x,y,z])=>V(x,y,z)),false,'catmullrom',.56)
    const r=new T.CatmullRomCurve3(path.map(([,,,a,b=a],i)=>V(a,b,i)),false,'catmullrom',.37)
    const rows=(path.length-1)*samples
    let t,p,size,horizontal=V(0,0,1),side=V()
    patch(rows,cols,col,(u,v,i,j)=>{
      if(!j){
        t=curve.getTangent(u);p=curve.getPoint(u);size=r.getPoint(u)
        if(abs(t.dot(horizontal))>.995)horizontal=V(1,0,0)
        side.crossVectors(t,horizontal).normalize()
        horizontal.crossVectors(side,t).normalize()
      }
      return p.clone().addScaledVector(side,size.x*sin(tau*v))
        .addScaledVector(horizontal,size.y*cos(tau*v)).toArray()
    })
  }
  function mass(x,y,z,rx,ry,rz,col,tilt=0){
    patch(9,16,col,(u,v)=>{
      const q=(u-.5)*PI,k=cos(q),dx=sin(tau*v)*k*rx,dy=sin(q)*ry
      return [x+cos(tilt)*dx-sin(tilt)*dy,y+sin(tilt)*dx+cos(tilt)*dy,z+rz*cos(tau*v)*k]
    })
  }
  function finish(){
    const geo=new T.BufferGeometry()
    geo.setAttribute('position',new T.Float32BufferAttribute(positions,3))
    geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
    geo.setIndex(indices);geo.computeVertexNormals()
    const metal=new T.MeshPhongMaterial({vertexColors:true,side:T.DoubleSide,specular:0x23332a,shininess:14})
    metal.onBeforeCompile=s=>{
      s.vertexShader='varying vec3 plate;\n'+s.vertexShader.replace('#include <begin_vertex>',`
        #include <begin_vertex>
        plate=position;
      `)
      s.fragmentShader='varying vec3 plate;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
        vec3 q=plate*vec3(3.7,2.,5.1);
        float moss=sin(q.x+cos(q.y*.35)+q.z*.7)*cos(q.z+sin(2.*q.y));
        float seam=abs(fract(plate.y*.483+.17*sin(.21*q.x))-.5);
        float patina=.921+.092*moss+.069*sin(q.y*.53+q.z);
        outgoingLight*=patina*(.846+.154*smoothstep(.015,.049,seam));
        outgoingLight+=vec3(.019,.047,.033)*smoothstep(.18,.92,moss);
        #include <opaque_fragment>
      `)
    }
    const mesh=new T.Mesh(geo,metal)
    mesh.name='Repoussé copper · gown, diadem and torch bearer'
    parent.add(mesh)
  }
  return {loft,strand,mass,finish}
}

function drapery({loft,strand,mass}){
  // Body in metres above the plinth. Shift the standing hip to the right,
  // exposing the trailing ankle under the asymmetrical lower hem.
  mass(-1.63,.79,3.51,1.37,.807,2.247,bronze,-.026)
  mass(2.43,.967,1.33,1.49,.982,2.48,shadow,.083)
  for(let i=0;i<5;i++)mass(-2.58+i*.443,.762,5.364-.096*i,.307,.34,.534,verdigris)
  const body=[
    [.18,5.62,4.3,.14,.13],[.97,5.84,4.77,.18,.052],[3.42,5.52,4.166,.51,-.19],
    [6.608,5.537,4.12,.42,-.057],[11.51,5.084,3.898,.23,.19],[14.7,4.731,3.51,.032,.064],
    [18.91,4.826,3.309,-.226,-.09],[21.196,4.38,3.176,-.28,-.044],
    [23.628,4.832,3.36,-.193,.15],[25.564,5.081,3.05,-.11,.07],
    [26.819,5.273,2.682,-.19,-.23],[27.468,4.12,2.216,-.21,-.13],
    [28.061,1.521,1.594,0,.165],[28.08,.071,.075,0,.17]]
  loft(body,green,(x,y,z,a,u)=>{
    const wrap=smooth(y,5,19),facing=max(0,cos(a)),chest=smooth(y,16,23)*(1-smooth(y,24,27))
    const q=a+.071*sin(.4*y+3*a)+.019*y+.579*wrap
    const folds=.459*sin(13*q)+.179*sin(23*q+.179*y)+.116*cos(41*q+y*.07)
    const rib=.361*sin(1.76*y+1.231*x)+.15*sin(3.09*y+2.22*x)
    const deep=(1-.423*wrap)*folds+wrap*.37*ring(a)*sin(x*2.61+y)
    const lift=pow(1-u,6)*(.467+.32*sin(6*a)+max(0,cos(a+.31))*.72)
    return [x+sin(a)*deep,y+lift,z+cos(a)*deep+facing*chest*(.44+rib),.897+deep*.315+chest*rib*.275]
  },128,8)
  function ring(a){return .55+.45*cos(a)}
  // Layered shoulder mantle. Nested changes in depth form overlapping
  // ridges rather than tangential ink lines on the torso.
  for(let i=0;i<7;i++){
    const q=i/6,r=.279+.231*sin(PI*q)
    strand([[-5.78,27.56-q*7,-.74,.51],[-5.26,26.7-q*7.41,1.15,.611],
      [-3.47,25.176-q*6.91,2.879,r*1.49],[-1,24.16-q*6.2,3.781+.46*q,r],
      [1.24,23.49-q*6.719,3.782+.38*q,r],[3.51,22.67-q*7.99,2.817+.38*q,r*.979],
      [4.76,21.72-q*8.73,1.99,r*.833],[5.286,18.618-q*6.94,.56,.05]],
      i%2===0?verdigris:green,12,6)
  }
  for(let j=0;j<5;j++){
    const t=(j-2)*.543
    strand([[-4.72+t*.29,23.994,2.01,.527],[-4.97+t*.37,19.779,2.46,.651],
      [-4.23+t*.62,14.64+t,2.717,.36],[-3.72+t,10.37,3.376,.34],
      [-3.93+t,5.72,3.321,.477],[-4.73+t*.73,1.179,2.84,.183]],j%2?green:shadow)
  }
  // Neckline, raised sleeve and its hanging return.
  strand([[-5.857,27.67,.19,.777],[-4.184,27.464,1.706,.585],
    [-1.146,26.648,2.63,.362],[1.239,26.588,2.689,.353],[4.41,27.428,.276,.666]],rim)
  strand([[-5.273,30.177,-.16,1.596],[-6.17,28.283,-.41,2.514],[-6.09,25.703,-.226,2.717],
    [-5.99,21.879,-.24,1.819],[-5.196,18.904,.025,.283]],green,24,7)
  for(let j=0;j<5;j++){
    const x=-7.661+.71*j
    strand([[x+.692,29.694,.637,.229],[x,27.374,1.512,.469],[x,25.186,1.83,.34],
      [x+.26,22.62,.876,.363],[x+1,19.558,.36,.07]],j%2?shadow:verdigris)
  }
}

function portrait({loft,strand,mass},b,top){
  loft([[26.9,1.6,1.45],[28.61,1.294,1.44],[30.07,1.46,1.57]],green)
  loft([[28.69,.131,.391,0,1.57],[28.92,.882,.996,0,1.142],[29.39,1.434,1.513,0,.667],
    [30.28,1.861,1.896,0,.322],[31.64,2.021,2.191,0,.105],[32.87,2.11,2.28,0,-.046],
    [33.78,1.739,1.875,0,-.18],[34.778,.39,.636,0,-.191]],verdigris,
    (x,y,z,a)=>[x,y,z-.19*max(0,cos(a))*Math.exp(-((y-31.39)**2)*5),1],44)
  mass(0,32.33,-1.843,2.211,2.353,1.929,shadow)
  for(const side of [-1,1]){
    mass(side*2.02,31.126,-.078,.337,.659,.405,green)
    mass(side*.739,31.402,1.912,.536,.193,.199,shadow)
    strand([[side*.164,31.803,2.214,.203],[side*.732,31.911,2.155,.215],
      [side*1.468,31.679,1.593,.059]],green)
    strand([[side*.257,31.34,2.19,.066],[side*.769,31.28,2.14,.095],
      [side*1.311,31.39,1.773,.026]],rim)
    for(let j=0;j<5;j++){
      const shift=j*.274
      strand([[side*.17,33.351+shift*.51,1.628,.353],[side*1.32,33.11+shift*.33,1.844-shift,.45],
        [side*2.209,32.451-shift*.53,.817-shift,.479],[side*2.387,31.529-shift,-.131-shift,.432],
        [side*1.989,30.594-shift,-.927-shift,.433],[side*1.113,29.521-shift*.49,-1.543,.109]],
        j%2?green:bronze,9,5)
    }
  }
  strand([[0,31.994,2.12,.165,.226],[0,31.321,2.237,.221,.263],[0,30.722,2.58,.288,.303],
    [0,30.62,2.379,.401,.206]],verdigris)
  mass(0,30.031,2.201,.621,.09,.15,shadow)
  mass(0,29.847,2.173,.542,.139,.147,rim)
  for(const [h,r,c] of [[33.482,2.493,shadow],[34.095,2.422,green],[34.556,2.526,rim]]){
    b.pole(0,top+h,0,r,.263,c)
  }
  for(let i=0;i<25;i++){
    const a=i*tau/25
    b.cube(sin(a)*2.236,top+34.05,cos(a)*2.236,.365,.921,.511,verdigris,0,a)
  }
  for(let j=-3;j<=3;j++){
    const a=j*.509,dx=sin(a),dy=cos(a)
    strand([[dx*2.11,33.19+dy*1.06,-.181,.512,.344],[dx*3.23,33.375+dy*2.23,-.193,.417,.268],
      [dx*6.868,33.522+dy*6.32,-.469,.047,.049]],rim,5,3)
  }
}

function emblems({loft,strand,mass},b,top){
  const x=-7.77,z=1.68
  strand([[-4.2,26.144,0,2.13],[-5.744,28.83,.28,1.831],[-6.78,32.326,.651,1.39],
    [-7.254,35.642,.892,1.561],[-7.663,39.91,1.248,.964],[x,41.656,z,1.075]],verdigris,36,5)
  mass(x-.209,41.877,z,1.179,1.382,1.337,green)
  for(let i=0;i<4;i++){
    const y=41.113+i*.555
    strand([[x-1.086,y,z-.189,.301],[x-1.096,y+.116,z+.914,.397],
      [x-.446,y+.131,z+1.325,.341],[x+.342,y+.051,z+1.181,.288],[x+.655,y,z+.795,.084]],rim)
  }
  strand([[x+.697,41.317,z-.44,.468],[x+1.187,42.333,z+.218,.439],[x+.531,42.727,z+.881,.293]],green)
  b.pole(x,top+42.13,z,.704,6.369,bronze)
  b.pole(x,top+39.01,z,.979,.367,green)
  b.emit('cap',green,x,top+38.74,z,.713,.43,.708)
  for(const [y,r,h,c] of [[43.82,.976,.292,rim],[44.46,1.334,.715,bronze],[44.944,1.983,.293,rim],
    [45.227,2.178,.276,shadow],[45.471,2.002,.183,verdigris],[46.137,1.215,.466,bronze]]){
    b.pole(x,top+y,z,r,h,c)
  }
  for(let i=0;i<24;i++){
    const a=tau*i/24,dx=sin(a),dz=cos(a)
    b.pole(x+dx*1.933,top+45.796,z+dz*1.933,.063,.772,bronze)
    b.beam([x+dx*1.933,top+46.172,z+dz*1.933],
      [x+sin(a+tau/24)*1.933,top+46.172,z+cos(a+tau/24)*1.933],.099,rim)
    b.beam([x+dx*.993,top+43.913,z+dz*.993],[x+dx*1.815,top+44.899,z+dz*1.815],.136,green)
  }
  loft([[46.292,.329,.349,x,z],[46.861,1.161,.953,x,z],[47.717,1.263,.944,x+.071,z],
    [48.653,.744,.631,x+.539,z],[49.369,.461,.341,x+.663,z],[50.113,.039,.031,x+.451,z]],
    0xfcb042,(x,y,z,a)=>[x+sin(a)*.113*sin(9*a+y*1.32),y,z,1.81+.44*cos(9*a+y*1.32)],43)
  strand([[x,46.927,z,.843],[x-.861,47.493,z+.08,.563],[x-1.054,48.374,z,.398],
    [x-1.025,49.079,z-.185,.017]],0xe99627,15,4)
  b.mist(x,top+48,z,1.497,1.827,1.494,2.16,.924,.125,.387)
  // The book is tilted back against the crook of the left arm.
  strand([[3.34,26.024,.066,2.023],[5.184,25.137,-.281,2.53],[6.218,21.662,-.227,2.65],
    [6.121,18.42,1.051,2.384],[5.261,16.328,1.143,1.192],[4.774,14.885,.618,.031]],green,25,5)
  for(let i=0;i<5;i++){
    const t=i*.663
    strand([[4.672,26.18-t*.49,-1.55,.44],[6.983,24.621-t,.077,.714],
      [7.96,22.041-t,1.394,.561],[6.638,21.039-t,3.04,.363],[4.329,20.43-t,2.352,.168]],
      i%2?verdigris:shadow)
  }
  const rx=-.384,ry=.231,rz=-.423
  b.cube(5.511,top+22.449,4.036,4.711,7.943,1.171,bronze,rx,ry,rz)
  b.cube(5.668,top+22.736,4.644,4.802,8.018,.269,rim,rx,ry,rz)
  strand([[7.229,19.043,1.889,1.362],[6.85,19.291,4.103,1.168],
    [6.521,20.167,5.422,.891],[6.097,20.989,5.701,.798]],verdigris,19)
  for(let j=0;j<4;j++){
    const y=20.314+j*.329
    strand([[6.233,y,5.761,.219],[5.683,y+.219,5.941,.241],
      [4.748,y+.388,5.986,.167],[4.487,y+.426,5.783,.113]],rim)
  }
}

function island(b){
  const granite=0x9d8d79,stone=0xb1a491,basalt=0x575852
  for(const [y,r,h,c] of [[-.7,66,3.11,basalt],[1.17,65,.76,granite],[1.571,63,.719,0x696d45],
    [3.121,42,3.122,0x705d50],[4.733,42,.394,granite]])b.pole(0,y,0,r,h,c)
  for(let i=0;i<22;i++){
    const a=i*PI/11,r=i%2?38:54
    const q=(i+1)*PI/11,r2=i%2?54:38
    const x=r*sin(a),z=r*cos(a),x2=r2*sin(q),z2=r2*cos(q)
    const yaw=Math.atan2(x-x2,z-z2),len=Math.hypot(x2-x,z2-z)
    for(const [h,w,d,c] of [[3.448,3.417,4.74,0x846a56],[5.257,.431,5.393,granite]]){
      b.cube((x+x2)*.5,h,(z+z2)*.5,d,w,len+1.63,c,0,yaw)
    }
    for(let k=0;k<5;k++){
      const f=(k+.5)/5
      b.pole(x+(x2-x)*f,5.51,z+(z2-z)*f,.129,.824,ironColor)
    }
  }
  for(const [y,w,h,c] of [[5.969,36,3.164,granite],[7.986,32,1.14,stone],[10.688,29,4.76,granite],
    [13.28,30.62,.889,stone],[15.056,27.81,3.076,granite],[17.052,26.81,.924,stone],
    [23.17,24.03,11.576,granite],[28.99,25.411,.922,stone],[32.727,21.913,6.714,0x625c52],
    [36.455,24.876,1.55,granite],[37.361,26.813,.774,stone],[40.863,21.675,6.426,granite],
    [44.487,23.615,1.013,stone],[45.149,24.559,.536,basalt],[45.689,24.926,.56,stone],
    [47.83,18.179,3.717,granite],[49.936,16.91,1.105,stone],[50.66,15.17,.677,bronze]]){
    b.cube(0,y,0,w,h,w,c)
  }
  for(let i=0;i<4;i++){
    const a=PI*.5*i
    const face=(x,y,z,w,h,d,c)=>b.cube(x*cos(a)+z*sin(a),y,z*cos(a)-x*sin(a),w,h,d,c,0,a)
    for(let j=-5;j<=5;j++){
      face(j*2.152,32.794,11.33,.666,6.397,.833,stone)
      face(j*2.152,35.237,11.37,.996,.57,1.089,granite)
      face(j*2.152,30.204,11.397,1.031,.627,.977,granite)
      face(j*2.052,41.226,10.991,.457,5.527,.556,stone)
      face(j*2.211,46.444,12.11,.087,1.052,.097,bronze)
    }
    for(let j=0;j<10;j++)face(0,17.894+j*1.129,12.082,24.119,.075,.136,0x6d6557)
    for(let j=-3;j<=3;j++)face(j*3.03,10.711,14.528,1.078,2.049,.079,basalt)
    face(0,46.945,12.121,23.159,.092,.105,bronze)
    for(const side of [-1,1])face(10.886*side,23.259,12.158,1.86,11.104,.584,stone)
  }
  const r=randomStream(1375)
  for(let i=0;i<75;i++){
    const a=tau*r(),dist=54+r()*7
    const x=sin(a)*dist,z=cos(a)*dist,h=1.536+2.717*r()
    b.pole(x,2.26+h*.5,z,.178,h,0x473728)
    b.emit('leaf',r()<.5?0x576639:0x697444,x,2.751+h,z,2.837,h*.78,2.74)
  }
}
const ironColor=0x403c34
export function liberty(scene,track){
  const group=new T.Group()
  group.name='Harbor · Liberty Island'
  scene.add(group)
  track.pose(group,565,119,-track.height(565))
  group.rotateY(-.493)
  const b=blockBatch(group)
  island(b)
  const sculpture=new T.Group()
  sculpture.position.y=51
  group.add(sculpture)
  const copper=copperwork(sculpture)
  drapery(copper);portrait(copper,b,51);emblems(copper,b,51)
  copper.finish();b.finish()
  return group
}
