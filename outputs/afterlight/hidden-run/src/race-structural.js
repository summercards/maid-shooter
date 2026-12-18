import * as T from 'three'
import {randomStream} from './gaussian.js'
import {blockBatch} from './race-stone.js'
import {fractureCloud} from './race-facade-dust.js'

// Each addition starts on an existing load-bearing terrace. The first side
// faces the road, local +z points towards the running rails. Position along
// the course is used for visibility only, never as the destruction trigger.
// station, side, elevation, setback, number of bays, floors, material family
const additions=[
  [4594,-1,9,15.8,8,8,1],[4654,-1,9,16.6,9,7,0],
  [4802,1,15,16.6,8,9,2],[4871,1,15,15.8,8,7,0],
  [4911,1,15,17.3,7,8,1],[5095,-1,0,15.3,9,8,2]
]
const metal=0x4c4644,concrete=0x94816b,rib=0x6c5d4f
const walls=[0x934932,0xc3a07e,0x5c727e]
const sx=3.54,sy=3.66,sz=3.57,depth=9
function build(scene,track,basis,setup){
  const [s,side,h,offset,n,floors,family]=setup
  const root=new T.Group(),shell=new T.Group()
  root.name='Roof run '+s
  scene.add(root)
  root.add(shell)
  const elevation=track.height(s)+h,mat=basis(s,side*offset,elevation,side)
  const inverse=mat.clone().invert()
  const random=randomStream(77113+s),cells=[],meshes=[]
  const batch=blockBatch(shell,(mesh,tags)=>{
    // A broken bay removes all its members from the active instance range.
    // Preserve exact matrices, surface codes and colours for a fresh race.
    const attrs=[mesh.instanceMatrix,mesh.instanceColor]
    if(mesh.geometry.attributes.style)attrs.push(mesh.geometry.attributes.style)
    meshes.push({mesh,tags,attrs,source:attrs.map(a=>a.array.slice())})
  })
  // Back wall carries the extra wing behind the older terrace, all the
  // way down to street level. The new floors never float above a setback.
  const pier=blockBatch(root)
  pier.set(mat)
  const extension=side>0?6.6:9.4
  pier.shell(0,-elevation*.5,-depth*sz+extension*.5,n*sx,elevation,extension,
    0x71635a,n,Math.round(elevation/3.33),family,random())
  pier.cube(0,-.41,-depth*sz+extension*.5,n*sx+.15,.82,extension+.14,rib)
  pier.finish()
  batch.set(mat)
  const col=walls[family],band=family===2?0x404443:concrete
  for(let i=0;i<n;i++)for(let k=0;k<depth;k++)for(let j=0;j<floors;j++){
    const x=(i+.5-n*.5)*sx,z=-(k+.5)*sz,y=j*sy
    const pos=new T.Vector3(x,y+sy*.5,z)
    const outer=!k||k===depth-1||!i||i===n-1
    const cell={pos,outer,i,j,k,col,broken:false,fracture:.91+.19*random()}
    batch.bind(cell)
    cells.push(cell)
    // Separate floor plates, drop beams, utility ducts and freestanding
    // piers. There is no opaque inner box behind the windows.
    batch.cube(x,y+sy-.123,z,sx,.241,sz,j===floors-1?0x776961:0x52463a)
    if(k%2===0){
      batch.cube(x,y+sy-.406,z-.84,sx,.347,.351,rib)
      if(i%2===0)batch.cube(x-.71,y+sy*.46,z-.84,.406,sy-.12,.41,band)
    }
    if(k>0&&k<depth-1&&random()<.27){
      batch.cube(x,y+sy-.446,z,.341,.364,sz,0x52555a)
      if(random()<.58)batch.lit(x+.614,y+sy-.462,z,.124,.061,2.137,0xffc585,1.96)
    }
    if(k>=depth-2&&random()<.48){
      batch.cube(x,y+1.605,z,sx,3.213,.156,random()<.5?0x473833:0x67503e)
      batch.cube(x+.51,y+.43,z-1,1.59,.862,.74,0x37302c)
    }
    if(!k||k===depth-1){
      const front=!k?0:-depth*sz
      batch.shell(x,y+sy*.5,front,sx,sy,.302,col,1,1,family,random())
      if(!k){
        batch.cube(x-sx*.483,y+sy*.5,.193,.213,sy,.306,band)
        batch.cube(x,y+.167,.183,sx,.31,.374,band)
        if(j===floors-1||family===1&&j%3===0){
          batch.cube(x,y+sy-.093,.21,sx,.315,.686,concrete)
          batch.cube(x,y+sy-.341,.116,sx,.166,.421,metal)
        }
      }
    }
    if(!i||i===n-1){
      const dir=i===0?-1:1,end=dir*n*sx*.5
      batch.shell(end,y+sy*.5,z,.302,sy,sz,col,1,1,family,random())
      batch.cube(end+dir*.191,y+.098,z,.381,.253,sz,band)
      if(family!==0)batch.cube(end+dir*.167,y+sy*.5,z+sz*.48,.292,sy,.179,band)
    }
  }
  batch.finish()
  function refresh(){
    for(const {mesh,tags,attrs,source} of meshes){
      let count=0
      for(let i=0;i<tags.length;i++){
        if(tags[i].broken)continue
        for(let k=0;k<attrs.length;k++){
          const dest=attrs[k].array,src=source[k],len=attrs[k].itemSize
          for(let q=0;q<len;q++)dest[count*len+q]=src[i*len+q]
        }
        count++
      }
      mesh.count=count
      for(const a of attrs)a.needsUpdate=true
    }
  }
  const fx=fractureCloud(root,mat,s,side,offset,h)
  const p=new T.Vector3(),prev=new T.Vector3(),v=new T.Vector3(),point=new T.Vector3()
  let broken=0
  function reset(){
    if(!broken)return
    broken=0
    for(const cell of cells)cell.broken=false
    refresh()
    fx.reset()
  }
  // Evaluate the swept ellipsoid against the load-bearing bays. Nearest
  // point on the segment in ellipsoid space handles slow and fast frames.
  function strike(a,b,scale,t){
    p.copy(b).applyMatrix4(inverse)
    prev.copy(a).applyMatrix4(inverse)
    const half=n*sx*.5+16*scale
    if(Math.min(p.x,prev.x)>half||Math.max(p.x,prev.x)<-half||
       Math.min(p.z,prev.z)>20*scale||Math.max(p.z,prev.z)<-depth*sz-20*scale||
       Math.min(p.y,prev.y)>floors*sy+26*scale||Math.max(p.y,prev.y)<-23*scale)return false
    const ax=1/(10.8*scale),ay=1/(21.5*scale),az=1/(16.6*scale)
    prev.y-=3.5*scale;p.y-=3.5*scale
    v.subVectors(p,prev)
    v.set(v.x*ax,v.y*ay,v.z*az)
    const inv=1/Math.max(.00001,v.lengthSq())
    const before=broken
    for(const cell of cells){
      if(cell.broken)continue
      point.subVectors(cell.pos,prev)
      point.set(point.x*ax,point.y*ay,point.z*az)
      const u=T.MathUtils.clamp(point.dot(v)*inv,0,1)
      if(point.addScaledVector(v,-u).lengthSq()>cell.fracture)continue
      cell.broken=true;broken++
      fx.shatter(cell,t)
    }
    if(broken===before)return false
    // An unsupported lintel or penthouse must follow a severed column.
    // Scanning upwards removes only the missing stack. The far core and
    // broken ends of the slabs are left standing for the drive past.
    for(let i=0;i<cells.length;i+=floors){
      let unsupported=false
      for(let j=i;j<i+floors;j++){
        const cell=cells[j]
        if(cell.broken)unsupported=true
        if(!unsupported||cell.broken)continue
        cell.broken=true;broken++
        fx.shatter(cell,t)
      }
    }
    refresh()
    return before===0
  }
  return {s,root,reset,strike,step:t=>fx.step(t,cells,floors,depth)}
}

export function roofRun(scene,track,basis){
  const sites=additions.map(setup=>build(scene,track,basis,setup))
  const last=new T.Vector3(),chest=new T.Vector3()
  let prior=false,time=0
  return (s,t,game)=>{
    if(game)game.facadeHit=0
    if(t<time||!t&&time)for(const site of sites)site.reset()
    time=t
    const ape=game?.gorilla
    const active=!!(t>0&&ape?.active&&Number.isFinite(ape.x+ape.y+ape.z))
    if(active){
      chest.copy(ape)
      // Never carve between disconnected poses on a respawn or seek.
      if(!prior||last.distanceToSquared(chest)>72**2)last.copy(chest)
    }
    for(const site of sites){
      site.root.visible=s>site.s-785&&s<site.s+219
      if(active&&site.strike(last,chest,(ape.scale??2.43)/2.43,t))game.facadeHit=site.s
      if(site.root.visible)site.step(t)
    }
    if(active)last.copy(chest)
    prior=active
  }
}
