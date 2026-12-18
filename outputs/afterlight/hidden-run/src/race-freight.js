import * as T from 'three'
import {coach,shadows} from './race-coach.js'
import {SplatBuilder} from './gaussian.js'
import {frontAxles,rearAxles,kingpin} from './race-truck-motion.js'

const {sin,cos,PI,abs}=Math
const steel=0x65737c,chrome=0xb1bac2,alloy=0x929aa1,trim=0x222932,rubber=0x17191c,black=0x0a1016
const blue=0x30435b,stripe=0x283354,white=0xffefcb,amber=0xff9736,red=0xff2318
const sides=[-1,1],origin=[0,0,0],r=.68

// Bake closed longitudinal sections with a rolled perimeter, a lip and
// a recessed end. The metal plate and painted bevel use separate normals.
function extrusion(d,c,rows,coat=.62,light=0){
  const rings=rows.map(([x,y,z,w,h,fillet])=>{
    const f=Math.min(w*.495,h*.495,fillet),ring=[]
    for(let i=0;i<4;i++)for(let j=0;j<4;j++){
      const theta=(i+j/3)*PI/2
      ring.push([x,y+(i>1?-1:1)*(h*.5-f)+sin(theta)*f,z+(i===1||i===2?-1:1)*(w*.5-f)+cos(theta)*f])
    }
    ring.push(ring[0])
    return ring
  })
  for(let i=1;i<rings.length;i++)d.band(c,rings[i-1],rings[i],coat,light)
  for(const j of [0,rows.length-1])d.band(c,rings[j],rings[j].map(()=>rows[j].slice(0,3)),coat,light)
}
function body(d,c,x,y,z,l,h,w,f,coat=.53,light=0){
  const g=Math.min(f*.33,l*.21,h*.12,w*.12)
  extrusion(d,c,[[-l/2,g],[-l/2+g,0],[l/2-g,0],[l/2,g]].map(([a,k])=>[x+a,y,z,w-k*2,h-k*2,f-k]),coat,light)
}
function assembly(parent,x=0,y=0,z=0){
  const g=new T.Group();g.position.set(x,y,z);parent.add(g);return g
}
function disk(d,c,x,y,z,R,H,coat=.71,light=0){
  d.link(c,[x-H/2,y,z],[x+H/2,y,z],R,coat,0,light,24)
}
function tire(control,steered=0){
  const g=new T.Group(),d=coach(g,control,new T.Vector2())
  for(const sign of steered?[steered]:sides){
    const Z=u=>sign*u-steered*1.024
    const cap=(c,size,a,b,k=28,shine=.47)=>d.link(c,[0,0,Z(a)],[0,0,Z(b)],size,shine,0,0,k)
    cap(0x171b20,r-.008,.784,1.209,32,.045)
    d.hoop(rubber,0,0,Z(1.114),.576,.104,.061,0,'z',30)
    d.hoop(0x232325,0,0,Z(1.205),.546,.027,.098,0,'z',28)
    d.hoop(0x171b21,0,0,Z(1.206),.465,.033,.071,0,'z',24)
    for(let n=0;n<4;n++)cap(rubber,r,.808+n*.092,.878+n*.092,32,.055)
    for(let n=0;n<24;n++){
      const a=PI*n/12
      d.link(0x13161a,[.673*cos(a),.673*sin(a),Z(.868)],[.675*cos(a+.065),.675*sin(a+.065),Z(1.167)],.029,.038,.013)
    }
    d.hoop(steel,0,0,Z(1.2),.406,.037,.71,0,'z',28)
    d.hoop(chrome,0,0,Z(1.248),.391,.012,.88,0,'z',28)
    cap(steel,.384,1.183,1.243)
    cap(trim,.218,1.244,1.255)
    cap(alloy,.152,1.254,1.301,18,.83)
    cap(steel,.112,1.301,1.333,14,.75)
    for(let n=0;n<10;n++){
      const a=n*PI*.2
      const spot=(c,u,v,w,b)=>d.link(c,[u*cos(a),u*sin(a),Z(v)],[u*cos(a),u*sin(a),Z(v+w)],b,.58,0,0,8)
      spot(black,.295,1.243,.013,.052)
      spot(chrome,.19,1.252,.041,.019)
    }
  }
  d.finish()
  return g.children[0]
}
function undercarriage(d,front){
  const axles=front?frontAxles:rearAxles
  for(const x of axles){
    d.link(trim,[x,r,-1.01],[x,r,1.01],.14,.42)
    d.egg(trim,x,r,0,.3,.3,.34,.41)
    for(const side of sides){
      const z=side*.692
      d.link(black,[x-.27,r+.07,z],[x+.31,1.463,z],.084,.41)
      d.link(steel,[x-.31,r+.021,z],[x-.016,1.078,z],.096,.62)
      for(let j=0;j<3;j++)d.tube(steel,[[x-.694,1.16+j*.036,z],[x,1.058+j*.036,z],[x+.694,1.16+j*.036,z]],.024,.48,0,5,5)
      if(x===frontAxles[0])continue
      d.box(black,x,1.507,side*1.018,1.501,.128,.556)
      d.box(steel,x,1.56,side*1.295,1.48,.042,.048,0,0,0,.66)
      d.box(trim,x+.714,.943,side*1.019,.051,1.223,.524,-.02,0,.085,.26)
    }
  }
  for(const side of sides){
    const x=front?-8.69:8.655,w=front?6.34:6.298
    d.box(trim,x,1.669,side*.653,w,.403,.233)
    d.box(steel,x,1.835,side*.681,w,.066,.279,0,0,0,.69)
    d.box(trim,x,1.991,side*.806,w,.365,.197)
    for(let j=0;j<10;j++){
      const pos=x-w/2+.32+j*.623
      d.box(steel,pos,1.979,side*.911,.055,.332,.041)
      d.link(steel,[pos-.015,1.771,side*.899],[pos+.554,2.165,side*.899],.042,.61,.034)
    }
  }
}
function cab(d,paint){
  // Tapered long hood, cast grille, centre ornament and chromed bumper.
  extrusion(d,paint,[[-14.572,2.14,0,1.623,1.448,.094],[-14.45,2.164,0,1.717,1.536,.137],
    [-12.47,2.17,0,1.783,1.659,.146],[-11.75,2.181,0,1.987,1.68,.167]],.76)
  body(d,chrome,-14.574,2.021,0,.16,1.847,1.758,.12,.91)
  body(d,black,-14.671,2.006,0,.054,1.712,1.621,.088,.39)
  for(let j=0;j<29;j++){
    d.box(0x68757b,-14.708,1.214+j*.056,0,.037,.018,1.53,0,0,0,.69)
  }
  for(let i=-6;i<=6;i++)d.box(trim,-14.693,1.997,i*.117,.022,1.596,.019,0,0,0,.59)
  for(const s of sides){
    d.line(alloy,[[-14.737,2.51,s*.413],[-14.737,2.537,s*.167],[-14.737,2.387,s*.024]],.024,.91,.028)
    d.line(chrome,[[-14.737,2.512,s*.187],[-14.737,2.384,s*.197],[-14.737,2.286,0]],.023,.91,.028)
  }
  body(d,trim,-14.715,2.831,0,.082,.107,.417,.041,.68)
  d.egg(chrome,-14.781,2.82,0,.028,.041,.095,.94)
  body(d,stripe,-14.41,2.996,0,.245,.118,1.584,.047,.71)
  body(d,steel,-14.575,.847,0,.377,.663,2.711,.083,.82)
  for(const h of [.542,1.129])body(d,chrome,-14.657,h,0,.294,.062,2.738,.023,.87)
  for(let j=0;j<13;j++)disk(d,j%2?steel:trim,-14.773,.918,-1.2+j*.2,.023,.017)
  for(const side of sides){
    const z=side*1.071
    d.box(black,-14.767,.732,z,.021,.114,.411)
    body(d,paint,-14.122,1.443,z,1.165,.656,.631,.16,.72)
    body(d,chrome,-14.566,1.798,z,.377,.317,.61,.061,.87)
    body(d,black,-14.767,1.795,z,.065,.268,.558,.045,.37)
    for(const off of [-.127,.127]){
      body(d,white,-14.812,1.82,z+off,.049,.139,.201,.026,.71,6.23)
      d.box(amber,-14.827,1.706,z+off,.031,.047,.19,0,0,0,.6,1.31)
    }
    // Rolled wheel arch, sealed fender seam and side marker lights.
    const arc=(radius,depth)=>Array.from({length:25},(_,i)=>{
      const angle=-.24+i/24*(PI+.48)
      return [-12.38+radius*cos(angle),r+radius*sin(angle),side*depth]
    })
    const exterior=arc(1.078,1.383),inner=arc(.891,1.379)
    d.band(paint,arc(1.078,.783),exterior,.76)
    d.band(paint,exterior,inner,.74)
    d.band(trim,inner,arc(.89,.75),.12)
    d.tube(chrome,inner,.024,.87,0,22,5)
    for(let i=0;i<6;i++)d.box(red,-12.021,2.079+i*.135,side*.967,.086,.066,.062,0,0,0,.64,2.1)
    for(const h of [2.59,2.69]){
      d.link(0xd9bb79,[-14.359,h-.049,side*.856],[-11.846,h,side*.979],.025,.67,.028)
    }
    for(let i=0;i<5;i++)d.box(trim,-12.94+i*.15,2.23,side*.903,.054,.432,.049,0,0,.051,.4)
  }
  // The cab has inset window rubbers, a split shield and curved roof.
  body(d,paint,-10.288,2.151,0,3.229,1.217,2.373,.138,.72)
  body(d,paint,-9.211,3.471,0,1.583,2.43,2.441,.198,.71)
  body(d,0x162333,-10.811,3.425,0,1.497,1.388,2.166,.104,.95)
  body(d,paint,-10.171,4.182,0,2.954,.294,2.471,.134,.71)
  body(d,alloy,-11.541,4.071,0,.645,.084,2.523,.037,.76)
  for(const side of sides){
    const z=side*1.139
    const shield=[[ -11.798,2.792,.042*side],[-11.51,4,.042*side],[-11.51,4,z],[-11.798,2.792,z]]
    d.quad(0x293b47,...shield,.93)
    d.line(black,[...shield,shield[0]],.032,.36,.033)
    d.link(steel,[-11.76,2.738,z],[-11.475,4.098,z],.089,.79,.108)
    d.link(trim,[-11.816,2.922,side*.146],[-11.647,3.498,side*.562],.019,.46,.018)
    d.link(trim,[-11.721,3.263,side*.293],[-11.607,3.671,side*.775],.027,.36,.019)
    const window=[[-11.752,2.792,z],[-11.497,4,z],[-10.091,4,z],[-10.091,2.792,z]]
    d.quad(0x16283a,...window,.91)
    d.line(black,[...window,window[0]],.031,.38,.042)
    const flush=side*1.194
    d.line(trim,[[-11.624,2.702,flush],[-11.624,1.819,flush],[-11.523,1.738,flush],[-10.103,1.738,flush],[-10.014,1.83,flush],[-10.014,2.7,flush]],.016,.44,.017)
    d.box(alloy,-10.851,2.69,flush,1.667,.04,.041,0,0,0,.79)
    d.box(steel,-10.303,2.459,flush,.301,.118,.045,0,0,0,.74)
    d.box(black,-10.317,2.443,side*1.224,.169,.057,.023,0,0,0,.32)
    for(let n=0;n<8;n++){
      const x=-11.509+n*.185
      d.link(alloy,[x,1.81,flush],[x,1.81,side*1.219],.016,.65,0,0,6)
    }
    d.link(paint,[-10.126,2.59,z],[-10.126,4.196,z],.146,.68,.144)
    d.link(trim,[-11.538,3.734,z],[-11.426,3.64,side*1.482],.039,.48)
    d.link(trim,[-11.598,2.836,z],[-11.426,2.956,side*1.482],.04,.53)
    body(d,trim,-11.432,3.29,side*1.447,.157,.83,.278,.071,.42)
    body(d,alloy,-11.341,3.29,side*1.447,.047,.73,.218,.051,.92)
    d.box(black,-9.139,3.419,side*1.218,.953,.687,.049)
    for(let j=0;j<8;j++)d.box(steel,-9.138,3.17+j*.075,side*1.253,.859,.029,.041,0,0,0,.64)
    d.box(stripe,-9.295,2.577,side*1.223,1.162,.279,.037,0,0,-.81,.67)
    d.box(stripe,-9.645,2.595,side*1.231,1.102,.106,.032,0,0,-.87,.69)
    // Two vertical stacks with perforated shields, intake and saddle tanks.
    const stack=-8.39
    d.link(steel,[stack,1.768,z],[stack,4.944,z],.125,.74,0,0,14)
    d.link(chrome,[stack,2.332,z],[stack,4.021,z],.146,.87,0,0,14)
    d.link(black,[stack,4.916,z],[stack,4.956,z],.101,.19,0,0,13)
    d.hoop(alloy,stack,4.945,z,.115,.013,.84,0,'y',14)
    for(let k=0;k<9;k++)d.hoop(k%4===0?chrome:steel,stack,2.416+k*.187,z,.145,.018,.75,0,'y',14)
    d.link(steel,[-11.81,1.712,z],[-11.81,3.138,z],.182,.78,0,0,12)
    d.link(black,[-11.81,3.115,z],[-11.81,3.274,z],.173,.42)
    d.egg(chrome,-11.81,3.302,z,.201,.068,.201,.85)
    disk(d,alloy,-9.873,1.006,side*.968,.398,2.257,.79)
    for(const x of [-10.692,-9.31])d.hoop(trim,x,1.006,side*.968,.406,.037,.5,0,'x',20)
    for(let j=0;j<2;j++)d.box(steel,-10.431,.538+j*.83,side*1.221,1.735,.103,.425,0,0,0,.74)
    d.link(trim,[-11.431,.437,z],[-11.431,1.556,z],.047,.41)
    d.link(chrome,[-11.271,4.456,side*.825],[-10.427,4.456,side*.825],.065,.8)
    d.link(alloy,[-10.871,4.257,side*.825],[-10.871,4.456,side*.825],.037,.66)
    disk(d,chrome,-11.313,4.456,side*.825,.122,.116,.85)
    for(let i=0;i<2;i++){
      const z=side*(.41+i*.184)
      d.tube(i?0x443939:0x25232a,[[-8.43,3.185,z],[-8.216,3.058,z],[-8.083,2.364,z],[-7.614,2.213,z]],.035,.38,0,12,6)
    }
  }
  d.link(steel,[-11.802,2.745,0],[-11.52,4.01,0],.067,.77,.071)
  for(let j=-2;j<=2;j++){
    disk(d,steel,-11.642,4.314,j*.431,.105,.311,.69)
    disk(d,amber,-11.805,4.314,j*.431,.078,.088,.74,4.06)
  }
}

function cargo(d,index){
  // An open steel flatbed, with no obstruction in the clear span.
  body(d,trim,2.157,2.461,0,19.241,.238,2.555,.065,.44)
  for(let j=0;j<29;j++){
    const x=-7.32+j*.677
    d.box(0x493e36,x,2.317,0,.082,.154,2.477)
    d.box(steel,x,2.247,0,.171,.035,2.509,0,0,0,.62)
  }
  for(const side of sides){
    const z=side*1.246
    d.box(steel,2.157,2.42,z,19.263,.291,.072,0,0,0,.52)
    d.box(alloy,2.157,2.573,z,19.274,.036,.125,0,0,0,.66)
    d.box(trim,2.153,2.479,side*.683,19.212,.341,.132)
    d.box(steel,2.144,2.282,side*.683,19.201,.059,.172)
    for(let i=0;i<52;i++){
      const x=-7.319+i*.371
      d.box(i%2?0xe8dcc4:0x982019,x,2.429,side*1.289,.349,.094,.018,0,0,0,.48,.36)
      if(i%4===0){
        d.box(black,x,2.35,side*1.311,.164,.093,.043)
        d.box(x<4?amber:red,x,2.35,side*1.339,.133,.054,.027,0,0,0,.45,x<4?2.18:-1)
        d.box(0x463b33,x,2.651,z,.111,.179,.095)
      }
    }
    d.box(trim,8.72,1.819,side*.824,6.264,.67,.236)
    d.link(steel,[5.578,.988,side*1.093],[6.223,2.251,side*.917],.14,.57,.127)
    d.box(trim,5.546,1.368,side*.967,.109,1.837,.597)
    d.box(steel,11.693,1.432,side*.821,.139,1.341,.129)
    d.box(black,11.756,1.983,side*.916,.206,.289,.68)
    for(let j=0;j<3;j++)disk(d,j===2?amber:red,11.882,1.981,side*(.72+j*.196),.085,.078,.52,-1)
  }
  body(d,alloy,11.727,.871,0,.242,.233,2.483,.045,.6)
  for(let j=0;j<6;j++){
    const x=-7.019+j*3.636
    d.box(0x674631,x,2.634,0,.226,.123,2.377)
    for(const s of sides){
      d.box(0x8b6c46,x,2.783,1.103*s,.234,.271,.219,s*.46)
    }
  }
  for(let i=0;i<3;i++){
    const lo=-7.17+i*.048,hi=11.516-i*.069
    const h=i===2?4.295:3.275,z=i===2?0:i===0?.615:-.615
    const paint=(index?[0x394a4c,0x314748,0x465958]:[0x244349,0x37535b,0x264952])[i]
    const ring=(x,R)=>Array.from({length:29},(_,j)=>[x,h+R*sin(PI*j/14),z+R*cos(PI*j/14)])
    d.band(paint,ring(lo,.595),ring(hi,.595),.46)
    d.band(0x172123,ring(lo,.548),ring(hi,.548),.19)
    for(const x of [lo,hi]){
      d.band(0x98775f,ring(x,.548),ring(x,.595),.39)
      d.hoop(0x5b6667,x,h,z,.584,.013,.66,0,'x',28)
    }
    for(const x of [lo+.169,-2.744,3.913,8.143,hi-.22]){
      d.hoop(0x1b2728,x,h,z,.592,.017,.32,0,'x',28)
      d.hoop(0x445559,x+.017,h,z,.596,.006,.61,0,'x',28)
    }
    for(let k=0;k<8;k++){
      const x=lo+1.05+k*2.17
      d.link(0x495657,[x,h+.177,z+.566],[x+.641,h+.177,z+.566],.009,.47)
    }
  }
  // Tensioned straps hug all outside contact arcs of the three tubes.
  for(let k=0;k<6;k++){
    const x=-6.813+k*3.54
    const path=[]
    for(const s of sides){
      const segment=[[x,2.414,s*1.344],[x,2.703,s*1.272],[x,3.271,s*1.233]]
      for(let j=1;j<=4;j++)segment.push([x,3.275+.616*sin(j*.138),s*(.615+.616*cos(j*.138))])
      for(let j=0;j<=6;j++)segment.push([x,4.295+.619*sin(.552+j*(PI/2-.552)/6),s*.619*cos(.552+j*(PI/2-.552)/6)])
      if(s>0)segment.reverse()
      path.push(...(s>0?segment.slice(1):segment))
      d.box(0x38332b,x,2.679,s*1.291,.248,.293,.082)
      d.box(alloy,x,2.71,s*1.339,.132,.09,.051,0,0,0,.71)
    }
    d.band(k%2?0x372b22:0x29291f,path.map(([x,y,z])=>[x-.076,y,z]),path.map(([x,y,z])=>[x+.076,y,z]),.23)
    for(const l of [-.069,.069])d.line(0x826545,path.map(([x,y,z])=>[x+l,y,z]),.012,.46,.013)
  }
}
// Locally evaluated corrosion blooms, mill scale, streaks and brake dust.
// The noise coordinates stay in the metal's frame while the body pitches.
function weather(mesh,pipe){
  const material=mesh.material,base=material.onBeforeCompile,key=material.customProgramCacheKey()
  material.customProgramCacheKey=()=>key+(pipe?'-oxide':'-diesel')
  material.onBeforeCompile=s=>{
    base(s)
    s.fragmentShader=s.fragmentShader.replace('void main() {',`
      float rolled(vec2 uv){
        vec2 p=floor(uv),f=fract(uv);f=f*f*(3.-2.*f);
        return mix(mix(mineral(p),mineral(p+vec2(1.,0.)),f.x),
          mix(mineral(p+vec2(0.,1.)),mineral(p+1.),f.x),f.y);
      }
      void main() {`).replace('#include <opaque_fragment>',`
      if(lamp==0.){
        vec2 mill=vec2(posCar.x+.193*posCar.z,posCar.y+.726*posCar.z);
        float rough=.57*rolled(mill*1.84)+.31*rolled(mill*7.2)+.12*rolled(mill*37.);
        float runoff=rolled(mill*vec2(32.,2.4));
        float stain=1.-smoothstep(.12,.43,rough*.81+runoff*.19);
        float dirt=1.-smoothstep(.84,2.73,posCar.y+.65*rough-.27*runoff);
        float oxidation=${pipe?'smoothstep(2.55,2.8,posCar.y)':'0.'};
        outgoingLight*=mix(.74,1.22,rough)+oxidation*(rough-.55)*.48;
        outgoingLight=mix(outgoingLight,outgoingLight*.34+vec3(.062,.023,.013),stain*(.32+oxidation*.67));
        outgoingLight=mix(outgoingLight,vec3(.062,.05,.04),dirt*(.11+.16*runoff));
      }
      #include <opaque_fragment>`)
  }
}
export function makeFreight(index=0){
  const root=new T.Group(),pin=assembly(root),control=new T.Vector4(),burn=new T.Vector2()
  root.name='Articulated pipe hauler'
  const wheel=tire(control)
  const toggles=[]
  for(const front of [true,false]){
    const bodyRoot=assembly(pin),frame=assembly(bodyRoot,-kingpin),wheels=[]
    const pivotX=front?-10.87:1.89
    const sprung=assembly(frame,pivotX,1.62),paint=assembly(sprung,-pivotX,-1.62)
    const shell=coach(paint,control,burn),lower=coach(frame,control,burn)
    undercarriage(lower,front)
    lower.finish()
    if(front)cab(shell,index?0x564436:blue)
    else cargo(shell,index)
    shell.finish()
    weather(paint.children[0],!front)
    const patches=[]
    for(const x of front?frontAxles:rearAxles){
      if(front&&x===frontAxles[0]){
        // Keep each knuckle on its own kingpin while steering. Rotating
        // both tyres around the centre of the truck displaces the patches.
        for(const side of sides){
          const m=tire(control,side)
          m.position.set(x,r,side*1.024)
          frame.add(m);wheels.push(m)
        }
      }else{
        const m=wheel.clone()
        m.position.set(x,r,0)
        frame.add(m);wheels.push(m)
      }
      for(const s of sides)patches.push([x,s*1.015,.605,.36])
    }
    patches.push([front?-10.05:8.78,0,front?5.1:3.93,1.39])
    if(!front)patches.push([0,0,10.22,1.79])
    shadows(frame,patches)
    const glint=new SplatBuilder()
    for(const side of sides){
      if(front){
        glint.add(-14.88,1.826,side*1.071,.71,.164,.313,origin,3.92,3.76,3.47,.71)
        glint.add(-14.92,1.826,side*1.071,.342,.034,1.246,origin,1.38,1.82,2.41,.58)
        glint.add(-16.48,1.518,side*1.071,1.53,.323,.349,[0,0,.166],1.2,1.21,1.03,.089)
        glint.add(-18.15,.102,side*1.071,2.41,.092,.753,origin,.852,.841,.727,.28)
      }else{
        for(const x of [5.711,8.73,11.562])glint.add(x,2.37,side*1.358,.481,.127,.174,origin,2.83,.091,.024,.46)
        glint.add(11.987,1.971,side*.919,.352,.197,.378,origin,3.19,.213,.025,.39)
        glint.add(11.81,.115,side*1.193,.566,.08,.319,origin,1.061,.063,.016,.273)
      }
    }
    const light=glint.finish(paint)
    toggles.push(a=>{
      bodyRoot.rotation.y=front?a.yaw:a.trailer
      sprung.rotation.z=front?a.dive:a.tDive
      sprung.rotation.x=front?a.roll:a.tRoll
      sprung.position.y=1.62+(front?.026:.017)*Math.min(1,a.v*.42)*sin(a.spin*2.12+index)
      for(const [i,m] of wheels.entries()){
        const rack=front&&i<2?Math.atan2(Math.tan(a.steer),1-m.position.z*Math.tan(a.steer)/5.52):0
        m.rotation.set(0,rack,(front?a.spin:a.trailerSpin)/r,'YXZ')
      }
      light(a.time,front?1:.21+.79*control.z)
    })
  }
  root.userData.drive=a=>{
    pin.position.set(a.X,0,a.Z)
    control.z=a.v<.14?1:a.demand
    for(const update of toggles)update(a)
  }
  return root
}


