import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {V,TAU,add} from './studio.js';

// Loft an ordered series of elliptical, superelliptic or asymmetric stations.
// The section normal follows +Z. Re-orient the finished part as a unit.
export function loft(parent,m,stations,exp=.82,sides=24){
  const xyz=[],uv=[],idx=[],cap=(v)=>Math.sign(v)*Math.pow(Math.abs(v),exp);
  const row=sides+1;
  for(let i=0;i<stations.length;i++){
    const [z,rx,ry,x=0,y=0,belly=1]=stations[i];
    for(let j=0;j<=sides;j++){
      const a=j/sides*TAU,c=cap(Math.cos(a)),s=cap(Math.sin(a));
      xyz.push(x+rx*c,y+ry*s*(s<0?belly:1),z);uv.push(j/sides,i/(stations.length-1));
      if(i&&j){let k=i*row+j;idx.push(k-row-1,k-row,k,k,k-1,k-row-1);}
    }
  }
  for(let j=1;j<sides-1;j++){
    let k=(stations.length-1)*row;
    idx.push(0,j+1,j,k,k+j,k+j+1);
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(xyz,3));
  g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();
  const normal=g.getAttribute('normal');
  for(let i=0;i<stations.length;i++){
    const k=i*row,n=V().fromBufferAttribute(normal,k).add(V().fromBufferAttribute(normal,k+sides)).normalize();
    for(const j of [k,k+sides])normal.setXYZ(j,n.x,n.y,n.z);
  }
  return add(parent,g,m);
}
export function spar(parent,m,a,b,r1,r2=r1,n=9){
  const v=V(...a),p=V(...b),d=p.clone().sub(v);
  const part=add(parent,new T.CylinderGeometry(r2,r1,d.length(),n),m,...p.lerp(v,.5).toArray());
  part.quaternion.setFromUnitVectors(V(0,1,0),d.normalize());return part;
}
export function press(root){
  // Collapse only solid, static subassemblies. Moving joints are separate nodes.
  root.updateWorldMatrix(true,true);
  const local=root.matrixWorld.clone().invert(),bins=new Map();
  root.traverse(c=>{
    if(!c.isMesh)return;
    const tx=new T.Matrix4().multiplyMatrices(local,c.matrixWorld);
    const inst=new T.Matrix4(),count=c.isInstancedMesh?c.count:1;
    const material=c.instanceColor?c.material.clone():c.material;
    if(c.instanceColor)material.vertexColors=true;
    if(!bins.has(material))bins.set(material,[]);
    for(let i=0;i<count;i++){
      const g=c.geometry.index?c.geometry.toNonIndexed():c.geometry.clone();
      if(c.isInstancedMesh){c.getMatrixAt(i,inst);g.applyMatrix4(inst);}
      g.applyMatrix4(tx);
      for(const name of Object.keys(g.attributes))if(!['normal','position','uv'].includes(name))g.deleteAttribute(name);
      if(c.instanceColor){
        const rgb=new T.Color(),values=new Float32Array(g.attributes.position.count*3);
        c.getColorAt(i,rgb);
        for(let j=0;j<values.length;j+=3)rgb.toArray(values,j);
        g.setAttribute('color',new T.BufferAttribute(values,3));
      }
      bins.get(material).push(g);
    }
  });
  root.clear();
  for(const [m,parts] of bins){
    const geo=parts.length===1?parts[0]:mergeGeometries(parts);
    add(root,geo,m);
  }
  return root;
}
