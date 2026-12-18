import * as T from 'three'
import {crush} from './race-crash.js'

// Per-surface PBR coefficients in one articulated draw call. Values are
// metalness, perceptual roughness, clearcoat and directional brushing.
const stock={
  nickel:[.94,.254,.035,.39],
  metal:[.94,.27,.015,.12],
  rubber:[0,.78,0,0],
  trim:[0,.46,.04,0],
  glass:[0,.078,0,0],
  lamp:[0,.213,.57,0],
  paint:[.21,.341,.84,.045]
}
export function coefficients(kind,hex,polish,lamp,wheel){
  if(kind!=='auto'&&stock[kind])return stock[kind]
  if(lamp!==0)return stock.lamp
  if(hex===0xadb5ba)return stock.nickel
  if(wheel&&(hex===0x191b1f||polish<.12))return stock.rubber
  const bright=Math.max(hex>>16,(hex>>8)&255,hex&255)
  if(bright<64)return [0,.677-.394*polish,.071*polish,0]
  if([0x485159,0x768493,0xbfcad0,0xa47344,0x84919c].includes(hex)||
      (bright>82&&polish>.62&&Math.abs((hex&255)-(hex>>16))<60)){
    return [.935,.51-.335*polish,0,.097]
  }
  return stock.paint
}
export function brushFrame(buffer,n){
  // A tangent in the local panel frame. Rotation at the door / wheel
  // joint transports both the tangent and the normal to their current pose.
  const t=Math.abs(n.z)<.93?0:1
  const d=t?n.x:n.z
  const x=t-n.x*d,y=-n.y*d,z=(1-t)-n.z*d
  const k=1/Math.max(.00001,Math.hypot(x,y,z))
  buffer.push(x*k,y*k,z*k,1)
}
const declarations=`
varying vec4 vFinish;
varying float vCab;
`
const lights=`
uniform float breakup;
uniform vec2 burn;
uniform vec4 control;
varying vec2 lacquer;
varying vec3 posCar,absoluteP;
float speckle(vec2 p){
  vec3 v=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
  v+=dot(v,v.yxz+33.33);
  return fract((v.x+v.y)*v.z);
}
`
const micro=`
  float area=length(fwidth(posCar));
  float fleck=speckle(floor((posCar.xy+posCar.z*vec2(.22,.08))*660.));
  float grain=mix(.5,fleck,1.-smoothstep(.0006,.004,area));
  float lay=speckle(vec2(floor((posCar.y+posCar.x*.36)*1780.),floor(posCar.z*.42)));
  roughnessFactor=clamp(vFinish.y+.062*(grain-.5)+
    (lay-.5)*.057*vFinish.w*(1.-smoothstep(.001,.006,area)),.066,.97);
`
const signal=`
  float lamp=lacquer.y;
  vec3 lampAlbedo=diffuseColor.rgb;
  if(lamp>0.)outgoingLight+=lampAlbedo*lamp;
  if(lamp<-.5)outgoingLight+=lampAlbedo*(.83+5.86*control.z);
  if(lamp<-1.5)outgoingLight=lampAlbedo*(.072+burn.x*(6.+1.9*sin(49.*burn.y)));
  if(lamp<-2.5)outgoingLight=lampAlbedo*(.105+3.18*smoothstep(.0,.21,control.w));
  if(breakup>0.){
    float edge=speckle(floor(posCar.xz*16.)+floor(posCar.y*19.)*37.)-breakup;
    if(edge<0.)discard;
    outgoingLight+=vec3(3.5,1.33,.12)*(1.-smoothstep(.0,.12,edge));
  }
`
export function bodyMaterial(glass,control,burn,state,articulation){
  const mat=new T.MeshPhysicalMaterial({
    side:T.DoubleSide,vertexColors:true,transparent:glass,depthWrite:!glass,
    metalness:1,roughness:1,clearcoat:glass?0:1,clearcoatRoughness:.187,
    anisotropy:glass?0:1,ior:glass?1.52:1.49,envMapIntensity:1.41
  })
  mat.forceSinglePass=true
  const env=mat.userData.bridgeLighting={
    otherProbe:{value:null},probeMix:{value:0},skyAccess:{value:1},
    fittings:{value:Array.from({length:9},()=>new T.Vector4(0,0,0,0))}
  }
  state.vapor??={value:0}
  mat.customProgramCacheKey=()=>glass?'lab-laminated':'lab-panels'
  mat.onBeforeCompile=s=>{
    Object.assign(s.uniforms,env,{
      control:{value:control},burn:{value:burn},travel:{value:state.struts},
      turns:{value:state.turns},breakup:state.vapor,crashAge:state.damage
    })
    s.vertexShader=articulation+crush+declarations+'attribute vec4 surfaceParams;\n'+s.vertexShader
      .replace('#include <beginnormal_vertex>',`
        vec3 objectNormal=articulated(normal);
        #ifdef USE_TANGENT
          vec3 objectTangent=articulated(tangent.xyz);
        #endif
      `)
      .replace('#include <begin_vertex>',`
        vec3 transformed=crushed(ride(articulated(position-joint.xyz)+joint.xyz));
        vFinish=surfaceParams;posCar=position;lacquer=finish;
        absoluteP=(modelMatrix*vec4(transformed,1.)).xyz;
        vec3 eyeLocal=(cameraPosition-modelMatrix[3].xyz)*mat3(modelMatrix);
        vec3 inside=1.-smoothstep(vec3(.71,1.27,.56),vec3(.97,1.5,.93),abs(eyeLocal));
        vCab=inside.x*inside.y*inside.z;
      `)
    // PMREMs come from two adjacent locations on this particular bridge.
    // Blend filtered radiance before the material BRDF, including diffuse IBL.
    const ibl=T.ShaderChunk.envmap_physical_pars_fragment
      .replace(/textureCubeUV\( envMap, ([^,]+), ([^)]+)\)/g,
        'mix(textureCubeUV(envMap, $1, $2),textureCubeUV(otherProbe, $1, $2),probeMix)')
    const model=T.ShaderChunk.lights_physical_fragment
      .replace('material.clearcoat = clearcoat;', 'material.clearcoat = clearcoat*vFinish.z;')
      .replace('vec2 anisotropyV = anisotropyVector;', 'vec2 anisotropyV = anisotropyVector*vFinish.w;')
    s.fragmentShader=lights+declarations+'uniform sampler2D otherProbe; uniform float probeMix, skyAccess; uniform vec4 fittings[9];\n'+s.fragmentShader
      .replace('#include <envmap_physical_pars_fragment>',ibl)
      .replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\n'+micro)
      .replace('#include <metalnessmap_fragment>','#include <metalnessmap_fragment>\nmetalnessFactor=vFinish.x;')
      .replace('#include <lights_physical_fragment>',model)
      .replace('#include <lights_fragment_end>',`
        #include <lights_fragment_end>
        // Evaluate the finite fluorescent strips only on the hero. Three
        // stations per side; actual luminaire centres come from race-span.
        if(skyAccess<.999){
          for(int i=0;i<9;++i){
            vec3 delta=fittings[i].xyz-absoluteP;
            float d2=max(1.,dot(delta,delta));
            if(d2<215.&&delta.y>0.&&fittings[i].w>.001){
              vec3 viewLine=mat3(viewMatrix)*vec3(1.,0.,0.);
              vec3 L=mat3(viewMatrix)*delta;
              // Closest point on the segment to the reflected eye ray.
              vec3 R=reflect(-geometryViewDir,geometryNormal);
              vec3 across=viewLine-R*dot(R,viewLine);
              float t=clamp(-dot(L,across)/max(.01,dot(across,across)),-1.56,1.56);
              IncidentLight neon;
              neon.visible=true;
              neon.direction=normalize(L+t*viewLine);
              neon.color=vec3(.676,.844,1.)*(fittings[i].w*delta.y*inversesqrt(d2)/d2)*(1.-smoothstep(96.,215.,d2));
              RE_Direct(neon,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);
            }
          }
        }
      `)
      .replace('#include <aomap_fragment>',`
        #include <aomap_fragment>
        float underbody=mix(.36,1.,smoothstep(.052,.54,posCar.y));
        reflectedLight.indirectDiffuse*=underbody*skyAccess;
        reflectedLight.indirectSpecular*=mix(.5,1.,underbody);
      `)
      .replace('#include <opaque_fragment>',(glass?`
        float grazing=pow(1.-saturate(abs(dot(normal,normalize(vViewPosition)))),4.);
        float density=mix(.27+.54*grazing,.043+.12*grazing,vCab);
        // Compensate for alpha blending of a thin reflective pane. Retain
        // the interior rather than paying for another transmission pass.
        diffuseColor.a=density;
        outgoingLight=(totalSpecular*mix(.91,.22,vCab))/max(.08,density)+totalDiffuse*.27;
      `:signal)+'\n#include <opaque_fragment>')
  }
  return mat
}
