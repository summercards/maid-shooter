import * as T from 'three';

export function randomStream(seed) {
  return () => ((seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296);
}

// A splat is stored in world space as [mean, opacity], linear radiance, and
// the six unique entries of R diag(sigma^2) R^T. No captured point cloud.
export class SplatBuilder {
  constructor(){ this.data = []; }
  add(x,y,z,sx,sy,sz,rot,r,g,b,a){
    const e = new T.Matrix4().makeRotationFromEuler(new T.Euler(...rot)).elements;
    const cov = (i,j) => sx*sx*e[i]*e[j]+sy*sy*e[i+4]*e[j+4]+sz*sz*e[i+8]*e[j+8];
    this.data.push(x,y,z,a, r,g,b, cov(0,0),cov(0,1),cov(0,2),cov(1,1),cov(1,2),cov(2,2));
  }
  finish(scene, steam=false) {
    const source = new Float32Array(this.data), n = source.length/13;
    this.data = null;
    const geo = new T.InstancedBufferGeometry();
    geo.setAttribute('position', new T.Float32BufferAttribute([-1,-1,0,1,-1,0,1,1,0,-1,1,0],3));
    geo.setIndex([0,1,2,0,2,3]);
    const buffer = new T.InstancedInterleavedBuffer(new Float32Array(source.length),13);
    buffer.setUsage(T.DynamicDrawUsage);
    for (const [name,count,start] of [['meanAlpha',4,0],['rgb',3,4],['covA',3,7],['covB',3,10]])
      geo.setAttribute(name,new T.InterleavedBufferAttribute(buffer,count,start));
    const mat = new T.ShaderMaterial({
      uniforms:{clock:{value:0},visibility:{value:1},pixel:{value:0.001}},
      transparent:true,depthWrite:false,side:T.FrontSide,
      defines: steam ? {STEAM:1} : {},
      vertexShader:`
        attribute vec4 meanAlpha;
        attribute vec3 rgb,covA,covB;
        uniform float clock,visibility,pixel;
        varying vec2 vQ;
        varying vec4 vColor;
        void main(){
          vec3 p=meanAlpha.xyz;
          float alpha=meanAlpha.w*visibility;
          #ifdef STEAM
            if (p.y>7. && p.y<9. && abs(p.z)<26.) {
              float k=fract(.18*clock + p.y*.3);
              p.x += k*(sin(2.*k+clock*.9+p.z)*.46 + sin(p.y+p.x)*.21);
              p.y = 7.12+2.22*k;
              alpha*=smoothstep(0.,.1,k)*(1.-smoothstep(.36,1.,k));
            }
          #endif
          vec3 q=(modelViewMatrix*vec4(p,1.)).xyz;
          float d=max(.001,-q.z);
          mat3 C=mat3(covA,vec3(covA.y,covB.xy),vec3(covA.z,covB.yz));
          mat3 R=mat3(modelViewMatrix);
          mat3 S=R*C*transpose(R);
          // First order projected covariance J S J^T of perspective projection.
          vec3 jx=projectionMatrix[0][0]/d*vec3(1.,0.,clamp(q.x/d,-1.35/projectionMatrix[0][0],1.35/projectionMatrix[0][0]));
          vec3 jy=projectionMatrix[1][1]/d*vec3(0.,1.,clamp(q.y/d,-1.35/projectionMatrix[1][1],1.35/projectionMatrix[1][1]));
          float a=dot(jx,S*jx)+pixel*pixel, b=dot(jx,S*jy), c=dot(jy,S*jy)+pixel*pixel;
          float m=.5*(a+c), radius=length(vec2(.5*(a-c),b));
          vec2 axis=abs(b)<1.e-11 ? (a>=c?vec2(1,0):vec2(0,1)) : normalize(vec2(b,m+radius-a));
          vQ=position.xy*3.;
          vec2 uv=axis*sqrt(m+radius)*vQ.x+vec2(-axis.y,axis.x)*sqrt(max(0.,m-radius))*vQ.y;
          gl_Position=projectionMatrix*vec4(q,1.);
          gl_Position.xy+=uv*gl_Position.w;
          vColor=vec4(rgb,alpha*smoothstep(.03,.45,d)*smoothstep(.32,2.25,d/sqrt(max(.00001,S[2][2]))));
          if(q.z>-.03)gl_Position=vec4(0.,0.,-2.,1.);
        }`,
      fragmentShader:`
        varying vec2 vQ;
        varying vec4 vColor;
        void main(){
          float r=dot(vQ,vQ); if(r>9.) discard;
          gl_FragColor=vec4(vColor.rgb,vColor.a*(exp(-.5*r)-.011109));
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`
    });
    const mesh = new T.Mesh(geo,mat);
    mesh.frustumCulled=false;
    mesh.renderOrder=3;
    scene.add(mesh);
    // Stable far-to-near bucket sort. Cull centers conservatively using 3 sigma.
    const buckets=new Int32Array(4096),indices=new Int32Array(n),depths=new Float32Array(n);
    const screen = new T.Vector2();
    const modelView=new T.Matrix4();
    mesh.userData.prepareSplats=(renderer,cam)=>{
      renderer.getDrawingBufferSize(screen);
      mat.uniforms.pixel.value=.75/screen.y;
      const el=modelView.multiplyMatrices(cam.matrixWorldInverse,mesh.matrixWorld).elements;
      let max=0;
      const tx=1/cam.projectionMatrix.elements[0],ty=1/cam.projectionMatrix.elements[5];
      for(let i=0,o=0;i<n;i++,o+=13){
        const x=source[o],y=source[o+1],z=source[o+2];
        const depth=-(el[2]*x+el[6]*y+el[10]*z+el[14]);
        const r=3.1*Math.sqrt(source[o+7]+source[o+10]+source[o+12])+(steam?4:0);
        if(depth<.01 || Math.abs(el[0]*x+el[4]*y+el[8]*z+el[12])>depth*tx+r*(tx+1)
          || Math.abs(el[1]*x+el[5]*y+el[9]*z+el[13])>depth*ty+r*(ty+1)) {depths[i]=-1;continue;}
        depths[i]=depth; max=Math.max(max,depth);
      }
      buckets.fill(0);
      const mul=4094.99/Math.max(.001,max);
      for(let i=0;i<n;i++)if(depths[i]>0){
        const k=depths[i]*mul|0;
        indices[i]=buckets[k]; buckets[k]=i+1;
      }
      let dst=0;
      for(let k=4095;k>=0;k--)for(let j=buckets[k]-1;j>=0;j=indices[j]-1){
        for(let l=0;l<13;l++) buffer.array[dst++]=source[j*13+l];
      }
      geo.instanceCount=dst/13;
      buffer.needsUpdate=true;
    };
    return (time,visibility=1)=>{
      mat.uniforms.clock.value=time; mat.uniforms.visibility.value=visibility;
      mesh.visible=visibility>.0001;
    };
  }
}

export function cityHaze(scene){
  const bank=new SplatBuilder(),ran=randomStream(43165),signed=()=>ran()*2-1;
  for(let j=0;j<62;j++){
    const x=signed()*430,y=11+ran()*33,z=-470-ran()*1330,w=14+ran()*63;
    for(let i=0;i<56;i++){
      const s=w*(.085+.38*ran()**2),k=.66+ran()*.45;
      bank.add(x+w*signed(),y+.3*w*signed(),z+w*signed(),s*1.56,s*.46,s,[0,signed(),.25*signed()],k*.26,k*.4,k*.47,.047);
    }
  }
  for(let j=0;j<22;j++){
    const x=signed()*14,z=signed()*20;
    for(let i=0;i<60;i++){
      const r=.11+ran()**2*.41,k=.52+ran()*.48;
      bank.add(x+signed()*.84,7.3+ran()*1.47,z+signed()*1.12,r,r*1.4,r*.77,[signed(),signed(),signed()],.31*k,.42*k,.54*k,.023);
    }
  }
  return bank.finish(scene,true);
}
