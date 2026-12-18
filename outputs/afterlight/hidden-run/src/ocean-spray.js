import * as T from 'three';
import {randomStream} from './gaussian.js';

// The splash field is attached to samples of the actual deforming water mesh.
// Every sample has four emitters. The GPU interpolates their moving positions
// *before* projection, so crest, downwash and impact don't jump between bins.
export function createSpindrift(scene,rows){
  const data=new Float32Array(rows*20);
  const anchors=new T.DataTexture(data,5,rows,T.RGBAFormat,T.FloatType);
  anchors.generateMipmaps=false;
  anchors.magFilter=anchors.minFilter=T.NearestFilter;
  const random=randomStream(912), seeds=[],offsets=[];
  const counts=[6650,6360,5510,6450];
  for(let layer=0;layer<4;layer++){
    for(let i=0;i<counts[layer];i++){
      const f=random(),a=random(),v=random(),b=random(),z=random();
      const small=layer===3;
      const size=small?.0024+.024*v**4:.029+(.237+.613*f*f)*v*v;
      const x=layer===0?(a-.51)*13-f*f*4.7:
        layer===1?(a-.42)*3.7+1.18*f:layer===2?(a-.52)*8.1+f*f*2:(a-.93)*11;
      const y=layer===0?f*f*6.84+b-1.12:
        layer===1?(b-.37)*4.36:layer===2?f*f*4.41:b*10.7;
      offsets.push(x,y,size,z*(rows-1));
      seeds.push(layer,random(),random(),random());
    }
  }
  // Fine droplets torn off the front edge of the crest travel farther than
  // the coarse downwash. Use the same moving anchor, with a separate age.
  for(let i=0;i<5450;i++){
    offsets.push((random()-.49)*2.8,(random()-.5)*1.4,.022+.32*random()**2,random()*(rows-1));
    seeds.push(5,random(),random(),random());
  }
  const base=seeds.length,riders=4,riderCount=280,history=44;
  for(let i=0;i<riders*riderCount;i++){
    offsets.push(0,0,0,0);seeds.push(4,random(),random(),random());
  }
  const geo=new T.InstancedBufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute([-1,-1,0,1,-1,0,1,1,0,-1,1,0],3));
  geo.setIndex([0,1,2,0,2,3]);
  geo.setAttribute('emitter',new T.InstancedBufferAttribute(new Float32Array(offsets),4));
  geo.setAttribute('flow',new T.InstancedBufferAttribute(new Float32Array(seeds),4));
  geo.instanceCount=seeds.length/4;
  const uniforms={anchors:{value:anchors},clock:{value:0},density:{value:1},pixel:{value:.001}};
  const material=new T.ShaderMaterial({
    transparent:true,depthWrite:false,uniforms,
    vertexShader:`
      uniform sampler2D anchors;
      uniform float clock,density,pixel;
      attribute vec4 emitter,flow;
      varying vec2 local;
      varying vec4 tint;
      void main(){
        int layer=int(flow.x),i=int(emitter.w);
        int source=layer==5?1:layer;
        vec4 anchor=mix(texelFetch(anchors,ivec2(source,i),0),
                        texelFetch(anchors,ivec2(source,i+1),0),fract(emitter.w));
        float age=fract(flow.y+clock*(.68+.47*flow.z));
        float mask=4.*age*(1.-age);
        // Quadratic fade-in/out makes the lifetime wrap C1 continuous.
        float alpha=mask*mask*anchor.w*density;
        float r=emitter.z;
        vec3 p=anchor.xyz+vec3(emitter.xy,0.);
        vec3 wind=vec3(-1.86,1.53,(flow.w-.5)*2.14);
        float stretch=1.2;
        if(layer==0){
          p+=age*wind*1.6;
          p.y+=.72*mask;
          alpha*=.36;
        }else if(layer==1){
          wind=vec3(1.39,-3.5*age,wind.z);
          p+=age*wind;
          stretch=1.57;alpha*=.235;
        }else if(layer==2){
          wind=vec3(-2.35,3.65-7.3*age,wind.z);
          p+=age*wind;p.y+=3.65*age*age;
          alpha*=.169;
        }else if(layer==3){
          wind=vec3(-1.36,2.87-9.8*age,wind.z);
          p+=age*wind;p.y+=4.9*age*age;
          stretch=2.15;alpha*=.149;
        }else if(layer==5){
          float life=age*1.29;
          wind=vec3(2.17+flow.w*1.9,1.36-9.81*life,wind.z*2.);
          p+=life*wind;
          p.y+=4.905*life*life;
          stretch=2.3+age*.85;
          alpha*=.237*smoothstep(1.,6.5,anchor.y);
        }else{
          wind=vec3(.13,.096,-1.);
          p+=age*wind;
          p.y+=.111*mask;
          stretch=3.18;alpha*=.23;
        }
        vec3 q=(modelViewMatrix*vec4(p,1.)).xyz;
        float d=-q.z;
        gl_Position=vec4(0.,0.,-2.,1.);
        // Cull the moved point, including a conservative three-sigma margin.
        if(d<=.064||alpha<.00008||abs(q.x)>d/projectionMatrix[0][0]+r*12.
              ||abs(q.y)>d/projectionMatrix[1][1]+r*12.)return;
        vec3 axis=mat3(modelViewMatrix)*normalize(wind);
        vec3 jx=projectionMatrix[0][0]/d*vec3(1.,0.,q.x/d);
        vec3 jy=projectionMatrix[1][1]/d*vec3(0.,1.,q.y/d);
        // Project an oriented 3D covariance r²(I + k vvᵀ) via J C Jᵀ.
        float k=stretch*stretch-1.,x=dot(jx,axis),y=dot(jy,axis);
        float a=r*r*(dot(jx,jx)+k*x*x)+pixel*pixel;
        float b=r*r*(dot(jx,jy)+k*x*y);
        float c=r*r*(dot(jy,jy)+k*y*y)+pixel*pixel;
        float m=.5*(a+c), l=length(vec2(.5*(a-c),b));
        vec2 e=abs(b)<1.e-11?(a>=c?vec2(1,0):vec2(0,1)):normalize(vec2(b,m+l-a));
        local=position.xy*3.;
        vec2 uv=e*sqrt(m+l)*local.x+vec2(-e.y,e.x)*sqrt(max(0.,m-l))*local.y;
        gl_Position=projectionMatrix*vec4(q,1.);
        gl_Position.xy+=uv*gl_Position.w;
        alpha*=smoothstep(.12,.85,d)*smoothstep(1.24,4.83,d/r);
        // Uniform albedo per layer makes blending independent of particle
        // order while occlusion still uses the opaque water's depth.
        tint=vec4(vec3(.97,1.132,1.31)*(layer==3?2.2:1.),alpha);
      }
    `,
    fragmentShader:`
      varying vec2 local;
      varying vec4 tint;
      void main(){
        float r=dot(local,local);if(r>9.) discard;
        gl_FragColor=vec4(tint.rgb,tint.a*(exp(-.5*r)-.011109));
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }
    `
  });
  const mesh=new T.Mesh(geo,material),screen=new T.Vector2();
  mesh.name='Wind-blown spindrift';
  mesh.frustumCulled=false;mesh.renderOrder=3;
  mesh.userData.prepareSplats=renderer=>{
    uniforms.pixel.value=.75/renderer.getDrawingBufferSize(screen).y;
  };
  scene.add(mesh);
  const profile=[.249,.464,.475,.515];
  return {
    anchor(i,pos,row,count,h,lift){
      for(let j=0;j<4;j++){
        const k=i*20+j*4;
        const ix=row+3*Math.round(profile[j]*count);
        data[k]=pos[ix];data[k+1]=j<2?pos[ix+1]:0;data[k+2]=pos[ix+2];
        data[k+3]=h*(j===2?1-T.MathUtils.smoothstep(lift,0,.53):1);
      }
    },
    wake(index,random,origin,coordinate,sample){
      // Advect each rider's previous path over the water at the current
      // time instead of rotating the whole wake with the surfboard.
      const points=geo.attributes.emitter.array;
      for(let n=0;n<riderCount;n++){
        const i=base+4*(index*riderCount+n);
        const f=random(),r=.012+random()*.095;
        points[i]=f*random()*.59;
        points[i+1]=f*random()*.91;
        points[i+2]=r;
        points[i+3]=index*history+f*(history-1);
      }
      return t=>{
        for(let j=0;j<history;j++){
          const a=j/(history-1),then=t-.101-a*.791;
          const s=coordinate+.025*Math.sin(4*(t-a*.396)+origin);
          const q=sample(s,origin+(then-52.5)*12,t);
          const k=(index*history+j)*20+16;
          data[k]=q[0]+.081;
          data[k+1]=q[1]+.079;
          data[k+2]=q[2];
          data[k+3]=1-T.MathUtils.smoothstep(a,.205,1.);
        }
      };
    },
    advance(t,w){
      mesh.visible=w>.0001;
      if(!mesh.visible)return;
      anchors.needsUpdate=true;
      uniforms.clock.value=t-52;
      uniforms.density.value=w;
    }
  };
}
