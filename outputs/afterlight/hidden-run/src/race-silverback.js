import {joint,Sculpt,V,aim,bend,sin,cos,abs,max,ss,lerp,PI} from './race-anatomy.js'

const umber=0x292528,coat=0x201d20,guard=0x3a3534,leather=0x383334,pad=0x292526
const shadow=0x100d0e,ivory=0xcbb488,gum=0x843c3b

function expression(chest,mat){
  const head=joint(chest,'Sagittal crest, mask and upper mandible')
  const cranium=new Sculpt(head,mat,1461)
  cranium.loft('y',[
    [-2.28,.1,.09,0,-.26],[-1.88,1.61,1.38,0,-.49],[-.93,2.07,1.97,0,-.39],
    [.43,2.21,2.04,0,-.37],[1.41,1.91,1.99,0,-.211],[2.3,1.42,1.53,0,-.4],
    [2.89,.88,1.21,0,-.24],[3.18,.09,.13,0,-.33]
  ],umber,1,44,5,2370,.566,(p,t,c,s,a)=>{
    p.z+=.09*sin(a*7+t)*sin(t*3.14)
    p.shade=.64+.39*t
  })
  cranium.loft('y',[
    [-1.32,.68,.55,0,1.08],[-.88,1.4,.83,0,1.1],[-.28,1.6,.87,0,1.07],
    [.45,1.82,.82,0,1.06],[.92,1.78,.83,0,.97],[1.43,1.65,.91,0,1.07],
    [1.76,1.28,.8,0,1.09],[2.05,.74,.52,0,1.12],[2.16,.12,.24,0,1.22]
  ],leather,0,48,4,0,0,(p,t,c,s)=>{
    p.z-=.24*Math.exp(-22*(abs(c)-.46)**2-114*(t-.553)**2)
    p.z+=.026*sin(p.x*36+sin(p.y*12))*max(s,0)
  })
  for(let i=0;i<3;i++){
    const y=1.63+i*.127,w=1.29-i*.19,z=1.91-i*.025
    cranium.tube([[-w,y+.124,z-.29],[-w*.41,y+.049,z],[0,y-.027,z-.018],[w*.43,y+.041,z],[w,y+.13,z-.281]],[.006,.043,.047,.044,.006],0x393231)
  }
  const eyebrows=[],irises=[]
  for(const side of [-1,1]){
    const x=a=>side*a
    cranium.mass([x(1.73),-.09,.52],[.71,1.77,1.22],coat,1,[.17,0,side*.017],828,.63)
    cranium.mass([x(1.68),-.93,.39],[.69,1.44,1.11],umber,1,[-.19,0,side*.29],642,.79)
    cranium.mass([x(2.11),.456,-.399],[.222,.466,.318],leather)
    cranium.mass([x(2.24),.53,-.356],[.133,.349,.201],pad)
    cranium.mass([x(.801),.882,1.681],[.673,.494,.23],shadow,0,[0,0,x(.239)])
    const brow=joint(head,'Frontal arch',0,1.03,1.812),b=new Sculpt(brow,mat,477+side)
    b.tube([[x(.022),.143,.091],[x(.36),.141,.133],[x(.786),.262,.131],[x(1.21),.352,-.028],[x(1.55),.272,-.207],[x(1.703),.004,-.391]],
      [.126,.287,.296,.286,.194,.018],0x373131,0,17,5)
    b.tube([[x(.088),.548,-.061],[x(.216),.34,.189],[x(.31),.297,.207],[x(.492),.361,.194],[x(.92),.503,.059]],[.013,.081,.13,.108,.023],leather)
    // A short guard coat frames the naked orbital skin. Strands follow
    // the moving arch so the brow can compress independently of the eye.
    b.mass([x(1.17),.447,-.129],[.668,.222,.335],coat,1,[.1,side*.34,side*.021],282,.278,19)
    for(let i=0;i<7;i++){
      const v=.09*i
      b.tube([[x(.418+v),.038,.216],[x(.55+v),.078,.311-v*.12],[x(.687+v),.161,.342-v*.217],
        [x(.78+v),.255,.313-v*.294]],[.012,.028,.042,.007],i%2?0x352c2b:0x2d2525)
    }
    b.finish();eyebrows.push(brow)
    const socket=joint(head,'Iris',x(.795),.878,1.891),eye=new Sculpt(socket,mat,873)
    eye.mass([0,0,0],[.246,.171,.167],0x60422e)
    eye.mass([0,0,.128],[.123,.124,.057],0x68452a,4)
    eye.mass([0,0,.17],[.084,.089,.027],0x100c0c)
    eye.mass([-.037,.045,.194],[.028,.024,.012],0xd4edff,4)
    eye.finish();irises.push(socket)
    cranium.tube([[x(.424),.886,1.946],[x(.583),.797,1.957],[x(.912),.751,1.969],[x(1.219),.878,1.85],[x(1.391),.934,1.769]],
      [.028,.062,.083,.077,.025],0x3f3733)
    for(let j=0;j<5;j++){
      const f=j*.118
      cranium.tube([[x(.691+f),.666,1.918-f*.115],[x(1.088+f),.499+f*.075,1.896-f*.408],
        [x(1.272+f),.228+f*.13,1.741-f*.49],[x(1.361+f),-.185+f*.4,1.599-f*.66]],
        [.016,.073,.064,.003],j%2?0x3e3733:0x342c2a)
    }
    cranium.tube([[x(.416),.205,2.171],[x(.757),-.061,2.163],[x(1.147),-.48,2.024],[x(1.395),-.988,1.664],[x(1.31),-1.345,1.28]],
      [.069,.185,.245,.201,.024],0x3c3330,0,16,5)
    for(let i=0;i<3;i++){
      const d=.068*i
      cranium.tube([[x(.899),.214+d,2.38],[x(1.11+d),.05,2.146],[x(1.26+d),-.331,2.041-d],
        [x(1.403+d),-.671,1.89-d],[x(1.353+d),-1.069,1.76-d]],[.019,.052,.061,.043,.014],
        i%2?0x211b19:0x483d39,0,10,3)
    }
    cranium.mass([x(1.698),-.73,.983],[.42,.79,.66],0x312a29,1,[.24,x(.29),x(.193)],379,.438)
  }
  // Broad, folded nose and recessed, paired nostrils.
  cranium.mass([0,.699,1.974],[.397,.624,.33],leather)
  cranium.mass([0,.251,2.055],[.919,.531,.496],0x403a37,0,null,0,0,30)
  for(const s of [-1,1]){
    cranium.mass([s*.575,.221,2.221],[.456,.382,.373],0x423a37)
    cranium.mass([s*.437,.242,2.557],[.34,.15,.075],shadow,0,[.12,0,s*.372])
    cranium.tube([[s*.105,.201,2.569],[s*.239,.327,2.608],[s*.567,.461,2.572],[s*.793,.403,2.5],[s*.91,.099,2.423],[s*.692,-.038,2.459]],
      [.022,.084,.102,.081,.097,.013],0x524945,0,12,4)
    cranium.tube([[s*.217,.54,2.376],[s*.324,.678,2.193],[s*.243,.901,2.197],[s*.35,1.211,2.131]],[.009,.086,.092,.062],0x38302e)
  }
  cranium.loft('y',[
    [-1.197,.911,.282,0,2.121],[-1.062,1.383,.624,0,2.045],[-.698,1.299,.761,0,2.051],
    [-.378,1.012,.59,0,2.128],[-.132,.677,.433,0,2.155],[.054,.456,.27,0,2.243]
  ],0x483c38,0,48,4,0,0,(p,f,c,s)=>{
    p.z+=max(0,s)*(.022*sin(p.x*34+f*.45)+.012*cos(p.x*21))
    p.y-=.281*c**4
  })
  cranium.mass([0,-1.12,1.928],[1.188,.301,.829],gum,0,null,0,0,32)
  cranium.tube([[-1.34,-1.39,1.907],[-1.106,-1.129,2.391],[-.529,-.971,2.672],[0,-.961,2.721],[.54,-.961,2.682],[1.096,-1.135,2.376],[1.337,-1.371,1.918]],
    [.095,.164,.151,.148,.16,.172,.083],0x3b3230,0,13,4)
  const lower=joint(head,'Lower mandible',0,-.979,.851),jaw=new Sculpt(lower,mat,104)
  jaw.mass([0,-.984,1.034],[1.167,.389,1.011],leather,0,null,0,0,28)
  jaw.mass([0,-1.13,.988],[1.014,.319,.818],coat,1,null,621,.395,26)
  jaw.mass([0,-.974,1.465],[1.073,.323,.616],0x463934,0,null,0,0,26)
  jaw.mass([0,-.763,1.097],[1.082,.18,.875],0x692e31)
  jaw.loft('z',[[.52,.072,.044,0,-.309],[.828,.797,.195,0,-.381],
    [1.191,.811,.262,0,-.438],[1.542,.72,.193,0,-.529],[1.783,.294,.049,0,-.626]],
    0x753638,0,31,4,0,0,(p,f,c,s)=>{
      p.y-=.061*Math.exp(-19*c*c)
      p.shade=.35+.69*f
    })
  jaw.tube([[-1.307,-.36,.825],[-1.084,-.762,1.44],[-.746,-.878,1.82],[0,-.889,1.972],[.749,-.876,1.807],[1.083,-.766,1.431],[1.295,-.414,.822]],
    [.129,.213,.165,.177,.166,.218,.137],0x51413c,0,15,4)
  const throat=joint(head,'Throat',0,-.97,1.289),cavity=new Sculpt(throat,mat,816)
  cavity.mass([0,-.416,.09],[1.195,.488,.408],0x180c12,0,null,0,0,32)
  for(const side of [-1,1]){
    cavity.mass([side*1.113,-.431,.304],[.244,.544,.332],0x402e2b,0,[0,0,-.08*side])
    cavity.mass([side*.997,-.463,.39],[.11,.479,.218],0x69292a)
    jaw.mass([.872*side,-.59,.63],[.401,.517,.812],leather,0,[.441,0,0])
    for(let j=0;j<2;j++){
      const x=side*(.169+j*.347),z=2.644-.067*j
      const chip=side>0&&j?.077:0
      cranium.loft('y',[[-1.502+chip,.053,.037,x,z],[-1.47+chip,.144,.09,x,z],[-1.3,.169,.152,x,z],[-1.169,.104,.104,x,z-.042]],ivory,2,15,2)
    }
    const x=side*.865
    cranium.tube([[x,-1.163,2.421],[x,-1.39,2.544],[x*1.051,-1.64,2.53],[x*1.057,-1.919,2.449],[x,-2.036,2.386]],
      [.154,.192,.134,.072,.004],0xd2bd94,2,17,4)
    for(let i=0;i<3;i++){
      const a=side*(.123+.237*i)
      jaw.mass([a,-.662,1.836-.041*i],[.118,.169,.124],ivory,2)
    }
    jaw.tube([[side*.78,-.723,1.59],[side*.8,-.473,1.64],[side*.794,-.194,1.689]],[.103,.123,.008],ivory,2)
    for(let j=0;j<4;j++){
      const z=2.163-j*.223
      cranium.mass([side*.938,-1.37,z],[.133,.207,.118],0xb29d7c,2)
    }
  }
  cranium.finish();jaw.finish();cavity.finish()
  return (t,pitch,yaw,roar)=>{
    const gape=roar*(1+.038*sin(t*22))
    head.position.set(0,7.94+.61*roar,3.38+.092*roar)
    head.rotation.set(pitch-.237*roar,yaw,.028*sin(t*7)*roar,'YXZ')
    lower.rotation.x=.026+gape*.751
    lower.rotation.z=.023*sin(t*11.62)*roar
    throat.scale.set(1,.97+gape*1.326,1-.25*gape)
    for(let j=0;j<2;j++){
      eyebrows[j].position.y=.957+.031*roar+.038*sin(t*3.27+j)
      eyebrows[j].rotation.z=(j?1:-1)*.123*roar
      irises[j].rotation.y=-yaw*.42
      irises[j].scale.y=.668+.109*roar-.608*powBlink(t)
    }
  }
}
const powBlink=t=>ss(cos(2.41*t),.987,1)

function arm(rig,mat,side){
  const upper=joint(rig,'Deltoid and biceps'),lower=joint(rig,'Radius and ulna'),hand=joint(rig,'Knuckles')
  const b=new Sculpt(upper,mat,700+side),f=new Sculpt(lower,mat,181+side),k=new Sculpt(hand,mat,135+side)
  b.loft('y',[[-1.486,.03,.03],[-1.019,1.754,1.986],[.548,2.511,2.479],[2.071,2.249,2.161],
    [3.268,1.971,1.914],[4.964,1.575,1.714],[6.105,1.58,1.512],[6.889,.27,.21]],
  coat,1,32,4,2620,1.037,(p,f,c,s,a)=>{
    p.z+=.218*cos(3*a+f*2)*sin(f*3.14)
    p.x+=.167*sin(a*4-f*2)
  })
  f.loft('y',[[-.893,.11,.11],[.28,1.636,1.671],[1.863,2.04,2.01],[3.173,1.821,1.795],
    [4.99,1.466,1.394],[6.19,1.264,1.149],[6.8,.639,.543]],umber,1,32,4,2680,.716,
  (p,f,c,s,a)=>{p.x+=.112*sin(5*a+f*2);p.shade=1-.36*f})
  k.mass([0,0,0],[1.437,1.27,1.379],leather,0,null,0,0,30)
  k.mass([0,.676,-.301],[1.426,.998,1.223],coat,1,null,532,.5)
  for(let j=0;j<4;j++){
    const x=(j-1.51)*.659*side,y=abs(j-1.46)*.154
    k.tube([[x*.886,.487,.51],[x,.039,1.072],[x,-.936+y,1.299],[x,-1.446+y,.869],[x,-1.071+y,.384]],
      [.24,.442,.407,.363,.246],0x3d3531,0,15,4)
    k.mass([x,-1.366+y,.676],[.253,.161,.281],0x201d20)
    for(let i=0;i<3;i++){
      const dy=-.674-i*.13+y
      k.tube([[x-.278,dy,1.514],[x,dy+.047,1.648],[x+.274,dy,1.523]],[.002,.036,.006],pad)
    }
  }
  k.tube([[-side,.033,.041],[-1.389*side,-.346,.731],[-1.27*side,-.816,1.118],[-.801*side,-1.119,1.136]],
    [.404,.446,.388,.287],0x443934,0,15,4)
  b.finish();f.finish();k.finish()
  const shoulder=V(),elbow=V(),wrist=V(),pole=V()
  return (chest,t,where,facing,flex)=>{
    shoulder.set(4.896*side,6.274,.026).applyQuaternion(chest.quaternion).add(chest.position)
    wrist.copy(where)
    pole.set((1.03-.96*flex)*side,.07+.365*flex,-1.22)
    bend(elbow,shoulder,wrist,pole,6.29,6.46)
    aim(upper,shoulder,elbow,6.29);aim(lower,elbow,wrist,6.46)
    hand.position.copy(wrist)
    hand.rotation.set(facing,.084*side,-side*.13+sin(t*4)*.033,'YXZ')
  }
}

function hindleg(rig,mat,s){
  const thigh=joint(rig,'Thigh'),shin=joint(rig,'Calf'),foot=joint(rig,'Heel and toes')
  const a=new Sculpt(thigh,mat,3813+s),b=new Sculpt(shin,mat,557+s),c=new Sculpt(foot,mat,727+s)
  a.loft('y',[[-1.101,.22,.22],[.061,1.746,1.893],[1.218,2.042,2.251],[3.133,1.601,1.647],[4.38,.297,.364]],umber,1,25,4,1330,.75)
  b.loft('y',[[-.954,.139,.115],[.037,1.181,1.331],[1.184,1.491,1.36],[3.36,.973,.95],[4.184,.215,.213]],coat,1,25,4,943,.576)
  c.mass([0,.658,.261],[1.047,.663,1.617],leather)
  for(let j=0;j<4;j++){
    const x=(j-1.5)*.462*s
    c.mass([x,.391,1.519-.124*j],[.284,.38,.849],leather)
    c.mass([x,.506,2.235-.124*j],[.19,.124,.181],pad)
  }
  c.mass([-s*.88,.419,.977],[.427,.364,.856],leather,0,[0,-s*.859,0])
  a.finish();b.finish();c.finish()
  const hip=V(),knee=V(),ankle=V(),pole=V(s*.677,0,1)
  return (chest,lift,step,spire)=>{
    hip.set(1.833*s,.121,-.38).applyQuaternion(chest.quaternion).add(chest.position)
    foot.position.set(s*2.61,lift,-.51+step)
    foot.rotation.set(.28*ss(lift,.16,2),s*.326,0)
    if(spire){
      foot.position.x=lerp(foot.position.x,s<0?-4.12:-2.56,spire)
      foot.position.y=lerp(foot.position.y,s<0?4:.12,spire)
      foot.position.z=lerp(foot.position.z,s<0?2.42:3.12,spire)
      foot.rotation.x=lerp(foot.rotation.x,-1.07,spire)
      foot.rotation.y=lerp(foot.rotation.y,-.754,spire)
    }
    ankle.copy(foot.position);ankle.y+=.822
    bend(knee,hip,ankle,pole,3.844,3.733)
    aim(thigh,hip,knee,3.844);aim(shin,knee,ankle,3.733)
  }
}

export function silverback(parent,mat){
  const rig=joint(parent,'Silverback'),chest=joint(rig,'Spine'),b=new Sculpt(chest,mat,17891)
  b.loft('y',[[-1.828,.32,.194,0,-.26],[-.845,2.728,2.415,0,-.216],[1.196,3.281,2.651,0,-.28],
    [3.816,4.008,3.241,0,-.087],[5.872,5.214,3.62,0,.15],[6.853,5.155,3.191,0,.287],
    [7.796,3.468,2.919,0,.216],[8.878,1.626,1.84,0,.059],[9.277,.291,.123]],
  umber,1,45,4,4642,.862,(p,f,c,s,a)=>{
    p.z+=.118*sin(7*a+f*4)*sin(3.14*f)
    p.shade=1-.22*s
  })
  for(const side of [-1,1]){
    b.mass([side*2.061,5.188,2.364],[2.658,1.992,1.494],0x332e2d,0,[-.046,side*.199,side*.109],0,0,31)
    b.mass([side*4.501,6.476,.16],[2.653,2.636,2.927],guard,1,[0,0,-side*.22],3330,.71,28)
    b.mass([side*2.558,7.078,-.021],[2.612,1.922,2.233],umber,1,[0,0,-side*.402],1022,.782,24)
    b.mass([side*1.723,.423,-1.142],[2.119,2.075,1.971],coat,1,null,708,.617)
    b.tube([[side*.177,3.968,3.48],[side*.778,3.734,3.607],[side*1.925,3.509,3.479],[side*3.715,4.227,2.766]],
      [.053,.104,.121,.051],pad)
  }
  b.finish()
  const look=expression(chest,mat)
  const arms=[-1,1].map(s=>arm(rig,mat,s)),legs=[-1,1].map(s=>hindleg(rig,mat,s))
  const wrist=V()
  function update(t,pose){
    const {side,jump,reach,smash,crouch,run,phase,roar,lean,watch,flight=0,follow=0,recoil=0,wristLift=0}=pose
    const {both=0,spire=0,hunt=0,brace=0,reaction=0,wallSide=1}=pose
    const breath=sin(3.37*t),twist=jump*cos(PI*flight),tuck=jump*jump
    chest.position.set(-side*lean*2.19,6.131+.133*breath-2.759*crouch+.42*run*abs(cos(phase)),-1.269*crouch)
    chest.rotation.set(.324+.728*crouch-.286*jump+.108*sin(phase)*run-.387*twist,
      -side*(.18*reach+.241*lean+.41*twist)+.143*run*sin(phase),side*(.097*lean+.142*jump+.23*twist),'YXZ')
    chest.rotation.x-=.33*spire
    chest.rotation.y*=1-both
    chest.rotation.z+=spire*.11+both*.047*sin(3.7*t)
    // Lower a leading shoulder, twist away from the wall, then absorb
    // impact through the shoulder girdle. The opposite arm still drives.
    chest.rotation.x+=run*.211+brace*.154-reaction*.213
    chest.rotation.y-=wallSide*(brace*.295+reaction*.19)
    chest.rotation.z-=wallSide*(.13*brace-.067*reaction)
    chest.position.x+=wallSide*(brace*.77-reaction*.67)
    chest.position.z+=brace*.72-reaction*1.25
    chest.position.y-=brace*.38+reaction*.31
    look(t,-chest.rotation.x+watch+.066*sin(t*3.3),-(pose.gaze??side)*(.129-.073*lean+.771*follow)+hunt,roar)
    for(let j=0;j<2;j++){
      const s=j?1:-1,inside=s!==side,step=sin(phase+s*1.571)*run
      const lift=jump*(2.09+s*.591)+tuck*(inside?1.28:.16)+run*max(0,cos(phase+s*1.571))*2.54
      legs[j](chest,lift,step*3.18+s*.57+takeoffStep(inside,twist,tuck),spire)
      const load=(inside?1:-1)*jump
      wrist.set(s*(9.38+3.24*jump-2.63*load+2.82*twist),1.898+10.62*jump+6.17*load+3.34*max(0,step)-2.51*twist,
        4.951+.81*jump+1.3*load-step*5-(inside?9.43:-4.17)*twist)
      if(inside){
        wrist.x=lerp(wrist.x,s*6.326,reach)
        wrist.y=lerp(wrist.y,17.678-16.01*smash,reach)
        wrist.z=lerp(wrist.z,5.69+3.37*smash,reach)
        wrist.x+=side*6.5*recoil
        wrist.y+=1.73*recoil+wristLift
        wrist.z-=2.04*recoil
      }else{
        wrist.y+=jump*2.14+reach*3.54*(1-smash)
        wrist.z+=crouch*2.5
      }
      if(spire>0){
        wrist.x=lerp(wrist.x,inside?-9.14:8.02,spire)
        wrist.y=lerp(wrist.y,inside?12.83:2.61,spire)
        wrist.z=lerp(wrist.z,inside?5.29:4.26,spire)
      }
      if(both>0){
        wrist.x=lerp(wrist.x,s*(4.04+2.16*(1-smash)),both)
        wrist.y=lerp(wrist.y,17.65-15.982*smash,both)
        wrist.z=lerp(wrist.z,4.16+4.9*smash,both)
      }
      if(run){
        wrist.x=lerp(wrist.x,s*(5.45+.67*abs(step)),run)
        wrist.y=lerp(wrist.y,1.91+4.43*max(0,-step),run)
        wrist.z=lerp(wrist.z,4.36-step*5.47,run)
      }
      if(s===wallSide&&brace){
        wrist.x=lerp(wrist.x,s*4.27,brace)
        wrist.z=lerp(wrist.z,10.74-1.59*reaction,brace)
        wrist.y=lerp(wrist.y,9.29+.77*reaction,brace)
      }
      arms[j](chest,t,wrist,inside?-.353*reach*(1-smash):-.052,inside?smash:both*smash)
    }
  }
  return {rig,update,chest,hands:rig.children.filter(o=>o.name==='Knuckles')}
}
function takeoffStep(inside,twist,tuck){
  return inside?2.32*tuck+2.03*twist:-1.82*tuck-2.64*twist
}
