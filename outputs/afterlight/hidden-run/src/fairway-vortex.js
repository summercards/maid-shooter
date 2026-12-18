import * as T from 'three'
import {node,put,tw,cos,sin,smooth} from './games-core.js'
import {randomStream,SplatBuilder} from './gaussian.js'

// The far end of the golf stadium is open to the eye of the hurricane.
// Distances down the funnel are shared by the cloud wall and the drifting banks.
export function hurricaneEye(root,z,radius,length){
  const rd=randomStream(491327),eye=node(root,0,0,z)
  const profile=d=>radius*(1-.855*Math.pow(d,.545))
  const ridge=(a,d)=>smooth(d,0,.06)*(1-smooth(d,.61,.86))*
    (1.05*sin(4*a+26*d)+.69*sin(9*a+52*d+.46*sin(3*a))+.32*sin(19*a+101*d))
  const geometry=new T.CylinderGeometry(1,1,1,244,134,true)
  const pos=geometry.attributes.position
  for(let i=0;i<pos.count;i++){
    const a=Math.atan2(pos.getZ(i),pos.getX(i)),d=(pos.getY(i)+.5)**1.56
    const r=profile(d)+ridge(a,d)
    pos.setXYZ(i,r*cos(a),r*sin(a),-length*d)
  }
  // Volumetric noise is generated once. Sampling in Cartesian space avoids a
  // discontinuity across the polar seam, even when the camera banks past it.
  const voxels=new Uint8Array(64**3)
  for(let i=0;i<voxels.length;i++)voxels[i]=rd()*256
  const volume=new T.Data3DTexture(voxels,64,64,64)
  volume.format=T.RedFormat
  volume.minFilter=volume.magFilter=T.LinearFilter
  volume.wrapS=volume.wrapT=volume.wrapR=T.RepeatWrapping
  volume.needsUpdate=true
  const time={value:0}
  const wall=new T.ShaderMaterial({
    uniforms:{time,volume:{value:volume},span:{value:length}},side:T.DoubleSide,
    vertexShader:`varying vec3 P;void main(){
      P=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(P,1.);
    }`,
    fragmentShader:`
    uniform highp sampler3D volume;
    uniform float time,span;
    varying vec3 P;
    float vapor(vec3 p){
      vec3 f=fract(p);
      return texture(volume,(floor(p)+f*f*(3.-2.*f)+.5)/64.).r;
    }
    float cumulus(vec3 p){
      return .49*vapor(p)+.24*vapor(p.yzx*2.07+17.)+
          .14*vapor(p.zxy*4.21-33.)+.085*vapor(p*8.37)+.045*vapor(p*16.61);
    }
    void main(){
      float d=-P.z/span;
      float angle=atan(P.y,P.x);
      float spin=angle+d*(5.14+1.35*d)-time*.172*d;
      vec3 uvw=vec3(cos(spin),sin(spin),d*2.5-time*.026);
      vec3 p=uvw*vec3(5.,5.,8.);
      float swell=cumulus(p*.68+time*.025);
      float spiral=sin(4.*spin+6.4*d+2.3*swell);
      vec3 shear=vec3(swell,spiral*.13,swell-.48);
      vec3 q=p*2.31+3.6*shear;
      float body=cumulus(q);
      float rim=cumulus(q+vec3(-.29,.21,.44));
      float detail=cumulus(p*12.3+shear*4.2+body*1.81);
      float vapour=.32*swell+.44*body+.24*detail+.072*spiral;
      float occlusion=smoothstep(.25,.71,vapour);
      float shade=clamp(.84+1.57*(body-rim)-.72*(.5-detail),.22,1.58);
      vec3 col=mix(vec3(.006,.012,.029),vec3(.32,.505,.681),occlusion*occlusion)*shade;
      col*=1.-.74*smoothstep(.29,.52,d);
      col+=vec3(.09,.22,.34)*exp(-abs(d-.602)*25.)*(.43+detail);
      col+=vec3(.018,.031,.046)*(1.-smoothstep(.15,.46,d));
      col+=vec3(.038,.069,.13)*smoothstep(.54,.68,d)*smoothstep(.48,.75,vapour);
      gl_FragColor=vec4(col,1.);
    }`
  })
  put(eye,geometry,wall)
  // Leave air between the racing hoop and the distant eye. Illuminate the
  // interior with the same cool light as the approaching storm chamber.
  const horizon=new SplatBuilder()
  for(let i=0;i<390;i++){
    const a=rd()*tw,d=rd()**.5*7.6,r=.56+rd()*2.23
    const light=(.04+.38*rd())*(.69+.31*sin(a+1.93*d))
    horizon.add(d*cos(a),d*sin(a),-length+rd()*8.7,r*1.46,r,r,[0,0,a+1.57],
      .36*light,.77*light,light*1.29,.136)
  }
  const fog=horizon.finish(eye)
  // Helical filaments lift off the wall. Their thickness increases between
  // the large eddies, leaving deep, dark grooves visible between cloud banks.
  const banks=[]
  for(let layer=0;layer<2;layer++){
    const group=node(eye),m=new SplatBuilder()
    for(let j=0;j<4;j++){
      for(let i=0;i<94;i++){
        const d=.007+.665*i/94,a=j*tw/4-6.22*d+.12*sin(32*d+3*j)+layer*.3
        const r=profile(d)+ridge(a,d)-.85-1.38*rd()
        const w=(.85+rd()*1.55)*(1-.54*d)
        for(let k=0;k<5;k++){
          const th=a+(rd()-.5)*.233
          const dist=r+1.2*(rd()-.5),s=w*(.33+rd()**2)
          const l=(.14+.47*rd())*(1-.81*smooth(d,.28,.49))*(1-.55*layer)
          m.add(cos(th)*dist,sin(th)*dist,-d*length+2.65*(rd()-.5),
            .86*s,1.7*s,s,[.19*cos(th),.19*sin(th),th],.59*l,.81*l,l*1.19,.057+rd()*.135)
        }
      }
    }
    banks.push({group,update:m.finish(group)})
  }
  return t=>{
    const elapsed=t-33.5
    time.value=elapsed
    fog(t)
    eye.rotation.z=elapsed*.215
    for(let i=0;i<banks.length;i++){
      banks[i].group.rotation.z=elapsed*(.044+i*.083)
      banks[i].update(t,1-.75*smooth(t,36.17,36.77))
    }
  }
}
