import * as T from 'three';
import {sample as lab,neutral} from './sample.js'
import {mirrorPass} from './bridge-reflections.js'
import {passage} from './transitions.js';

// HDR downsample pyramid, separable tent reconstruction and a final film pass.
export function createLens(renderer){
  const hdr=renderer.extensions.has('EXT_color_buffer_float');
  const target=(depthBuffer=false)=>new T.WebGLRenderTarget(1,1,{
    type:hdr?T.HalfFloatType:T.UnsignedByteType,depthBuffer,stencilBuffer:false
  });
  const sceneTex=target(true),small=Array.from({length:5},()=>target()),up=small.slice(1).map(()=>target());
  const camera=new T.OrthographicCamera(-1,1,1,-1,0,1),screen=new T.Scene();
  const triangle=new T.BufferGeometry();
  triangle.setAttribute('position',new T.Float32BufferAttribute([-1,-1,0,3,-1,0,-1,3,0],3));
  triangle.setAttribute('uv',new T.Float32BufferAttribute([0,0,2,0,0,2],2));
  const quad=new T.Mesh(triangle);
  const wet=lab?target():null;
  const enableMirror=lab&&!new URLSearchParams(location.search).has('noWet')
  const depth=new T.DepthTexture(1,1,T.UnsignedIntType);
  sceneTex.depthTexture=depth;
  const other=target(true),combined=target();
  other.depthTexture=new T.DepthTexture(1,1,T.UnsignedIntType);
  const view=new T.Matrix4(),history=new Map(),eye=new T.Vector3();
  quad.frustumCulled=false;screen.add(quad);
  const uniforms={
    ambient:{value:new T.Vector4()},dusk:{value:0},wideGlass:{value:0},distanceFocus:{value:new T.Vector2()},lightNDC:{value:new T.Vector3()},
    follow:{value:0},toChassis:{value:new T.Matrix4()},fromChassis:{value:new T.Matrix4()},
    rays:{value:new T.Matrix4()},gate:{value:new T.Vector3()},
    axis:{value:new T.Vector2()},otherDepth:{value:other.depthTexture},planes:{value:new T.Vector4()},
    phase:{value:0},kind:{value:-1},otherMatrix:{value:new T.Matrix4()},otherShutter:{value:0},
    mainTex:{value:null},glowTex:{value:null},pixel:{value:new T.Vector2()},
    puddles:{value:wet?.texture??null},wetEnabled:{value:0},
    depth:{value:depth},reprojection:{value:new T.Matrix4()},shutter:{value:0},flare:{value:new T.Vector4()},
    params:{value:new T.Vector4()},strength:{value:0},clock:{value:0},
    streakMap:{value:null},streaks:{value:0}
  };
  const pass=fragmentShader=>new T.ShaderMaterial({
    vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader:`
      varying vec2 u;uniform sampler2D mainTex, glowTex;
      uniform vec2 pixel;
      uniform vec4 params;
      uniform float strength,clock;
      vec3 clean(vec3 c){return any(isnan(c))||any(isinf(c))?vec3(.04):min(c,vec3(64.));}
      vec3 tap(vec2 p){return clean(texture2D(mainTex,u+pixel*p).rgb);}
    `+fragmentShader,uniforms,depthTest:false,depthWrite:false});
  const cross=pass(passage),mirror=lab?pass(mirrorPass):null;
  const reduce=pass(`void main(){
    vec3 c=(tap(vec2(-.68,-.68))+tap(vec2(.68,.68))+tap(vec2(.68,-.68))+tap(vec2(-.68,.68)))*.25;
    float l=max(max(c.x,c.y),c.z);
    if(strength>0.) c*=smoothstep(.43,1.1,l)*min(1.,10./max(l,.001));
    gl_FragColor=vec4(c,1.);
  }`);
  const enlarge=pass(`void main(){
    vec3 c=tap(vec2(0.))*4.;
    c+=2.*(tap(vec2(-1,0))+tap(vec2(1,0))+tap(vec2(0,1))+tap(vec2(0,-1)));
    c+=tap(vec2(-1,-1))+tap(vec2(1,1))+tap(vec2(1,-1))+tap(vec2(-1,1));
    gl_FragColor=vec4(texture2D(glowTex,u).rgb+c*.052,1.);
  }`);
  // Anamorphic scatter from the physical stadium lamps. Blur the bright
  // quarter-size buffer horizontally, reusing the completed bloom pyramid.
  const streak=pass(`
    void main(){
      vec3 c=vec3(0.);
      for(int i=-6;i<=6;i++){
        float d=float(i);
        vec3 radiance=tap(vec2(d*strength,0.));
        c+=radiance*(7.-abs(d));
      }
      gl_FragColor=vec4(c/49.,1.);
    }`);
  const composite=pass(`
    uniform mat4 reprojection,otherMatrix,toChassis,fromChassis;
    uniform float follow,dusk,wideGlass,wetEnabled;
    uniform sampler2D puddles;
    uniform vec4 ambient;
    uniform vec3 lightNDC;uniform vec2 distanceFocus;
    uniform sampler2D streakMap;
    uniform float streaks;
    uniform int kind;
    uniform sampler2D otherDepth;
    uniform float otherShutter;
    uniform vec4 flare;
    uniform sampler2D depth;
    uniform float shutter;
    // Screen-space ambient occlusion. Reconstruct camera-space distances
    // from the hardware depth buffer, rejecting samples across silhouettes.
    vec3 eyeAt(vec2 loc){
      // Match the ray to the depth texel. Adjacent warped pixels can
      // map to the same texel, so screen derivatives are unreliable here.
      loc=(floor(loc/pixel)+.5)*pixel;
      float d=textureLod(depth,loc,0.).r;
      float z=ambient.x/(1.-d*(1.-ambient.x/ambient.y));
      return vec3((loc*2.-1.)*ambient.zw,-1.)*z;
    }
    float ambientShadow(vec2 u){
      vec3 q=eyeAt(u);
      if(q.z< -168.||q.z>-.14)return 1.;
      vec2 dx=vec2(pixel.x,0.),dy=vec2(0.,pixel.y);
      vec3 l=q-eyeAt(u-dx),r=eyeAt(u+dx)-q;
      vec3 b=q-eyeAt(u-dy),t=eyeAt(u+dy)-q;
      vec3 n=normalize(cross(abs(l.z)<abs(r.z)?l:r,abs(b.z)<abs(t.z)?b:t));
      float radius=clamp(-q.z*.049,.38,3.8);
      float turn=6.283185*fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
      vec2 ray=vec2(cos(turn),sin(turn));
      float amount=0.;
      for(int i=0;i<12;i++){
        ray=mat2(-.737369,.67549,-.67549,-.737369)*ray;
        float k=(float(i)+1.)/12.;
        vec2 delta=ray*(k*k+.036)*radius/(-2.*q.z*ambient.zw);
        vec3 v=eyeAt(clamp(u+delta,vec2(0.),vec2(1.)))-q;
        float d=length(v);
        amount+=max(dot(n,v)/max(d,.001)-.122,0.)*(1.-smoothstep(.0,radius*1.44,d));
      }
      return 1.-min(.58,amount*.148)*(1.-smoothstep(75.,168.,-q.z));
    }
    vec3 optics(vec2 uv){
      vec2 p=uv-flare.xy;
      p.x*=pixel.y/pixel.x;
      float r=length(p);
      vec3 cold=vec3(.025,.25,1.);vec3 warm=vec3(.81,.39,.21);
      vec3 f=(mix(cold,warm,flare.w)*.018+vec3(.0015))/max(.003,r*r*6.);
      f+=cold*(.34*exp(-340.*abs(p.y-r*.004))*exp(-abs(p.x)*1.9)
       +.29*exp(-90.*abs(p.y))*exp(-abs(p.x)*3.));
      vec2 axis=flare.xy-.5;
      for(int i=1;i<5;i++){
        float x=float(i)*.51;
        vec2 d=uv-.5+axis*x;
        d.x*=pixel.y/pixel.x;
        float radius=.026+.036*float(i);
        float b=length(d);
        f+=mix(vec3(.3,.016,.037),vec3(.025,.059,.32),mod(float(i),2.))*
           (.29*exp(-b*b/(radius*radius))+.047*exp(-360.*abs(b-radius)));
      }
      return f*flare.z;
    }
  
    float hash(vec2 p){vec3 x=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));x+=dot(x,x.yzx+33.33);return fract((x.x+x.y)*x.z);}
    void main(){
      // Use the same non-linear projection for colour, depth, bloom and
      // reprojection. The central sight line stays straight; corners fan out.
      vec2 rayFilm=u-.5;
      vec2 r2=4.*rayFilm*rayFilm;
      float radius=.092*r2.x+.027*r2.y+.008*r2.x*r2.y;
      vec2 glass=.5+rayFilm*(1.-wideGlass*radius);
      vec2 v=(glass-.5)*2.;
      float q=dot(v,v)*.5;
      vec2 offset=v*q*pixel*(.90+2.6*params.w);
      vec3 c=vec3(texture2D(mainTex,glass+offset).r,texture2D(mainTex,glass).g,texture2D(mainTex,glass-offset).b);
      if(shutter>0.||otherShutter>0.||params.w>.001){
        vec4 ndc=vec4(v,texture2D(depth,glass).r*2.-1.,1.);
        vec4 before=reprojection*ndc;
        // Reproject the chase car using its own previous world transform.
        // The road, lamps and buildings retain full camera motion.
        if(follow>0.){
          vec4 local=toChassis*ndc;
          vec3 since=local.xyz/max(.000001,local.w);
          if(all(lessThan(abs(since-vec3(0.,.8,0.)),vec3(1.18,.81,2.46))))
            before=fromChassis*local;
        }
        vec2 velocity=(before.xy/max(.0001,before.w)-v)*.5*shutter;
        if(kind>=0){
          vec4 alt=otherMatrix*vec4(v,texture2D(otherDepth,glass).r*2.-1.,1.);
          vec2 shift=(alt.xy/max(.0001,alt.w)-v)*.5*otherShutter;
          velocity=mix(velocity,shift,texture2D(mainTex,glass).a);
        }
        velocity*=min(1.,.044/max(length(velocity),.00001));
        velocity-=v*(.012*q*params.w);
        if(length(velocity)>pixel.y*.8){
          vec3 streak=c;
          for(int i=1;i<=8;i++)streak+=textureLod(mainTex,glass+velocity*(float(i)*.125-.5),0.).rgb;
          c=mix(c,streak/9.,.83);
        }
      }
      if(dusk>0.){
        c=clean(c);
        if(wetEnabled>0.){
          float a=textureLod(mainTex,glass,0.).a;
          if(a>.476&&a<.819){
            vec4 reflected=textureLod(puddles,glass,0.);
            float pool=clamp((.82-a)/.34,0.,1.);
            c=c*(1.-pool*reflected.a)+pool*reflected.rgb;
          }
        }
        // Thin-lens defocus for the close-ups only. Reject near silhouettes behind the focus plane.
        if(distanceFocus.y>.05){
          float dist=-eyeAt(glass).z;
          float coc=min(1.,abs(dist-distanceFocus.x)/max(.045,dist));
          float radius=smoothstep(.085,.98,coc)*distanceFocus.y;
          if(radius>.3){
            vec2 blade=vec2(1.,0.);
            vec3 soft=c;float w=1.;
            for(int i=0;i<22;i++){
              blade=mat2(-.73737,.67549,-.67549,-.73737)*blade;
              vec2 uvv=glass+blade*radius*sqrt((float(i)+.5)/22.)*pixel*(1./(pixel.y*720.));
              float di=-eyeAt(uvv).z;
              float weight=smoothstep(.09,.32,di/dist);
              soft+=texture2D(mainTex,uvv).rgb*weight;
              w+=weight;
            }
            c=soft/w;
          }
        }
        float occ=ambientShadow(glass);
        c*=vec3(occ,occ,mix(occ,1.,.113));
        vec2 ray=lightNDC.xy-glass;
        float pass=0.;
        if(lightNDC.z>.0){
          for(int i=1;i<=9;i++){
            vec2 sampleAt=glass+ray*(float(i)/9.);
            if(all(lessThan(abs(sampleAt-.5),vec2(.5))))
              pass+=smoothstep(.999925,.999991,textureLod(depth,sampleAt,0.).r);
          }
          c+=vec3(1.,.566,.26)*pass*.029*lightNDC.z*exp(-dot(ray,ray)*6.);
        }
        float l=dot(c,vec3(.2126,.7152,.0722));
        c=mix(vec3(l),c,.816);
        // Warm shoulders, neutral steel and a cool toe. The sun stays white.
        c*=mix(vec3(.974,.986,1.008),vec3(1.031,.991,.963),smoothstep(.045,.54,l));
        c+=vec3(.0037,.0031,.0030)*(1.-smoothstep(.005,.103,l));
        c+=${neutral?"0.*":""}.026*vec3(1.,.553,.289)*smoothstep(.42,2.8,texture2D(glowTex,glass).r);
        c*=mix(vec3(.915,.969,1.037),vec3(1.045,.996,.939),smoothstep(.067,.68,l));
      }
      if(flare.z>0.)c+=optics(glass);
      c+=texture2D(glowTex,glass).rgb*params.x;
      if(streaks>0.){
        vec3 flareTap=texture2D(streakMap,glass).rgb;
        c+=streaks*(flareTap*vec3(.055,.22,.48)+vec3(.006,.024,.115)*flareTap.g);
      }
      // Veiling glare follows the projected star, including free look.
      // Grow the scattering radius as the camera approaches the photosphere.
      float veil=0.;
      if(params.y>0.){
        vec2 p=(glass-flare.xy)*vec2(pixel.y/pixel.x,1.);
        float r=length(p);
        float rise=smoothstep(77.195,77.64,clock);
        float after=1.-smoothstep(77.60,77.635,clock);
        float halo=exp(-r*(2.05-1.49*rise));
        c+=vec3(.084,.069,.094)*halo*smoothstep(74.45,75.18,clock)*after;
        c+=vec3(.12,.093,.075)*rise*halo*after;
        veil=rise*after*(1.-.18*(1.-halo)*(1.-rise));
      }
      c*=params.z*(1.-.41*q*q-.17*q);
      c=mix(c,c*vec3(.95,.99,1.06)+vec3(.0007,.0012,.0023),1.-smoothstep(0.,.14,c.g));
      gl_FragColor=vec4(max(c,0.),1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      gl_FragColor.rgb=mix(gl_FragColor.rgb,vec3(.989,.969,.939),veil);
      float grain=${neutral?"0.*":""}(hash(gl_FragCoord.xy+fract(clock*13.14)*337.)-.5)*.022;
      gl_FragColor.rgb=gl_FragColor.rgb*1.025-.011+grain;

    }`);
  function draw(material,src,dst,glow=null){
    uniforms.mainTex.value=src.texture;
    uniforms.glowTex.value=glow?.texture||null;
    uniforms.pixel.value.set(1/src.width,1/src.height);
    quad.material=material;
    renderer.setRenderTarget(dst);renderer.render(screen,camera);
  }
  function expose(sample,dst,time,matrix,shutter){
    const {scene,cam,key,fx}=sample;
    if(fx.dusk)fx.bindHero?.(renderer);
    scene.updateMatrixWorld();cam.updateMatrixWorld();
    scene.traverseVisible(obj=>obj.userData.prepareSplats?.(renderer,cam));
    const previous=history.get(key)??{time:-1,view:new T.Matrix4()};
    const dt=time-previous.time;
    view.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);
    uniforms.follow.value=0;
    if(fx.chassis){
      const current=uniforms.toChassis.value.multiplyMatrices(view,fx.chassis.matrixWorld);
      if(previous.chassis&&dt>0&&dt<.096){
        uniforms.fromChassis.value.copy(previous.chassis);
        uniforms.follow.value=1;
      }
      previous.chassis??=new T.Matrix4();
      previous.chassis.copy(current);current.invert();
    }else previous.chassis=null;
    matrix.copy(view).invert().premultiply(previous.view);
    shutter.value=dt>.001&&dt<.096?Math.min(1.7,(fx.motion??.52)*.019/dt):0;
    previous.view.copy(view);previous.time=time;history.set(key,previous);
    fx.near=cam.near;fx.far=cam.far;
    if(neutral&&fx.dusk){shutter.value=0;fx.exposure=.92;fx.bloom=0;fx.flare=0;fx.streaks=0;fx.blur=0}
    if(fx.flare){
      eye.set(0,0,0).project(cam);
      if(eye.z>1||!Number.isFinite(eye.x))fx.flare=0;
      else {fx.x=.5+eye.x*.5;fx.y=.5+eye.y*.5;}
    }
    renderer.setRenderTarget(dst);renderer.render(scene,cam);
  }
  return {
    size(w,h,samples){
      if(sceneTex.samples!==samples)sceneTex.dispose();
      wet?.setSize(Math.ceil(w/2),Math.ceil(h/2));
      sceneTex.samples=samples;sceneTex.setSize(w,h);
      if(other.samples!==Math.min(2,samples))other.dispose();
      other.samples=Math.min(2,samples);other.setSize(w,h);combined.setSize(w,h);history.clear();
      small.forEach((s,i)=>{
        w=Math.max(1,Math.floor(w/2));h=Math.max(1,Math.floor(h/2));
        s.setSize(w,h);up[i]?.setSize(w,h);
      });
    },
    render(first,time,bridge,next){
      const u=uniforms;
      u.clock.value=time;
      expose(first,sceneTex,time,u.reprojection.value,u.shutter);
      let dst=sceneTex;
      const fx=first.fx;
      u.dusk.value=fx.dusk?1:0;u.wideGlass.value=fx.wide||0;
      if(fx.dusk){
        const cam=first.cam,mat=cam.projectionMatrix.elements;
        u.ambient.value.set(cam.near,cam.far,1/mat[0],1/mat[5]);
        const sun=(fx.sunDirection?u.lightNDC.value.copy(fx.sunDirection):u.lightNDC.value.set(.34,.22,-1)).multiplyScalar(3100).add(cam.position).project(cam);
        const z=sun.z>1?0:1-T.MathUtils.smoothstep(Math.hypot(sun.x,sun.y),.68,1.45);
        sun.set(.5+.5*sun.x,.5+.5*sun.y,z);
      }
      if(neutral&&fx.dusk)u.lightNDC.value.z=0;
      u.distanceFocus.value.set(fx.focus?.[0]||0,fx.focus?.[1]||0);
      u.kind.value=-1;u.otherShutter.value=0;
      u.otherDepth.value=bridge.second?other.depthTexture:depth;
      if(bridge.second){
        // Finish rendering A before sampling B. Several pairs share actual world objects.
        if(bridge.kind===6){
          u.gate.value.set(0,9,-238).sub(first.cam.position);
          const inv=first.cam.projectionMatrixInverse.elements;
          u.rays.value.copy(first.cam.matrixWorld).scale(eye.set(inv[0],inv[5],-1));
        }
        const incoming=next(bridge.second),b=incoming.fx;
        expose(incoming,other,time,u.otherMatrix.value,u.otherShutter);
        u.planes.value.set(fx.near,fx.far,b.near,b.far);
        u.axis.value.set(bridge.x,bridge.y);
        // Keep the two camera histories warm. Hide the scene change at the
        // 77.60 s white peak and restore the skyline on the next film frame.
        u.kind.value=bridge.kind;
        u.phase.value=bridge.kind===10?T.MathUtils.clamp((time-77.597)/.021,0,1):bridge.phase;
        draw(cross,sceneTex,combined,other);dst=combined;
        const k=T.MathUtils.smoothstep(u.phase.value,0,1);
        fx.x=T.MathUtils.lerp(fx.x??b.x??.5,b.x??fx.x??.5,k);
        fx.y=T.MathUtils.lerp(fx.y??b.y??.5,b.y??fx.y??.5,k);
        for(const key of ['flare','bloom','heat','exposure','blur','streaks'])fx[key]=T.MathUtils.lerp(fx[key]??0,b[key]??0,k);
      }
      u.flare.value.set(fx.x??.5,fx.y??.5,fx.flare??0,fx.heat??0);
      u.params.value.set(fx.bloom,Number(fx.solar===true),fx.exposure,fx.blur??0);
      u.wetEnabled.value=Number(!!(enableMirror&&fx.dusk&&fx.bridgeReflections&&!bridge.second));
      if(u.wetEnabled.value)draw(mirror,dst,wet)
      let src=dst;
      small.forEach((s,i)=>{uniforms.strength.value=Number(!i);draw(reduce,src,s);src=s;});
      for(let i=up.length-1;i>=0;i--){draw(enlarge,src,up[i],small[i]);src=up[i];}
      u.streaks.value=fx.streaks??0;u.streakMap.value=null;
      if(u.streaks.value>0){
        u.strength.value=1.62;draw(streak,small[1],up[1]);
        u.strength.value=up[1].width*.018;draw(streak,up[1],small[1]);
        u.streakMap.value=small[1].texture;
      }
      draw(composite,dst,null,src);
    }
  };
}
