// Only road fragments opt in by writing the low-spot water coverage to
// the otherwise unused alpha channel of the opaque HDR render target.
// Trace against resolved scene depth, with no history buffers or image assets.
export const mirrorPass=`
  uniform sampler2D depth;
  uniform vec4 ambient;
  float viewZ(vec2 uv){
    float d=textureLod(depth,uv,0.).r;
    return ambient.x/(1.-d*(1.-ambient.x/ambient.y));
  }
  vec3 atEye(vec2 uv){return vec3((2.*uv-1.)*ambient.zw,-1.)*viewZ(uv);}
  vec2 projectRay(vec3 q){return .5-.5*q.xy/(q.z*ambient.zw);}
  void main(){
    gl_FragColor=vec4(0.);
    vec2 uv=(floor(u/pixel)+.5)*pixel;
    float a=textureLod(mainTex,uv,0.).a;
    if(a<.476||a>.808)return;
    vec3 P=atEye(uv);
    if(P.z< -56.||P.z>-.28)return;
    vec2 dx=vec2(pixel.x*3.,0.),dy=vec2(0.,pixel.y*3.);
    vec3 l=P-atEye(uv-dx),r=atEye(uv+dx)-P;
    vec3 b=P-atEye(uv-dy),t=atEye(uv+dy)-P;
    vec3 N=normalize(cross(dot(l,l)<dot(r,r)?l:r,dot(b,b)<dot(t,t)?b:t));
    vec3 incoming=normalize(P);
    float nv=clamp(-dot(N,incoming),0.,1.);
    vec3 R=reflect(incoming,N);
    if(R.z>-.027||nv<.027)return;
    P+=N*.037;
    float lo=.053;
    for(int i=0;i<22;i++){
      float f=float(i+1),hi=.071+.144*f+.053*f*f;
      vec3 hit=P+R*hi;
      vec2 v=projectRay(hit);
      if(any(greaterThan(abs(v-.5),vec2(.499))))break;
      float gap=-hit.z-viewZ(v);
      if(gap>0.){
        for(int j=0;j<4;j++){
          float mid=(lo+hi)*.5;
          vec3 q=P+R*mid;
          if(-q.z>viewZ(projectRay(q)))hi=mid;else lo=mid;
        }
        hit=P+R*hi;
        v=projectRay(hit);
        gap=-hit.z-viewZ(v);
        vec2 edge=min(v,1.-v);
        float fade=smoothstep(.0,.05,min(edge.x,edge.y))*(1.-smoothstep(14.,26.,hi));
        fade*=1.-smoothstep(.09,.46+.005*hi,gap);
        fade*=1.-smoothstep(29.,56.,-P.z);
        vec4 src=textureLod(mainTex,v,0.);
        if(src.a<.84||fade<=.001)break;
        vec2 blur=pixel*vec2(.73,1.75)*(.7+.048*hi);
        vec3 reflected=src.rgb*.46+
          .27*(textureLod(mainTex,v+blur,0.).rgb+textureLod(mainTex,v-blur,0.).rgb);
        float weight=fade*(.122+.565*pow(1.-nv,4.));
        // Premultiply before upsampling the low-resolution reflection.
        gl_FragColor=vec4(clean(reflected)*weight,weight);
        break;
      }
      lo=hi;
    }
  }
`
