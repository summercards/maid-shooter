import * as T from 'three'
import {mould,visor} from './race-metalwork.js'

// Model space in metres, +Y up and -Z towards the headlights. The stampings
// share one pair of curvature fields, never the individual strip normals.
const {sin,cos,PI,sqrt,exp,abs,max}=Math
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z)
const lerp=T.MathUtils.lerp,clamp=T.MathUtils.clamp
const sequence=(n,a=0,b=1)=>Array.from({length:n+1},(_,i)=>lerp(a,b,i/n))
const samples=(n,f)=>sequence(n).map(t=>f(t))
const square=x=>x*x,gauss=x=>exp(-x*x)
const black=0x11151a,vinyl=0x282c30,seal=0x16191c,zinc=0x737a84,glassColor=0x374556
const rail=1.277,topFront=-.255,topBack=.659
// The two faces approach to 4.8 mm after the 1.6 mm edge rolls.
const frontCut=-.824,rearCut=.774,land=.004
const floor=.192
const crown=z=>.8465+.046*z-.066*square(max(-z-.91,0))-.025*square(max(z-1.48,0))+
  .016*gauss((z+1.34)/.335)+.009*gauss((z-1.29)/.41)
const width=z=>.959+.019*gauss((z+1.31)/.485)+.027*gauss((z-1.35)/.515)-
  .069*square(max(abs(z)-2.015,0)/.224)
const belt=z=>.482+.029*z
const wall=(y,z)=>width(z)-.036*square((y-.493)/.438)-.013*square(max(.32-y,0)/.13)
const level=z=>crown(z)-.025
const deck=(x,z)=>crown(z)+.045-.038*square(x/.912)
const bonnet=z=>.634+.211*clamp((z+2.239)/(2.239+frontCut),0,1)
const sideEdge=z=>.845+.020*clamp((z-frontCut)/(rearCut-frontCut),0,1)
const tailEdge=z=>.865-.074*square((z-rearCut)/(2.239-rearCut))
const roofZ=x=>topFront-.054*(1-square(x/.677))
const roofY=(x,z)=>rail+.063-.036*square(x/.677)-.016*square((z-.202)/.485)
const windZ=u=>frontCut-.165*(1-u*u)
const delta=.0001

function point(p,n){return {p,n:n.normalize()}}
const sidePoint=(s,y,z)=>point(V(s*wall(y,z),y,z),V(s,
  (wall(y-delta,z)-wall(y+delta,z))/(2*delta),
  (wall(y,z-delta)-wall(y,z+delta))/(2*delta)))
const deckPoint=(x,z)=>point(V(x,deck(x,z),z),V(.076*x/(.912*.912),1,(crown(z-delta)-crown(z+delta))/(2*delta)))
function onSurface(f,u,v,orientation){
  const a=f(u+delta,v).sub(f(u-delta,v)),b=f(u,v+delta).sub(f(u,v-delta))
  return point(f(u,v),a.cross(b).multiplyScalar(orientation))
}

// One indexed grid per connected sheet. Winding follows the field normals,
// including mirrored panels, so the outside also casts a correct depth pass.
function sheet(d,color,rows,coat=.77){
  const g=new T.BufferGeometry(),pos=[],nor=[],tri=[],length=rows[0].length
  const a=V(),b=V()
  for(let j=0;j<rows.length;j++)for(let i=0;i<length;i++){
    const {p,n}=rows[j][i]
    pos.push(p.x,p.y,p.z);nor.push(n.x,n.y,n.z)
    if(!i||!j)continue
    const r=j*length+i
    a.subVectors(rows[j][i-1].p,p);b.subVectors(rows[j-1][i].p,p)
    if(a.cross(b).dot(n)>=0)tri.push(r,r-1,r-length,r-1,r-1-length,r-length)
    else tri.push(r,r-length,r-1,r-1,r-length,r-length-1)
  }
  g.setAttribute('position',new T.Float32BufferAttribute(pos,3))
  g.setAttribute('normal',new T.Float32BufferAttribute(nor,3))
  g.setIndex(tri)
  d.add(g,color,0,0,0,1,1,1,0,0,0,coat)
}

const contour=vertices=>vertices.map(({p})=>p.toArray())
// The roll returns exactly tangent to the face at t=0. A shadow reveal and
// the jamb are separate solids under the bright folded edge.
function hem(d,color,edge,out,rad=.0016,depth=.018){
  const dirs=edge.map(({n})=>out.clone().addScaledVector(n,-out.dot(n)).normalize())
  const rows=samples(3,u=>edge.map(({p,n},i)=>{
    const normal=n.clone().multiplyScalar(cos(u*PI/2)).addScaledVector(dirs[i],sin(u*PI/2))
    return point(p.clone().addScaledVector(n,-rad).addScaledVector(normal,rad),normal)
  }))
  rows.push(edge.map(({p,n},i)=>point(p.clone().addScaledVector(n,-depth).addScaledVector(dirs[i],rad),dirs[i])))
  sheet(d,color,rows,.63)
  return rows.at(-1)
}

// Smooth shoulder return. Its two endpoint slopes are the actual tangents
// of the adjoining wall and deck, not averages of adjacent triangles.
function shoulder(t,z){
  const y=level(z),w=wall(y,z)
  const a=V(w,y,z),b=V(wall(y+.0002,z),y+.0002,z).sub(a).multiplyScalar(121).add(a)
  const f=V(w-.057,deck(w-.057,z),z)
  const e=V(w-.0568,deck(w-.0568,z),z).sub(f).multiplyScalar(151).add(f)
  return a.multiplyScalar((1-t)**3).addScaledVector(b,3*(1-t)**2*t).addScaledVector(e,3*(1-t)*t*t).addScaledVector(f,t**3)
}
function flutedSide(s,z,bottom,edge){
  const y=level(z),w=wall(y,z)-.057
  const row=sequence(5,bottom,y).map(h=>sidePoint(s,h,z))
  for(const t of [.15,.34,.56,.79]){
    const q=onSurface(shoulder,t,z,1)
    q.p.x*=s;q.n.x*=s
    row.push(q)
  }
  for(const x of sequence(3,w,edge))row.push(deckPoint(s*x,z))
  return row
}

// The wheel opening is a concentric pressed edge with straight returns
// below axle height. Its outer ring shares points and normals with the wing.
function wheelMouth(d,color,s,axle,radius){
  const radius0=radius+.054
  const arc=(offset,bulge)=>{
    const r=radius0+offset
    const section=[[floor,axle-r],[radius,axle-r]]
    for(let i=1;i<=30;i++)section.push([radius+r*sin(i*PI/30),axle-r*cos(i*PI/30)])
    section.push([floor,axle+r])
    return section.map(([y,z])=>V(s*(wall(y,z)+bulge),y,z))
  }
  const sections=[arc(-.002,-.001),arc(.0005,.0043),arc(.0037,.0062),arc(.009,.0054),arc(.016,.001),arc(.018,0)]
  const rows=sections.map((line,j)=>line.map((p,i)=>{
    if(j===sections.length-1)return sidePoint(s,p.y,p.z)
    const d1=sections[j+1][i].clone().sub(sections[max(j-1,0)][i])
    const d2=line[Math.min(line.length-1,i+1)].clone().sub(line[max(0,i-1)])
    return point(p,d1.cross(d2).multiplyScalar(s))
  }))
  sheet(d,color,rows)
  d.surface('rubber')
  const edge=sections[0].map(v=>v.toArray()),recess=edge.map(([x,y,z])=>[x-s*.224,y,z])
  d.band(black,edge,recess,.053)
  // The formed tub shuts the gap above the tyre under a grazing view.
  // Keep the tub at the back of the wheel well, clear of steering and bump.
  const tub=recess.map(([,y,z])=>[s*.588,y,z])
  d.band(black,recess,tub,.048)
  const arcWall=tub.slice(1,-1)
  d.band(black,arcWall,arcWall.map(([x,y,z])=>[x,floor-.009,z]),.031)
  d.line(seal,edge,.005,.12)
  d.surface('nickel')
  return sections.at(-1).slice(1,-1)
}

function rocker(d,s,z0,z1){
  const rail=sequence(11,z0,z1).map(z=>[s*(wall(.208,z)-.006),.202,z])
  const lip=rail.map(([x,y,z])=>[x+s*.016,y+.013,z])
  const low=rail.map(([x,y,z])=>[x+s*.007,y-.027,z])
  d.surface('trim')
  d.band(vinyl,low,lip,.24)
  d.band(black,low,low.map(([x,y,z])=>[x-s*.22,y,z]),.14)
  d.surface('metal')
  d.tube(zinc,lip,.005,.57,0,13)
  d.surface('auto')
}

function strip(d,s,z0,z1){
  const span=sequence(max(3,Math.ceil((z1-z0)*9)),z0,z1)
  const point=(z,dist,lift)=>[s*(wall(belt(z)+dist,z)+lift),belt(z)+dist,z]
  let prev
  d.surface('rubber')
  for(const [distance,lift] of [[-.023,-.003],[-.018,.008],[-.014,.0108],[.013,.0108],[.019,.008],[.022,-.003]]){
    const next=span.map(z=>point(z,distance,lift))
    if(prev)d.band(distance===.013?vinyl:seal,prev,next,.15)
    prev=next
  }
  d.surface('auto')
}

function wing(d,color,s,z0,z1,axle,r){
  const fore=axle<0,limit=fore?bonnet:tailEdge
  d.surface('nickel')
  const lip=wheelMouth(d,color,s,axle,r)
  const left=lip[0].z,right=lip.at(-1).z
  const row=(z,bottom)=>flutedSide(s,z,bottom,limit(z))
  const skirts=z=>[sidePoint(s,floor,z),sidePoint(s,lerp(floor,r,.5),z),...row(z,r)]
  const back=sequence(fore?10:4,z0,left).map(skirts)
  const cut=lip.map(p=>row(p.z,p.y))
  const nose=sequence(fore?4:10,right,z1).map(skirts)
  // Above the arch tangent the skirt and crown share every boundary point.
  for(const panel of [back,cut,nose])sheet(d,color,panel)
  const whole=[...back.slice(0,-1),...cut,...nose.slice(1)]
  const doorEdge=fore?nose.at(-1):back[0]
  const shut=hem(d,color,doorEdge,V(0,0,fore?1:-1))
  hem(d,color,whole.map(row=>row.at(-1)),V(-s,0,0),.0015)
  const end=fore?back[0]:nose.at(-1)
  const flange=hem(d,color,end,V(0,0,fore?-1:1),.005,.032)
  d.surface('trim')
  d.band(black,contour(shut),shut.map(({p})=>[s*.801,p.y,p.z]),.11)
  d.band(black,contour(flange),flange.map(({p})=>[s*.558,p.y,p.z]),.11)
  d.band(black,back.map(row=>row[0].p.toArray()),back.map(row=>[s*.698,floor,row[0].p.z]),.12)
  d.band(black,nose.map(row=>row[0].p.toArray()),nose.map(row=>[s*.698,floor,row[0].p.z]),.12)
  d.surface('auto')
  strip(d,s,z0,left+.012)
  strip(d,s,right-.012,z1)
}

function apron(d,s,L){
  // A continuous rubber lower return around the front bumper. Vary the
  // actual section of the extruded lip at the wheel opening to tuck it in.
  const rows=sequence(14,-L-.007,-1.734).map(z=>{
    const t=clamp((z+L)/.505,0,1),base=wall(.244,z)
    const x=lerp(.926,base+.006,T.MathUtils.smoothstep(t,0,.224))
    const h=.254-.01*t
    return [[s*(x-.139),h-.063,z],[s*(x-.012),h-.063,z],[s*x,h-.057,z],
      [s*(x+.004),h-.049,z],[s*(x+.004),h-.008,z],[s*x,h,z],[s*(x-.043),h+.004,z]]
  })
  d.surface('trim')
  for(let i=1;i<rows[0].length;i++){
    d.band(vinyl,rows.map(row=>row[i-1]),rows.map(row=>row[i]),.25)
  }
  // Return both lower lips into the front valance and close the corner.
  const lower=rows[0].map(([x,y,z])=>[x,y,z])
  const f=lower.map(([x,y,z])=>[x-s*.051,y+.007,z-.015])
  d.band(vinyl,lower,f,.23)
  d.band(black,f,f.map(([x,y,z])=>[s*.774,y,z+.017]),.17)
  const side=sequence(14,-L,-1.731).map(z=>{
    const y=.211-.006*(z+L)
    const inset=lerp(.933,wall(.244,z)+.0105,T.MathUtils.smoothstep(z,-L,-L+.113))
    return [s*inset,y,z]
  })
  d.tube(black,side,.008,.28,0,16,6)
  d.surface('auto')
}

function bonnetAndTail(d,color,L){
  for(const front of [true,false]){
    const a=front?-L+.009:rearCut+land,b=front?frontCut-land:L-.008
    const panel=samples(front?18:14,t=>sequence(20,-1,1).map(u=>{
      // A swept cowl line follows the front glass. Both sides meet across
      // the centreline as a single polynomial surface with a common normal.
      const z=lerp(a,b+(front?-.165*(1-u*u):0),t)
      const width=(front?bonnet:tailEdge)(z)-.0078
      return deckPoint(u*width,z)
    }))
    d.surface('nickel')
    sheet(d,color,panel)
    for(const side of [-1,1]){
      const edge=panel.map(row=>side<0?row[0]:row.at(-1))
      const rim=hem(d,color,edge,V(side,0,0))
      d.surface('rubber')
      d.band(black,contour(rim),rim.map(({p})=>[p.x+side*.031,p.y,p.z]),.084)
      d.surface('nickel')
    }
    const frontEdge=hem(d,color,panel[0],V(0,0,-1),.002,.053)
    const rearEdge=hem(d,color,panel.at(-1),V(0,0,1),.002,.053)
    const rim=front?frontEdge:rearEdge
    d.surface('trim')
    d.band(black,contour(rim),rim.map(({p})=>[p.x,.426,p.z]),.11)
    d.surface('auto')
  }
}

function roof(d,paint,x0,x1){
  const shape=(x,t)=>{const z=lerp(roofZ(x),topBack,t);return V(x,roofY(x,z),z)}
  const skin=samples(8,t=>sequence(8,x0,x1).map(x=>onSurface(shape,x,t,-1)))
  d.surface('nickel')
  sheet(d,paint,skin)
  for(const s of [-1,1]){
    hem(d,paint,s===-1?skin[0]:skin.at(-1),V(0,0,s),.005,.033)
    hem(d,paint,skin.map(r=>s===-1?r[0]:r.at(-1)),V(s,0,0),.0035,.033)
  }
  d.surface('trim')
  sheet(d,vinyl,skin.map(r=>r.map(({p,n})=>point(p.clone().addScaledVector(n,-.032),n.clone().negate()))),.13)
  d.surface('auto')
}

function wind(u,t){
  const x=.845*u,X=.677*u,z=windZ(u),Z=roofZ(X)
  return V(lerp(x,X,t),lerp(deck(x,z)+.006,roofY(X,Z)-.018,t)+.017*4*t*(1-t),
    lerp(z,Z,t)-.006*4*t*(1-t))
}

function cabinRim(d){
  // Tapered rear bulkhead follows the B-post and stays inside the weather
  // seals. A flat rectangle here would stick out past the quarterlights.
  const top=sequence(14,-1,1).map(u=>[.675*u,roofY(.675*u,topBack)-.015,topBack])
  const lower=sequence(14,-1,1).map(u=>[.846*u,.889,.772])
  const back=top.map(([x,y,z])=>[x,y-.006,z+.084])
  const foot=lower.map(([x,y,z])=>[x,y,z+.088])
  d.surface('trim')
  d.band(black,top,lower,.21)
  d.band(vinyl,top,back,.33)
  d.band(black,back,foot,.2)
  d.band(black,lower,lower.map(([x,y,z])=>[x,.249,.771]),.18)
  for(const i of [0,14])d.quad(black,top[i],back[i],foot[i],lower[i],.28)
  d.tube(black,top,.015,.19)
  for(const s of [-1,1]){
    // Ribbed sill, striker, seal and footwell closeout are fixed to the
    // frame. They remain visible and in place with the door fully raised.
    const step=sequence(10,-.835,.785).map(z=>[.811*s,.254,z])
    d.band(black,step,step.map(([x,y,z])=>[s*.674,.252,z]),.21)
    d.band(vinyl,step,step.map(([x,y,z])=>[s*.935,.215,z]),.19)
    d.band(black,step,step.map(([x,y,z])=>[s*.799,.177,z]),.16)
    d.tube(black,step,.014,.12)
    for(let j=1;j<=4;j++)d.link(zinc,[s*(.811+j*.018),.256-j*.0055,-.644],
      [s*(.811+j*.018),.256-j*.0055,.604],.005,.42,.012)
    d.quad(black,[s*.801,.233,-.843],[s*.801,.231,-.563],[s*.801,.561,-.564],[s*.801,.803,-.843],.24)
    d.quad(black,[s*.811,.293,-.494],[s*.811,.811,-.494],[s*.811,.807,-.851],[s*.811,.233,-.845],.15)
    // A molded dashboard end panel and demister slots form the return
    // seen just before the camera passes the A-pillar.
    d.surface('auto')
    const end=[[.478,-.813],[.454,-.647],[.482,-.491],[.526,-.437],[.683,-.437],[.73,-.482],[.767,-.565],[.798,-.767]]
    const fold=k=>end.map(([y,z])=>[s*(.8132+.014*k),.625+(y-.625)*(1-.074*k),-.628+(z+.628)*(1-.039*k)])
    const cap=fold(1)
    d.band(vinyl,fold(0),cap,.17)
    d.band(0x252728,cap.slice(0,4),cap.slice(4).reverse(),.084)
    d.tube(black,cap,.004,.21,0,14)
    for(let i=0;i<5;i++){
      const y=.613+.017*i
      d.link(seal,[.829*s,y,-.677],[.829*s,y,-.546],.009,.18,.004)
      d.link(zinc,[.830*s,y+.004,-.678],[.830*s,y+.004,-.545],.002,.38)
    }
    for(const z of [-.584,-.699])d.link(zinc,[.828*s,.543,z],[.833*s,.543,z],.006,.63,0,0,10)
    d.surface('trim')
    d.link(black,[.799*s,.255,-.833],[.806*s,.822,-.833],.023,.29)
    d.link(black,[.799*s,.255,.758],[.814*s,.907,.758],.024,.26)
    d.link(zinc,[s*.813,.552,.756],[s*.814,.552,.719],.013,.63)
    d.link(zinc,[s*.813,.593,.756],[s*.814,.593,.719],.013,.63)
    d.link(zinc,[s*.814,.552,.719],[s*.814,.593,.719],.013,.63)
    d.link(seal,[s*.839,.902,.759],[s*.675,1.285,.661],.026,.17)
    d.link(black,[s*.845,.804,-.827],[s*.664,1.269,-.25],.036,.183)
    d.egg(seal,s*.846,.816,-.824,.048,.03,.049,.19)
  }
  d.surface('auto')
}

function windscreen(d,glass,paint){
  const patch=samples(8,t=>sequence(28,-1,1).map(u=>onSurface(wind,u,t,-1)))
  glass.surface('glass')
  sheet(glass,glassColor,patch,.95)
  glass.surface('auto')
  d.surface('rubber')
  d.tube(black,contour(patch.at(-1)),.024,.27,0,28)
  d.tube(seal,contour(patch[0]),.018,.26,0,28)
  for(const s of [-1,1]){
    const outside=samples(9,t=>wind(s,t).toArray())
    d.tube(black,outside,.033,.19,0,14,9)
    // Black ceramic frit and stainless cap sit on the same glass edge.
    d.band(black,samples(9,t=>wind(s*.935,t).add(V(0,.002,-.001)).toArray()),outside,.23)
    d.surface('nickel')
    d.tube(paint,outside.map(([x,y,z])=>[x+s*.009,y+.016,z-.012]),.025,.68,0,14,8)
    d.surface('rubber')
    const hub=wind(.82*s,.017),elbow=wind(.55*s,.112),blade=wind(.44*s,.125)
    const offset=V(0,.012,-.013)
    d.link(black,hub.toArray(),hub.clone().add(offset).toArray(),.018,.21)
    d.link(black,hub.clone().add(offset).toArray(),elbow.clone().add(offset).toArray(),.012,.16,.014)
    d.tube(seal,samples(8,t=>wind((.116+.68*t)*s,.126-.038*t).add(offset).toArray()),.008,.12,0,13)
    d.link(vinyl,elbow.toArray(),blade.add(offset).toArray(),.009,.23,.016)
  }
  d.surface('auto')
}

function windowPoint(s,u,v){
  const base=lerp(frontCut,rearCut,u),head=lerp(topFront,topBack,u)
  const w=sideEdge(base)
  return V(s*(lerp(w,.676,v)+.011*4*v*(1-v)),lerp(deck(w,base)+.009,roofY(.677,head)-.021,v),
    lerp(base,head,v)-.006*4*v*(1-v)*(1-u))
}

function quarter(d,s,paint){
  const a=windowPoint(s,1,1)
  const b=V(s*.824,deck(.824,1.524),1.524)
  const v=windowPoint(s,1,0)
  d.surface('nickel')
  const panel=(u,t)=>{
    const lower=lerp(v.z,b.z,u)
    const w=tailEdge(lower)
    const top=a.clone().lerp(b,u);top.y+=.021*4*u*(1-u)
    const along=V(s*w,deck(w,lower),lower).lerp(top,t)
    along.x+=s*.011*4*t*(1-t)
    return along
  }
  const rows=samples(5,t=>sequence(7,0,.977).map(u=>onSurface(panel,u,t,-s)))
  sheet(d,paint,rows)
  d.tube(paint,contour(rows.at(-1)),.025,.66,0,13)
  d.surface('trim')
  d.band(black,contour(rows.at(-1)),rows.at(-1).map(({p})=>[p.x-s*.071,p.y,p.z]),.21)
  const vent=(u,t)=>panel(u,t).add(V(s*.008,0,0)).toArray()
  d.band(black,samples(9,u=>vent(.068+.668*u,.09)),samples(9,u=>vent(.068+.668*u,.855)),.23)
  for(let i=0;i<7;i++){
    const u=.11+i*.091
    d.link(vinyl,vent(u,.143),vent(u+.028,.816),.024,.31,.039)
  }
  d.surface('auto')
}

function doorWindow(d,glass,s){
  const f=(u,t)=>windowPoint(s,u,t)
  const grid=samples(8,t=>samples(8,u=>onSurface(f,u,t,-s)))
  glass.surface('glass')
  sheet(glass,glassColor,grid,.89)
  glass.surface('auto')
  const rail=(curve,radius,depth=.002)=>d.tube(seal,samples(13,t=>{
    const v=curve(t)
    v.x+=s*depth
    return v.toArray()
  }),radius,.26,0,17)
  d.surface('rubber')
  rail(t=>f(t,1),.026)
  rail(t=>f(t,0),.022)
  rail(t=>f(1,t),.026)
  rail(t=>f(.13+.789*t,.263),.009)
  rail(t=>f(.13+.121*t,.256+.744*t),.011)
  rail(t=>f(.919+.008*t,.256+.744*t),.009)
  const border=samples(11,t=>f(.955,t).add(V(.003*s,0,0)).toArray())
  d.band(black,border,samples(11,t=>f(.996,t).toArray()),.18)
  d.surface('auto')
}

function door(d,s,color){
  const lo=frontCut+land,hi=rearCut-land
  const rows=sequence(14,lo,hi).map(z=>flutedSide(s,z,floor+.024,sideEdge(z)))
  d.surface('nickel')
  sheet(d,color,rows)
  const cap=hem(d,color,rows.map(row=>row.at(-1)),V(-s,0,0),.002,.037)
  const foot=hem(d,color,rows.map(row=>row[0]),V(0,-1,0),.003,.058)
  const edges=[]
  for(const sign of [-1,1])edges.push(hem(d,color,sign<0?rows[0]:rows.at(-1),V(0,0,sign),.0016,.031))
  // Folded inner shell, seal and upholstered door card remain attached to
  // the gullwing hinge. Opening the door exposes depth on all four edges.
  d.surface('trim')
  for(const rim of edges){
    const z=rim[0].p.z
    const jamb=rim.map(({p})=>[s*.829,p.y,z])
    d.band(vinyl,contour(rim),jamb,.23)
    d.tube(black,jamb,.011,.17,0,18)
  }
  d.band(black,contour(cap),cap.map(({p})=>[s*.828,p.y,p.z]),.2)
  d.band(black,contour(foot),foot.map(({p})=>[s*.813,p.y,p.z]),.19)
  d.band(black,cap.map(({p})=>[s*.828,p.y,p.z]),foot.map(({p})=>[s*.827,p.y,p.z]),.12)
  d.band(vinyl,cap.map(({p})=>[s*.816,p.y-.048,p.z]),foot.map(({p})=>[s*.816,p.y+.059,p.z]),.15)
  const grip=[[.824,.563,-.374],[.787,.558,-.31],[.788,.552,.13],[.812,.654,.278]]
  d.tube(vinyl,grip.map(([x,y,z])=>[s*x,y,z]),.033,.29,0,14)
  for(let i=0;i<3;i++)d.link(black,[s*.813,.293+i*.008,-.7],[s*.813,.338+i*.008,.68],.005,.18,.01)
  for(const t of [-.28,.224,.585])d.link(zinc,[s*.817,.337,t],[s*.806,.337,t],.011,.66)
  for(let i=0;i<4;i++)d.box(0xff7427,s*.89,.211,i*.389-.616,.033,.016,.092,0,0,0,.12,-3)
  d.surface('auto')
  strip(d,s,lo,hi)
  // Recessed handle with end caps. The moving handle is fastened through
  // the actual skin rather than hovering at a fixed world coordinate.
  const y=.651,z=.463,x=wall(y,z)
  d.surface('rubber')
  mould(d,black,s*x,y,z,.016,.067,.196,.007,.21)
  d.surface('metal')
  d.tube(zinc,[[x,.0,-.082],[x+.016,.012,-.065],[x+.015,.012,.065],[x,0,.082]]
    .map(([u,v,w])=>[s*u,y+v,z+w]),.007,.63,0,14)
  d.link(zinc,[s*x,y,.596],[s*(x+.012),y,.596],.017,.65,0,0,16)
  d.link(black,[s*(x+.011),y,.596],[s*(x+.014),y,.596],.009,.12)
  d.surface('auto')
}

export function stampings(d,glass,paint,L,axle,F,R){
  bonnetAndTail(d,paint,L)
  windscreen(d,glass,paint)
  roof(d,paint,-.213,.213)
  cabinRim(d)
  for(const s of [-1,1]){
    wing(d,paint,s,-L,frontCut-land,-axle,F)
    wing(d,paint,s,rearCut+land,L,axle,R)
    rocker(d,s,-axle+F+.054,axle-R-.054)
    apron(d,s,L)
    quarter(d,s,paint)
    d.box(black,s*.807,.627,.72,.111,.602,.096,.038,0,0,.12)
    for(const [y,z] of [[.418,-1.982],[.576,1.983]]){
      const x=wall(y,z)
      d.box(0x451c0d,s*(x+.005),y,z,.019,.058,.14,0,0,0,.19)
      d.box(z>0?0xa02416:0xe27613,s*(x+.016),y,z,.008,.035,.125,0,0,0,.42,.72)
    }
    if(s===-1){d.joint(-.212,rail+.016,.29,-1);glass.joint(-.212,rail+.016,.29,-1)}
    roof(d,paint,s<0?-.677:.224,s<0?-.224:.677)
    door(d,s,paint)
    doorWindow(d,glass,s)
    d.egg(seal,.864*s,.875,-.668,.035,.049,.072,.18)
    visor(d,paint,s,crown(-.591),true,false)
    if(s===-1){d.joint();glass.joint()}
  }
  d.surface('auto');glass.surface('auto')
}
