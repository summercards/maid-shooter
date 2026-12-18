import * as T from 'three'

const {sin,cos,PI,sqrt}=Math
const tire=0x161b20,trim=0x293037,chrome=0x929b9e,black=0x080c11,iron=0x48525b,white=0xdee3eb
const polish=(n=.63)=>[0,0,0,-n]
const paint=polish(.58),nickel=polish(1.12)

// Vehicle surfaces are lofted over transverse stations. Separate side strips keep
// the shoulder crease sharp while the continuous wheel opening follows the tire.
export function coachGeometry(name){
  if(name==='rubber'){
    const profile=[[.232,-.101],[.267,-.127],[.317,-.122],[.349,-.098],[.357,-.072],[.357,.077],[.35,.099],[.32,.121],[.261,.124],[.232,.1],[.232,-.101]]
    const g=new T.LatheGeometry(profile.map(a=>new T.Vector2(...a)),32)
    g.rotateZ(PI/2)
    return g
  }
  const p=[],id=[]
  const sheet=(A,B,reverse=false)=>{
    let offset=p.length/3
    for(let i=0;i<A.length;i++){
      p.push(...A[i],...B[i])
      const n=offset+i*2
      if(i)reverse?id.push(n-2,n,n-1,n-1,n,n+1):id.push(n-2,n-1,n,n-1,n+1,n)
    }
  }
  if(name==='coach'||name==='estate'){
    const stations=[-2.42,-2.397,-2.34,-2.21,-2.01]
    for(const w of [-1.51,1.51]){
      for(let i=0;i<=16;i++)stations.push(w-.416*cos(i*PI/16))
      if(w<0)stations.push(-.942,-.56,.25,.81)
    }
    stations.push(2.01,2.23,2.335,2.391,2.42)
    const contours=stations.map(z=>{
      const q=Math.abs(z),k=Math.abs(q-1.51),flare=k<.419?sqrt(.419**2-k*k):0
      const w=.958+.049*flare-.028*Math.max(0,q-1.44)-Math.max(0,q-2.32)*.86
      const bottom=flare?.322+flare:.219
      const lid=z<0?.969-.103*Math.max(0,-1.19-z):.965+.051*Math.max(0,z-1.51)
      return [[w-.069,bottom,z],[w-.021,bottom+.027,z],[w,.779+.035*flare,z],[w-.025,lid-.065,z],[w-.093,lid-.011,z],[w-.26,lid+.003,z],[0,lid+.017,z]]
    })
    for(const side of [-1,1]){
      const stripe=i=>contours.map(c=>[c[i][0]*side,c[i][1],c[i][2]])
      for(let i=0;i<6;i++)sheet(stripe(i),stripe(i+1),side<0)
      for(const k of [0,contours.length-1]){
        const edge=contours[k].map(([x,y,z])=>[x*side,y,z])
        sheet(edge,edge.map(([x,y,z])=>[0,y,z]),(k===0)!==(side>0))
      }
    }
  }else if(name==='glazing'||name==='rearCab'){
    const high=name==='rearCab'
    const rim=(y,w,f,b)=>[[w,y,f+.066],[w-.067,y,f],[.32,y,f-.041],[-.32,y,f-.041],[-w+.067,y,f],[-w,y,f+.066],[-w,y,b-.062],[-w+.072,y,b],[-.27,y,b+.03],[.27,y,b+.03],[w-.072,y,b],[w,y,b-.062],[w,y,f+.066]]
    const low=rim(.964,.854,-1.208,high?2.308:1.579)
    const mid=rim(1.191,.805,-.924,high?2.276:1.312)
    const top=rim(1.465,.703,-.447,high?2.188:.823)
    sheet(low,mid,true);sheet(mid,top,true)
  }else if(name==='scallop'){
    // Rolled lip arch, independent of the rubber beneath it.
    const arc=(r,x)=>Array.from({length:21},(_,i)=>[x,.327+r*sin(i*PI/20),r*cos(i*PI/20)])
    sheet(arc(.405,-.063),arc(.405,.029))
    sheet(arc(.405,.029),arc(.435,.029))
    sheet(arc(.435,.029),arc(.463,-.05))
  }else if(name==='profileRoof'){
    const stations=[[-.538,.52,1.427],[-.472,.69,1.467],[-.368,.717,1.5],[-.225,.726,1.509],[.572,.725,1.516],[.736,.719,1.5],[.821,.713,1.465],[.914,.617,1.421]]
    const rail=(x,h)=>stations.map(([z,w,y])=>[w*x,y+h,z])
    for(const s of [-1,1]){
      sheet(rail(1.022*s,-.046),rail(s,0),s<0)
      sheet(rail(s,0),rail(.832*s,.014),s<0)
      sheet(rail(.832*s,.014),rail(0,.029),s<0)
    }
  }else return null
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.Float32BufferAttribute(p,3))
  geo.setIndex(id);geo.computeVertexNormals()
  return geo
}

export function fleet(a,glass,blockers,lamps,rand){
  const {add,box,cyl,beam,sphere}=a
  const palette=[0x222f37,0x21313a,0x283b43,0x2b3438,0x393d3e,0x182e38]
  const paintLamp=(x,y,z,w,h,d,c,e)=>box(x,y,z,w,h,d,c,e)
  function car(x,z,col,kind){
    const van=kind===3,vintage=kind===2,wing=kind===1
    const y=7
    const X=(x0,y0,z0,w,h,l,c,gl=paint,ry=0,rx=0,rz=0)=>box(x+x0,y+y0,z+z0,w,h,l,c,0,ry,rx,rz,gl)
    const strut=(A,B,w,c,g=nickel)=>beam(x+A[0],y+A[1],z+A[2],x+B[0],y+B[1],z+B[2],w,c,0,g)
    const disk=(u,v,k,d,h,c,g=nickel)=>cyl(x+u,y+v,z+k,d,h,d,c,0,0,0,PI/2,g)
    const cap=vintage?0xddd7cf:col
    add('coach',x,y,z,1,1,1,col,0,0,0,0,paint)
    X(0,.287,0,1.511,.174,4.4,black,null)
    X(0,.967,.147,1.61,.043,2.67,trim,null)
    glass.add(van?'rearCab':'glazing',x,y,z,1,1,1,0x102333,-2,0,0,0,polish(.83))
    if(!van)add('profileRoof',x,y,z,1,1,1,cap,0,0,0,0,nickel)
    else {
      add('hull',x,y+1.6,z+.844,1.74,.397,3.282,col,0,0,0,0,nickel)
      X(0,1.678,2.319,1.942,.076,.239,trim)
      X(0,1.682,2.442,1.274,.029,.016,0xd83c28)
      for(let k=0;k<4;k++)X(0,1.813,.43+k*.476,1.432,.045,.062,trim)
    }
    X(0,1.433,.201,1.313,.034,1.078,trim,null)
    X(0,1.023,-.896,1.531,.144,.273,iron,null)
    X(0,1.322,-.489,.263,.076,.046,black)
    X(0,1.397,-.49,.031,.124,.031,black)
    add('ring',x-.39,y+1.119,z-.639,.327,.327,.445,trim,0,0,-.38)
    for(const s of [-1,1]){
      // Bucket seats, headrests, leather piping, defroster and a mirror stalk.
      X(.391*s,1.1,.226,.529,.393,.137,trim,null,0,.17)
      X(.391*s,1.326,.266,.304,.163,.115,black,null,0,.17)
      X(.391*s,1.07,.833,.563,.226,.197,iron,null,0,.241)
      for(const d of [-1,1])X(.391*s+.195*d,1.111,.177,.066,.303,.17,black)
      const B=van?2.309:1.574,U=van?2.21:.831
      for(const [f,t,k] of [[-1.183,-.454,.078],[.219,.222,.087],[B,U,vintage?.14:.107]]){
        strut([s*.838,.974,f],[s*.701,1.468,t],k,k===.087?trim:cap)
        strut([s*.872,.979,f],[s*.728,1.468,t],.017,chrome)
      }
      if(van){
        X(.861*s,1.201,1.235,.043,.508,1.968,col)
        X(.895*s,1.239,1.235,.023,.144,1.986,trim)
        X(.88*s,.626,2.394,.096,.582,.086,trim)
      }
      strut([s*.743,1.465,-.418],[s*.743,1.465,U],.032,chrome)
      strut([s*.869,.984,-1.173],[s*.869,.984,B],.036,chrome)
      strut([s*.871,.944,-1.211],[s*.871,.944,B],.04,trim)
      strut([s*.838,1.012,-.803],[s*.994,1.058,-.749],.06,trim)
      sphere(x+s*1.011,y+1.083,z-.773,.246,.125,.166,col,0,0,0,0,paint)
      sphere(x+s*1.021,y+1.085,z-.713,.204,.086,.031,chrome,0,0,0,0,nickel)
      X(.938*s,.328,0,.064,.088,2.193,trim)
      X(.962*s,.362,0,.033,.017,2.203,chrome)
      X(.956*s,.671,0,.027,.055,2.151,trim)
      X(.97*s,.655,0,.011,.014,2.151,chrome)
      for(const k of [-1.008,.176,.974]){
        strut([s*.951,.356,k],[s*.964,.763,k],.012,black,null)
        strut([s*.964,.763,k],[s*.883,.973,k],.012,black,null)
        if(k>0){
          X(.957*s,.838,k-.137,.034,.056,.173,black)
          X(.973*s,.851,k-.137,.033,.029,.147,chrome)
        }
      }
      strut([s*.633,.972,-1.199],[s*.641,.869,-2.301],.016,trim)
      strut([s*.608,.975,1.578],[s*.639,1.016,2.356],.013,trim)
      strut([s*.038,.999,-1.198],[s*.671,1.012,-1.153],.023,black)
      for(const w of [-1,1]){
        const p=w*1.51
        add('scallop',x+s*.967,y,z+p,1,1,1,col,0,s<0?PI:0,0,0,paint)
        add('rubber',x+s*.855,y+.36,z+p,1,1,1,tire,-2.34)
        disk(.914*s,.36,p,.474,.11,iron)
        disk(.974*s,.36,p,.438,.021,black,null)
        disk(.986*s,.36,p,.376,.018,iron)
        disk(1.012*s,.36,p,.128,.054,chrome)
        add('ring',x+s*.992,y+.36,z+p,.484,.484,.659,chrome,0,PI/2,0,0,nickel)
        X(1.001*s,.383,p+.145,.028,.179,.076,0x972522)
        for(let j=0;j<5;j++){
          const a=j*PI*.4+.16
          const pt=(r,t,b)=>[b*s,.36+sin(t)*r,p+cos(t)*r]
          strut(pt(.051,a,1.023),pt(.234,a+.197,.997),.038,chrome)
          strut(pt(.103,a+.061,1.018),pt(.232,a-.091,.997),.021,chrome)
          disk(1.041*s,.36+.045*sin(a),p+.045*cos(a),.024,.015,black)
        }
      }
      for(const n of [-1,1]){
        const p=n*2.413
        X(.674*s,.775,p,.499,.196,.04,trim)
        X(.674*s,.875,p,.469,.014,.048,chrome)
        if(vintage){
          for(let k=0;k<2;k++)cyl(x+s*(.56+.202*k),y+.773,z+p+n*.062,.163,.088,.163,n===1?0xd13329:0xc3e5f8,n===1?.91:1.6,0,PI/2)
        }else for(let k=0;k<6;k++){
          const c=n>0?k===5?0xff6e12:0xa90e22:k===5?0xffae49:0xcceeff
          paintLamp(x+s*(.497+.071*k),y+.776,z+p+n*.039,.059,.132,.029,c,n===1?.238:.93)
        }
        X(.667*s,.692,p+n*.034,.409,.037,.022,white)
      }
      X(.674*s,.437,2.406,.393,.096,.024,black)
      X(.672*s,.619,2.463,.364,.021,.019,white)
      for(let i=0;i<2;i++){
        const a=.559*s+.143*i*s
        cyl(x+a,y+.356,z+2.401,.135,.239,.135,chrome,0,0,PI/2,0,nickel)
        cyl(x+a,y+.356,z+2.525,.103,.009,.103,black,0,0,PI/2)
      }
      if(wing)X(.626*s,1.102,2.13,.051,.203,.188,trim)
    }
    for(let j=0;j<7;j++)X(0,.802+j*.028,2.431,.923,.016,.016,j%2?black:iron)
    for(let j=0;j<11;j++)strut([-.65,.996+j*.037,1.541-j*.055],[.65,.996+j*.037,1.541-j*.055],.005,trim,null)
    X(0,.711,-2.426,.867,.283,.037,black)
    for(let j=0;j<7;j++)X(0,.61+j*.036,-2.459,.837,.014,.021,j%2?trim:chrome)
    X(0,.392,-2.438,1.36,.147,.053,black)
    for(let j=-6;j<=6;j++)X(j*.098,.395,-2.466,.016,.143,.013,iron)
    X(0,.275,-2.381,1.82,.049,.307,trim)
    X(0,.562,2.414,1.772,.139,.126,vintage?chrome:trim,nickel)
    X(0,.59,2.489,1.673,.024,.021,chrome)
    X(0,.739,2.477,.444,.205,.038,black)
    if(kind===0||wing) {
      for(const s of [-1,1]){
        X(.129*s,.745,2.503,.027,.125,.016,white)
        X(.06*s,.745,2.503,.019,.12,.016,white)
        X(0,.745+.055*s,2.503,.13,.017,.016,white)
      }
      
    }else{
      X(0,.746,2.503,.387,.159,.016,white)
      for(let j=-3;j<=3;j++)X(j*.045,.746,2.519,.024,.092,.011,black)
    }
    if(wing){
      X(0,1.194,2.146,1.841,.052,.24,trim,nickel,0,.097)
      for(const s of [-1,1])X(s*.903,1.19,2.153,.021,.109,.328,col)
    }
    if(vintage)for(const s of [-1,1]){
      add('hull',x+s*.816,y+.876,z+1.926,.376,.467,1.063,col,0,0,0,0,nickel)
      strut([s*.954,.863,-1.72],[s*.98,.861,2.28],.035,chrome)
    }
    blockers.push([x,z,1.269,2.805])
  }
  for(let j=0;j<6;j++){
    for(let i=0;i<8;i++){
      if(i===4&&j<=2||i===3&&j===0)continue
      const x=(i-3.5)*3.61
      const k=j===4&&i===3?2:j===5&&i===2?3:rand()<.219?1:0
      const c=k===2?0x9c202c:k===3?0x5b0e14:palette[Math.floor(rand()*palette.length)]
      car(x,-42.7+j*8.97+rand()*.58+(k===3?-2.11:k===2?1.14:0),c,k)
    }
  }
}
