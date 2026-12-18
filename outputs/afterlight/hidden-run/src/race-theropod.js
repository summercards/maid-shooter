import {joint,Sculpt,V,aim,bend,sin,cos,abs,max,min,ss,lerp,PI} from './race-anatomy.js'

const hide=0x716148,crest=0x594636,belly=0x978367,fold=0x66503a,knob=0x997c52
const gums=0x713636,lip=0x473635,shadow=0x180e0e,bone=0xe8d4a6,horn=0x332827

// A continuous skull from the occipital condyle to the premaxilla. The slight
// undulation of the gum follows each tooth socket along both jaws.
function skull(parent,mat){
  const head=joint(parent,'Cranium'),jaw=joint(head,'Dentary and tongue')
  const b=new Sculpt(head,mat,2701),j=new Sculpt(jaw,mat,2702)
  b.loft('z',[
    [-1.53,.09,.12,0,.61],[-1.09,1.136,1.217,0,.811],[-.38,1.484,1.565,0,1.072],
    [.355,1.559,1.371,0,1.076],[1.17,1.416,1.235,0,1.107],[1.901,1.241,.954,0,.971],
    [2.79,1.139,.922,0,.857],[3.61,1.103,.926,0,.842],[4.181,1.016,.757,0,.744],
    [4.486,.772,.616,0,.641],[4.7,.39,.479,0,.625],[4.77,.019,.088,0,.597]
  ],hide,3,60,5,0,0,(p,f,c,s,a)=>{
    if(s>.01)p.y+=.181*s*s-.09*sin(2.81*p.z)-.065*cos(15*p.z+.6*c)
    p.x*=1+.161*max(0,s)-.18*Math.exp(-4*(p.z-.836)**2-9*(p.y-1.611)**2)
    p.shade=.87-s*.21-.164*cos(a*6+sin(f*13))-.17*cos(1.4*p.z)
  })
  j.loft('z',[
    [-.98,.067,.048,0,-.07],[-.648,1.217,.65,0,-.22],[.178,1.464,.886,0,-.293],
    [.813,1.302,.759,0,-.441],[1.413,1.176,.491,0,-.53],[2.37,1.084,.416,0,-.668],
    [3.212,.992,.44,0,-.711],[3.888,.927,.519,0,-.697],[4.306,.717,.487,0,-.643],
    [4.52,.4,.318,0,-.589],[4.614,.03,.046,0,-.55]
  ],belly,3,47,4,0,0,(p,f,c,s,a)=>{
    p.y+=.037*sin(26*a+3*f)+.06*sin(p.z*3.2)
    p.shade=.65+.22*s+.17*cos(p.z*3.38)
  })
  b.mass([0,.166,2.23],[1.016,.173,2.39],gums,0,null,0,0,29)
  j.mass([0,-.312,2.37],[.979,.23,2.14],gums,0,null,0,0,28)
  j.loft('z',[[.18,.12,.107,0,-.026],[.966,1,.221,0,-.062],[1.707,.788,.294,0,-.093],
    [2.43,.694,.264,0,-.19],[3.653,.553,.236,0,-.109],[4.02,.071,.064,0,-.138]],
  0x914344,0,31,4,0,0,(p,f,c,s)=>{p.y-=.074*Math.exp(-18*c*c)})
  const throat=joint(head,'Hyoid and buccal folds')
  const g=new Sculpt(throat,mat,3306)
  g.mass([0,-.411,.721],[1.16,.683,.61],shadow)
  for(const s of [-1,1]){
    const x=v=>s*v
    g.mass([x(1.136),-.452,.858],[.156,.64,.477],gums,0,[0,0,s*.037])
    g.mass([x(1.24),-.444,.688],[.172,.661,.415],crest,3)
    for(let k=0;k<3;k++){
      const z=1.11+k*.149
      g.tube([[x(1.19),.12,z],[x(1.164),-.42,z-.098],[x(1.03),-1,z-.19]],[.079,.051,.047],0x8d4b45)
    }
    b.mass([x(1.15),.472,.167],[.557,.844,.848],fold,3,[.315,.031,0],0,0,25)
    b.tube([[x(1.042),.195,-.3],[x(1.559),.526,.36],[x(1.531),.697,.859],[x(1.389),.598,1.76],[x(1.1),.562,2.21]],
      [.04,.188,.226,.129,.016],crest,3,15,4)
    b.mass([x(1.24),1.511,.913],[.26,.508,.544],0x342822,3,[-.37,0,0])
    const angle=[-.025,-x(.549),.04]
    b.mass([x(1.387),1.53,1.044],[.213,.217,.246],0x251410,2,angle)
    b.mass([x(1.54),1.54,1.132],[.096,.149,.151],0xd49233,4,angle)
    b.mass([x(1.61),1.539,1.177],[.034,.122,.064],0x09060a,2,angle)
    b.mass([x(1.63),1.587,1.215],[.024,.024,.025],0xe1ffff,4)
    b.tube([[x(1.395),1.486,.669],[x(1.516),1.31,.913],[x(1.429),1.377,1.273],[x(1.317),1.541,1.51]],
      [.113,.1,.069,.101],knob,3,11,4)
    b.tube([[x(.782),1.805,-.851],[x(1.308),2.196,-.316],[x(1.486),2.283,.382],
      [x(1.466),1.905,1.045],[x(1.219),1.819,1.667],[x(.776),1.699,2.789],[x(.74),1.511,3.79],[x(.448),1.233,4.235]],
      [.073,.301,.369,.283,.271,.144,.185,.046],crest,3,18,4)
    b.tube([[x(1.515),1.951,.725],[x(1.405),2.322,.651],[x(1.284),2.63,.419],[x(1.071),2.677,.028]],
      [.122,.226,.154,.012],knob,3,12,4)
    b.mass([x(.92),1.022,3.88],[.181,.212,.415],shadow,0,[-.31,-s*.326,0])
    b.tube([[x(.881),1.171,3.36],[x(.989),1.284,3.788],[x(.938),1.164,4.149],[x(.901),.933,4.256],[x(1.06),.786,3.942]],
      [.03,.115,.123,.077,.012],fold,3,13,5)
    for(let i=0;i<20;i++){
      const u=i/19,z=1.572+2.64*u,r=1.276-.157*u-.151*u*u
      b.mass([x(r),.441+.074*sin(i*2.14),z],[.044+.038*b.random(),.067+.06*b.random(),.084],i%3?knob:crest,3,null,0,0,9)
    }
    for(let k=0;k<2;k++){
      const lower=k===1,mesh=lower?j:b,dir=lower?1:-1
      const arch=u=>{
        const f=max(0,(u-.72)/.28)*PI*.5
        const x0=1.229-.277*min(u,.72)/.72
        const z=.89+min(.72,u)*3.87+.966*sin(f)
        return [x((x0-.082*k)*cos(f)),(lower?-.25:.142)+.049*cos(15.2*u)+.07*cos(10.77*u+.35),z-.19*k]
      }
      const rim=Array.from({length:22},(_,i)=>arch(i/21))
      mesh.tube(rim,rim.map(()=>.164),gums,0,11,3)
      mesh.tube(rim.map(([a,y,z])=>[a*1.143,y-dir*.105,z+.066]),rim.map(()=>.139),lower?fold:crest,3,13,3)
      for(let i=0;i<15;i++){
        const u=(i+.5+.224*k)/15,[a,y,z]=arch(u)
        const h=dir*(.338+.327*sin(PI*u)+.193*b.random())*(lower?.79:1)
        const r=(.088+.054*sin(PI*u))*(lower?.835:1)
        mesh.tube([[a,y-.086*dir,z],[a,y+.21*h,z+.001],[a*.993,y+.56*h,z-.007],
          [a*.971,y+.829*h,z-.059],[a*.941,y+h,z-.14]],[.73*r,r,.7*r,.395*r,.004],
          i%3?bone:0xcdb690,2,10,3)
      }
    }
  }
  b.finish();j.finish();g.finish()
  return (t,pitch,yaw,gape)=>{
    head.rotation.set(pitch-.21*gape,yaw,.043*sin(t*6.7),'YXZ')
    jaw.rotation.x=.065+.83*gape
    throat.scale.y=1+1.01*gape
    throat.rotation.x=.12*gape
  }
}

function foot(rig,mat,s){
  const upper=joint(rig,'Femur'),calf=joint(rig,'Shank'),ankle=joint(rig,'Tarsals'),claws=joint(rig,'Digits')
  const a=new Sculpt(upper,mat,511+s),b=new Sculpt(calf,mat,912+s),c=new Sculpt(ankle,mat,601+s),k=new Sculpt(claws,mat,713+s)
  a.loft('y',[[-1.673,.135,.18],[-.904,1.16,1.317],[.061,1.305,1.578],[1.073,1.189,1.386],
    [2.377,.886,1.035],[3.051,.664,.738],[3.69,.087,.076]],hide,3,27,4,0,0,(p,f,c,s,a)=>{p.shade=.8+.18*cos(5*a+2*f)})
  b.loft('y',[[-.576,.25,.33],[-.148,.696,.711],[.874,.817,.948],[1.631,.681,.726],[2.498,.389,.423],[3.309,.15,.18]],crest,3)
  c.loft('y',[[-.37,.12,.153],[.19,.399,.413],[1.063,.342,.32],[1.863,.419,.49],[2.29,.216,.197]],fold,3)
  k.mass([0,.342,0],[.722,.357,.735],fold,3)
  for(let i=-1;i<=1;i++){
    const l=i===0?1:.816
    k.tube([[i*.216,.472,0],[i*.437,.369,.538],[i*.659,.291,.997*l],[i*.806,.239,1.584*l],[i*.881,.172,1.824*l]],
      [.236,.33,.272,.22,.119],hide,3,13,4)
    k.tube([[i*.756,.301,1.475*l],[i*.833,.283,1.736*l],[i*.908,.192,1.987*l],[i*.971,.018,2.151*l]],
      [.179,.18,.128,.012],horn,2,11,4)
    for(let j=0;j<4;j++)k.mass([i*(.396+.085*j),.607-.049*j,(.58+.247*j)*l],[.174,.096,.164],knob,3,[.166,0,0],0,0,10)
  }
  k.tube([[-s*.15,.606,-.187],[-s*.517,.567,-.501],[-s*.555,.254,-.635]],[.211,.16,.012],horn,3)
  a.finish();b.finish();c.finish();k.finish()
  const hip=V(),hock=V(),knuckle=V(),knee=V(),pole=V(s*.17,.21,1)
  return (core,stride,lift)=>{
    hip.set(s*1.176,.116,-.185).applyQuaternion(core.quaternion).add(core.position)
    hock.set(s*1.648,2.259+lift,-1.25+stride*.784)
    knuckle.set(s*1.723,.44+lift,stride)
    bend(knee,hip,hock,pole,3.17,3.069)
    aim(upper,hip,knee,3.17);aim(calf,knee,hock,3.069);aim(ankle,hock,knuckle,2.069)
    claws.position.set(knuckle.x,lift,knuckle.z)
    claws.rotation.set(lift*.362,s*.197,0)
  }
}

export function theropod(parent,mat){
  const rig=joint(parent,'Tyrannosaur'),core=joint(rig,'Pelvis, ribs and cervical spine')
  const b=new Sculpt(core,mat,71866)
  const contour=[[-3.93,.219,.361,0,-.181],[-3.29,1.184,1.236,0,.077],[-2.353,1.762,1.722,0,.342],
    [-.971,2.003,2.187,0,.501],[.681,2.156,2.557,0,.362],[1.982,2.147,2.554,0,.219],[3.058,1.861,2.234,0,.472],
    [4.016,1.638,1.937,0,.932],[4.793,1.441,1.79,0,1.61],[5.726,1.362,1.727,0,2.157],
    [6.523,1.226,1.459,0,2.415],[7.453,1.043,1.086,0,2.408],[7.812,.068,.121,0,2.341]]
  b.loft('z',contour,hide,3,55,6,0,0,(p,f,c,s,a)=>{
    const groove=sin(15.4*p.z+2.92*c+1.244*p.y+sin(3*a))
    p.x+=.049*c*groove;p.y-=.064*s*groove
    p.shade=.68+.24*s+.18*cos(3*a+f*28)+.11*groove
  })
  for(let i=1;i<contour.length-2;i++){
    const [z,r,h,,y]=contour[i],[z2,r2,h2,,y2]=contour[i+1]
    for(let k=0;k<4;k++){
      const f=k*.25,x0=lerp(z,z2,f),w=lerp(r,r2,f)
      for(const side of [-1,0,1]){
        const x=side*w*.33,height=lerp(h,h2,f)*(side?.946:1)+lerp(y,y2,f)
        b.mass([x,height-.019,x0],[.097+.072*b.random(),.074+.157*b.random(),.213],crest,3,[-.53,0,0],0,0,10)
      }
    }
  }
  const arms=[]
  for(const s of [-1,1]){
    b.mass([s*1.53,.113,2.917],[.597,1.124,1.081],hide,3,[-.457,0,0])
    const arm=joint(core,'Forelimb',s*1.591,-.214,3.348),a=new Sculpt(arm,mat,119+s)
    a.tube([[0,.388,-.335],[s*.367,-.493,-.167],[s*.573,-1.349,.287],[s*.492,-1.297,1.062],[s*.278,-1.103,1.447]],
      [.387,.484,.326,.234,.163],fold,3,17,5)
    for(const i of [-1,1]){
      a.tube([[s*.32,-1.102,1.293],[s*(.371+.126*i),-1.171,1.603],[s*(.381+.163*i),-1.492,1.879]],
        [.158,.126,.086],hide,3)
      a.tube([[s*(.381+.158*i),-1.391,1.803],[s*(.371+.171*i),-1.628,1.872],[s*(.39+.146*i),-1.936,1.763]],
        [.102,.074,.009],horn,2)
    }
    a.finish();arms.push(arm)
  }
  b.finish()
  const tail=[]
  let origin=core
  for(let i=0;i<6;i++){
    const section=joint(origin,'Caudal vertebrae',0,i?0:.126,i?-1.886:-2.91),q=new Sculpt(section,mat,760+i)
    const r=1.393-i*.219
    q.loft('z',[[-2.21,.012,.031],[-1.956,max(.028,r-.222),max(.022,r-.224)],[-.861,r-.091,r-.077],[.126,r,r],[.501,.041,.029]],hide,3)
    q.finish();origin=section;tail.push(section)
  }
  const pivot=joint(core,'Atlas and axis',0,2.134,7.463),look=skull(pivot,mat)
  const feet=[foot(rig,mat,-1),foot(rig,mat,1)]
  function update(t,d,emerge,strike,aimYaw=0,pace=0){
    const run=ss(emerge,0,.194)*(1-ss(emerge,.727,1)),p=emerge*PI*5.25
    const snap=ss(d,-12,0)*(1-ss(d,0,8)),lift=ss(d,0,24)*ss(49-d,0,20)
    const close=ss(d,-11,-1)*(1-ss(d,20,29))
    const gape=.055+.071*(1+sin(5.74*t))*(1-close)+.725*ss(d,-68,-27)*(1-ss(d,-11,0))
      +.157*close+.79*ss(d,20,29)*(1-ss(d,37,63))
    core.position.set(.136*sin(p)*run,5.557-.951*strike+.264*run*abs(cos(p))+.073*sin(t*3.6)*(1-snap)+.071*snap+.33*lift,0)
    core.position.x+=.325*pace
    core.rotation.set(-.091+.393*strike+.052*run*sin(p)+.084*snap-.317*lift,
      .067*sin(p)*run+.54*aimYaw+.07*sin(2.25*t)*(1-strike),.056*sin(p)*run-.125*lift+.037*pace)
    look(t,.269+.181*strike-core.rotation.x+.041*sin(4.288*t)*(1-snap)+.094*snap-.439*lift,
      .398-.282*strike+.096*sin(2.62*t)*(1-snap)-.38*lift+aimYaw,gape)
    for(let i=0;i<2;i++){
      const step=p+PI*i
      const stomp=max(0,(i?-1:1)*pace)
      feet[i](core,lerp((i?1:-1)*1.037,2.069*sin(step),run)+stomp*.994,
        run*max(0,cos(step))*1.27+stomp*1.64)
      arms[i].rotation.set(-.057+.17*sin(t*5+3*i)+.259*strike,0,.18*sin(step))
    }
    tail.forEach((v,i)=>{
      v.rotation.set(i?.021*cos(t*1.451-i*.331):-.127,.137*sin(2.48*t-i*.47)+.072,0)
    })
  }
  const toes=rig.children.filter(q=>q.name==='Digits')
  return {rig,update,toes,upper:pivot.getObjectByName('Cranium'),lower:pivot.getObjectByName('Dentary and tongue')}
}

