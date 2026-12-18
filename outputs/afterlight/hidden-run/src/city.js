import { coachGeometry } from './city-motors.js'
import * as T from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { SplatBuilder, randomStream } from './gaussian.js'
import { raceGrid } from './city-atlas.js'

const V=(x,y,z)=>new T.Vector3(x,y,z)
const pi=Math.PI,clamp=T.MathUtils.clamp
const output=`
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
`
const common=`
  uniform float clockTime, film, front, crownGlow;
  uniform vec3 sun;
  float hash(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
  }
  float noise(vec2 p){
    vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
  }
  vec3 haze(vec3 c,vec3 p){
    vec3 d=p-cameraPosition;
    float distanceToEye=length(d);
    float k=length(normalize(d)-sun);
    float sunset=1.-.31*smoothstep(81.,84.,film);
    float atten=exp(-distanceToEye*.00036);
    vec3 mist=mix(vec3(.021,.046,.066),vec3(.126,.168,.227),smoothstep(1690.,3650.,distanceToEye));
    float aureole=.191*exp(-k*k*16.)+1.06*exp(-k*k*77.);
    vec3 rays=vec3(1.75,.79,.36)*aureole*sunset;
    rays*=.86+.14*noise(1.7*normalize(d).xz*185.);
    return mix(mist+rays,c,atten);
  }
`
export function sky(scene,u){
  const dome=new T.Mesh(new T.SphereGeometry(5340,36,24),new T.ShaderMaterial({
    uniforms:u,depthWrite:false,side:T.BackSide,
    vertexShader:`varying vec3 ray;void main(){ray=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`
      varying vec3 ray;
      ${common}
      float fbm(vec2 p){
        float s=0.,c=.53;
        for(int i=0;i<7;i++){
          s+=noise(p)*c;
          p=mat2(1.6,1.27,-1.27,1.6)*p+17.;
          c*=.52;
        }
        return s;
      }
      void main(){
        vec3 d=normalize(ray);
        float dist=length(sun-d);
        vec2 uv=(d.xz/max(.038,.05+d.y))*1.3+vec2(.045*(min(film,84.)-78.)+.0023*max(0.,film-84.),.272);
        float h=fbm(uv);
        float cover=fbm(uv*1.71+vec2(h,.3*h));
        float edge=fbm(uv*1.71+vec2(h,.3*h)-vec2(.11,-.07));
        float density=smoothstep(.32,.62,cover*.8+h*.32);
        vec3 base=mix(vec3(.086,.156,.217),vec3(.012,.051,.073),smoothstep(0.,.218,d.y));
        vec3 clouds=mix(vec3(.008,.019,.027),vec3(.089,.119,.136),(1.-smoothstep(.32,.76,h)));
        clouds+=vec3(.166,.206,.24)*max(0.,cover-edge)*1.9;
        vec3 col=mix(base,clouds,density*smoothstep(.005,.061,d.y));
        float falloff=1.-smoothstep(78.,83.5,film)*.397;
        vec3 glow=vec3(1.,.718,.421)*(1.26*exp(-dist*dist*18.)+4.27*exp(-dist*dist*91.)+8.89*exp(-dist*dist*590.));
        col+=glow*falloff*(.36+1.-density*.92);
        col+=vec3(.71,.79,.75)*exp(-dist*dist*14.)*(1.-density)*.61;
        col+=vec3(11.,8.,5.)*(1.-smoothstep(.008,.014,dist))*(1.-.5*smoothstep(80.6,83.7,film));
        col+=max(0.,cover-edge)*exp(-dist*dist*6.)*vec3(1.51,1.226,.943)*smoothstep(.015,.062,d.y);
        col=mix(vec3(.203,.241,.296),col,smoothstep(-.07,.032,d.y));
        col+=vec3(.118,.179,.196)*pow(1.-abs(d.y),15.);
        float golden=smoothstep(80.,84.,film);
        col+=golden*(vec3(.281,.131,.072)*exp(-abs(d.y-.08)*5.1)
          +vec3(.72,.38,.174)*exp(-dist*dist*7.)*(.81-.49*density));
        col+=vec3(.164,.153,.139)*(1.-density*.86)*golden*smoothstep(.04,.28,d.y);
        vec3 gap=d-normalize(vec3(-.848,.456,-.53));
        col+=crownGlow*vec3(.98,.745,.592)*(.98-.48*density)*exp(-dot(gap,gap)*19.);
        gl_FragColor=vec4(col,1.);
        ${output}
      }`
  }))
  dome.renderOrder=-5;scene.add(dome);return dome
}

function eastRiver(scene,u){
  // Tessellated river surface with more samples near the bridge and a moving swell.
  const waterMesh=new T.BufferGeometry(),pts=[],faces=[],nx=248,nz=300
  for(let j=0;j<=nz;j++)for(let i=0;i<=nx;i++){
    const x=i/nx*2-1,y=j/nz*2-1
    pts.push(3850*x*(.08+.92*x*x),3500*y*(.2+.8*y*y),0)
    if(i*j){
      const a=i+j*(nx+1)
      faces.push(a-nx-2,a-nx-1,a,a-nx-2,a,a-1)
    }
  }
  waterMesh.setAttribute('position',new T.Float32BufferAttribute(pts,3))
  waterMesh.setIndex(faces)
  const river=new Reflector(waterMesh,{
    multisample:0,textureWidth:1024,textureHeight:426,
    shader:{name:'East River',uniforms:{textureMatrix:{value:null},tDiffuse:{value:null},color:{value:null}},
      vertexShader:`
        varying vec4 mirror;
        varying vec3 p;
        uniform mat4 textureMatrix; uniform float clockTime;
        void main(){
          p=(modelMatrix*vec4(position,1.)).xyz;
          p.y+=.21*sin(.057*p.z+.021*p.x+clockTime*1.47)+.13*sin(.12*p.x-.076*p.z-clockTime*.849);
          mirror=textureMatrix*vec4(position,1.);
          gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
        }`,
      fragmentShader:`
        uniform sampler2D tDiffuse;
          uniform float tidalStretch;
        varying vec4 mirror;
        varying vec3 p;
        ${common}
        float field(vec2 q,float footprint){
          float t=clockTime*.61;
          vec2 flow=vec2(t*.64,t*.731);
          float h=noise(q*vec2(.21,.46)-flow);
          h+=.31+.62*(noise(q*vec2(.731,.957)+flow.yx+h*.41)-.5)*(1.-smoothstep(.31,1.,footprint));
          h+=.145+.29*(noise(q*1.981-flow*1.31)-.5)*(1.-smoothstep(.16,.53,footprint));
          h+=.085+.17*(noise(q*4.491+flow*1.13)-.5)*(1.-smoothstep(.065,.249,footprint));
          return h;
        }
        void main(){
          vec3 V=normalize(cameraPosition-p);
          float dist=length(cameraPosition-p);
          vec2 uv=p.xz*.32;
          // Integrate short ripples within the projected footprint.
          float footprint=length(fwidth(uv))*tidalStretch;
          float distant=smoothstep(.15,2.6,footprint);
          float h=field(uv,footprint);
          vec2 gradient=vec2(field(uv+vec2(.18,0.),footprint),field(uv+vec2(0.,.19),footprint))-h;
          gradient*=1.-.64*distant;
          vec3 n=normalize(vec3(gradient.x*.38,1.,gradient.y*.45));
          vec2 projected=mirror.xy/mirror.w;
          vec2 warp=gradient*vec2(.086,.321)+vec2(.0,.03*(h-.85))*(1.-.77*distant);
          vec3 reflected=texture2D(tDiffuse,projected+warp).rgb*.54+texture2D(tDiffuse,projected+warp*.78).rgb*.29+texture2D(tDiffuse,projected+warp*1.19).rgb*.17;
          vec3 spec=reflect(-V,n);
          float day=1.-smoothstep(80.,83.2,film);
          float glint=pow(max(dot(spec,sun),0.),330.);
          float fresnel=.035+.61*pow(1.-abs(dot(V,n)),3.);
          vec3 c=vec3(.005,.019,.025)*(.4+h*.76);
          c+=clamp(reflected,0.,3.)*fresnel*(.68+.32*noise(p.xz*.029));
          c+=glint*vec3(1.31,1.26,1.1)*(.12+.26*day);
          c*=.915+.17*(noise(p.xz*3.9)-.5)*(1.-smoothstep(.03,.109,footprint));
          float glancing=pow(max(0.,dot(-V,sun)),5.);
          vec3 haze=mix(vec3(.099,.143,.175),vec3(.414,.296,.216),glancing);
          c=mix(c,haze,tidalStretch*(.06+.48*smoothstep(112.,1120.,dist)));
          c+=tidalStretch*glint*vec3(.8,.58,.38)*.19;
          float wake=length((p.xz-vec2(0.,front))*vec2(1.,.46));
          c+=vec3(.23,.38,.44)*smoothstep(.8,1.3,h)*(1.-smoothstep(25.,106.,wake));
          gl_FragColor=vec4(mix(c,vec3(.08,.142,.18),smoothstep(1260.,2880.,dist)),1.);
          ${output}
        }`
    }
  })
  river.name='East River · wave-normal reflection'
  Object.assign(river.material.uniforms,u,{tidalStretch:{value:0}})
  river.rotation.x=-pi/2
  river.renderOrder=3
  // A mirrored camera must not reorder the main camera's depth-sorted splats.
  const mirror=river.onBeforeRender.bind(river)
  river.onBeforeRender=(renderer,world,camera)=>{
    const skip=[]
    world.traverseVisible(obj=>{
      if(obj.material?.transparent){obj.visible=false;skip.push(obj)}
    })
    try{mirror(renderer,world,camera)}finally{for(const obj of skip)obj.visible=true}
  }
  scene.add(river);return river
}

// All façade detail is evaluated on dimensional building shells. Individual window bays
// acquire view-dependent parallax, deep reveals, stone divisions and reflected daylight.
const vs=`
  ${common}
  attribute vec4 ink;
  attribute vec4 aux;
  varying vec3 p,n,localP;
  flat varying vec4 base,specs;
  varying float born;
  void main(){
    vec4 w=instanceMatrix*vec4(position,1.);
    vec3 nn=normal/vec3(dot(instanceMatrix[0].xyz,instanceMatrix[0].xyz),dot(instanceMatrix[1].xyz,instanceMatrix[1].xyz),dot(instanceMatrix[2].xyz,instanceMatrix[2].xyz));
    n=mat3(modelMatrix)*mat3(instanceMatrix)*nn;
    base=ink;
    specs=aux;
    localP=position;
    if(ink.w < -2.05 && ink.w > -2.15){
      float wave=clockTime*2.13+instanceMatrix[3].z*.79+instanceMatrix[3].x*.81;
      w.x+=sin(wave)*.034*position.y;
      w.z+=cos(wave)*.029*position.y;
      w.x+=sin(wave*1.92)*.106*smoothstep(.92,1.28,position.y);
    }
    born=1.;
    if(aux.x>0.){
      float t=front-aux.y;
      born=smoothstep(-64.,26.,t);
      if(aux.x<1.5){
        float f=1.-born;
        float r=aux.w*f*1.04;
        vec2 t=mat2(cos(r),sin(r),-sin(r),cos(r))*w.xy;
        w.xy=t;
        w.y+=(aux.w*17.+19.)*sin(born*3.14159)-f*75.;
        w.x+=aux.z*f*25.;
        w.z+=35.*f;
      }else if(aux.x<2.5){
        float lift=smoothstep(-142.,27.,t);
        w.y=w.y*lift-2.*(1.-lift);
      }else{
        // Continuous catenary as each bundle climbs out of the river.
        float f=1.-smoothstep(-184.,-8.,front-w.z);
        float crest=sin(3.14159*f);
        float span=smoothstep(99.,926.,-w.z);
        w.y=mix(w.y,-9.,f)+crest*crest*(span*(65.+17.*sin(.058*w.z))+4.);
        w.x+=aux.z*(6.+27.*span)*crest*crest;
        w.z-=f*58.;
      }
    }
    if(aux.x>0.){
      w.x-=smoothstep(58.,647.,-w.z)*14.;
      w.y-=smoothstep(78.,137.,w.y)*15.;
    }
    p=(modelMatrix*w).xyz;
    gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
  }`
const fs=`
  ${common}
  varying vec3 p,n,localP;
  flat varying vec4 base,specs;
  varying float born;
  void main(){
    vec3 N=normalize(n),V=normalize(cameraPosition-p);
    vec3 R=reflect(-V,N);
    float facing=abs(dot(N,V));
    vec3 albedo=base.rgb;
    vec3 col;
    float alpha=1.;
    if(base.w==-2.){
      vec3 D=normalize(vec3(.39,.58,.88));
      float reflection=pow(max(0.,dot(D,R)),33.);
      float strip=smoothstep(.97,.995,abs(sin(4.71*R.x+.3)))*max(0.,R.y);
      col=vec3(.003,.008,.011)+vec3(.018,.033,.043)*max(0.,R.y);
      col+=vec3(.71,1.28,1.79)*(reflection+strip*.12)*.47;
      alpha=.51+.29*pow(1.-facing,1.84)+reflection*.22;
    }else if(base.w < -2.06 && base.w > -2.15){
      float shoulders=smoothstep(.448,.484,localP.y);
      vec3 fabric=mix(vec3(.027,.041,.057),albedo,shoulders);
      col=fabric*(.165+.4*max(N.y,0.)+1.67*max(dot(N,sun),0.));
      col+=vec3(.062,.089,.111)*pow(1.-facing,3.1);
    }else if(base.w < -2.2 && base.w > -2.5){
      float angle=atan(localP.z,localP.y);
      float tread=step(.17,fract(abs(localP.x)*26.7))*step(.122,fract(angle*11.+abs(localP.x)*3.));
      float dotmark=smoothstep(.24,.35,length(localP.zy))*(1.-smoothstep(.31,.34,length(localP.zy)));
      float letters=step(.726,sin(angle*56.))*dotmark;
      col=vec3(.016,.019,.022)*(.23+.77*tread+.52*letters)*(.66+.53*max(0.,N.y));
    }else if(base.w<-.5&&base.w>-2.){
      vec2 uv=vec2(abs(N.x)>.5?p.z:p.x,p.y);
      float id=specs.z;
      vec2 grid=uv/vec2(2.12+.65*id,3.27+.59*id);
      vec2 cell=floor(grid);
      vec2 win=fract(grid);
      vec2 aa=clamp(fwidth(grid),.002,.54);
      float thick=mix(.253,.393,id);
      vec2 glass=1.-smoothstep(vec2(thick,.339)-aa*.51,vec2(thick,.339)+aa*.51,abs(win-.5));
      float pane=glass.x*glass.y;
      float exposure=smoothstep(1.,124.,p.y);
      float jitter=hash(cell);
      float wall=hash(floor(uv/vec2(14.,3.61)));
      vec3 stone=albedo*(.74+.29*wall+.15*jitter);
      float lit=max(0.,dot(N,sun));
      float up=max(0.,N.y);
      float edge=1.-smoothstep(.01,.194,min(abs(localP.x+.5),abs(localP.x-.5)));
      stone*=vec3(.41,.54,.65)*(.42+.79*up)+vec3(1.4,.9,.46)*lit;
      stone*=.79+.17*step(.115,win.y);
      vec3 glassCol=vec3(.012,.024,.032)*(.46+jitter);
      glassCol+=vec3(.078,.118,.15)*smoothstep(-.15,.48,R.y)*(.46+.54*wall);
      glassCol+=vec3(3.21,2.21,1.29)*pow(max(0.,dot(R,sun)),41.);
      vec2 inner=fract(grid+vec2(dot(V,vec3(N.z,0.,-N.x)),V.y)*.29);
      glassCol*=.56+.44*step(.16,inner.x);
      if(jitter>.924&&wall>.66)glassCol+=vec3(.48,.311,.139)*(.39+.61*win.y);
      col=mix(stone,glassCol,pane);
      if(up>.7)col=albedo*vec3(.41,.47,.55)*(.42+.44*hash(floor(p.xz*.47)));
      if(abs(N.x)>.55)col+=vec3(.092,.061,.037)*max(.0,N.x)*smoothstep(.21,.91,id);
      col*=.24+.59*exposure;
    }else if(base.w<-2.5){
      // wet asphalt, chip-seal aggregate, lane paint and reflected floodlights
      float salt=hash(floor(p.xz*164.));
      float grit=.43*noise(p.xz*13.)+.31*noise(p.xz*2.41)+.09*salt;
      float stripe=1.-smoothstep(.0,.091,abs(mod(abs(p.x),4.)-2.));
      vec3 asphalt=albedo*vec3(.29,.36,.42)*(.34+grit);
      float light=pow(max(0.,dot(R,sun)),22.);
      float lamp=pow(max(0.,dot(R,normalize(vec3(sign(p.x)*.39,.19,-1.)))),44.);
      col=asphalt+vec3(.112,.103,.099)*light*grit+vec3(.041,.079,.091)*lamp*salt;
      col+=stripe*vec3(.14,.15,.16)*grit;
      col*=.61+.38*smoothstep(0.,.72,grit);
      // Grounded tire shadows follow the spacing of the actual starting grid.
      if(film<80.3&&p.z>-46.&&p.z<5.8&&abs(p.x)<14.3){
        vec2 bay=vec2(mod(p.x,3.61)-1.805,mod(p.z+46.936,8.97)-4.485);
        float contact=1.-smoothstep(.78,1.48,max(abs(bay.x),abs(bay.y)*.442));
        col*=1.-.89*contact;
        vec2 truck=abs(p.xz-vec2(1.56,-28.));
        col*=.213+.787*smoothstep(1.34,2.64,max(truck.x,truck.y*.656));
        float rear=smoothstep(2.,2.4,bay.y)*(1.-smoothstep(2.4,3.82,bay.y));
        col+=vec3(.081,.008,.012)*rear*(1.-smoothstep(.08,.47,abs(abs(bay.x)-.72)))*grit;
      }
    }else if(base.w>0.){
      col=albedo*base.w*(.517+.483*facing);
    }else{
      float up=.11+.4*max(0.,N.y);
      float edge=pow(1.-facing,3.);
      float rip=noise((p.xz+p.y)*23.);
      vec3 sky=vec3(.138,.235,.307)*smoothstep(-.016,.338,R.y);
      float lobe=max(dot(R,sun),0.);
      float light=pow(max(dot(R,normalize(vec3(.47,.36,-1.))),0.),37.);
      light+=pow(max(dot(R,normalize(vec3(-.55,.29,-1.))),0.),37.);
      vec3 lamps=vec3(.396,.87,1.298)*light;
      col=albedo*vec3(.48,.752,.943)*up+albedo*vec3(1.81,1.26,.78)*max(0.,dot(N,sun));
      col+=(sky+lamps+vec3(.351,.261,.194)*pow(lobe,79.))*(.068+.817*edge);
      col*=.66+.22*rip;
      col*=.45+.55*smoothstep(.0,.42,abs(N.z)+abs(N.x));
      if(specs.w<0.){
        // Curved car panels, glass and nickel trim reflect local stage lamps.
        float chrome=-specs.w;
        vec3 lightBank=vec3(.56,.921,1.316)*(smoothstep(.948,.99,R.y)*.19+pow(max(0.,dot(R,normalize(vec3(.63,.63,.69)))),25.));
        col+=chrome*(lightBank+sky*.32+lamps*.32+vec3(.572,.48,.41)*pow(lobe,141.))*(.239+.27*edge);
        float glossy=smoothstep(7.35,8.36,p.y);
        float rect=smoothstep(.965,.998,abs(sin(4.39*R.x+.281)))*smoothstep(.09,.36,R.y);
        float soft=pow(max(0.,dot(R,normalize(vec3(-.78,.56,.31)))),29.);
        float highlights=pow(max(0.,dot(R,normalize(vec3(.34,.38,.82)))),116.);
        col+=chrome*vec3(.296,.461,.514)*(rect*.76+soft+highlights*3.)*glossy;
        col+=albedo*vec3(.25,.35,.41)*(.37+.63*glossy);
        vec2 sheet=vec2(dot(p.xz,vec2(.732,.7)),p.y+p.z*.91);
        float drops=step(.959,hash(floor(sheet*131.)))*smoothstep(.6,1.,N.y);
        float rimLine=pow(max(0.,dot(normalize(vec3(.04,.496,.859)),R)),135.);
        col+=vec3(.28,.47,.62)*chrome*(rimLine+(.11+.92*rimLine)*drops);
        col*=.43+.57*smoothstep(7.018,7.942,p.y);
      }
    }
    gl_FragColor=vec4(haze(col,p),alpha);
    ${output}
  }`

function factory(parent,material){
  const batches=new Map(),m=new T.Matrix4(),q=new T.Quaternion(),e=new T.Euler(),color=new T.Color(),center=V(),extent=V()
  function add(shape,x,y,z,w,h,d,c,em=0,ry=0,rx=0,rz=0,other=null){
    if(!batches.has(shape))batches.set(shape,{m:[],ink:[],aux:[]})
    const b=batches.get(shape)
    if(ry?.isQuaternion)q.copy(ry)
    else q.setFromEuler(e.set(rx,ry,rz,'YXZ'))
    m.compose(center.set(x,y,z),q,extent.set(w,h,d))
    b.m.push(...m.elements)
    color.setHex(c)
    b.ink.push(color.r,color.g,color.b,em)
    b.aux.push(...(other||[0,0,0,0]))
  }
  const box=(...a)=>add('box',...a),cyl=(...a)=>add('cyl',...a),sphere=(...a)=>add('sphere',...a)
  function beam(x,y,z,a,b,c,w,ink,em=0,aux=null){
    const v=V(a-x,b-y,c-z),q=new T.Quaternion().setFromUnitVectors(V(0,1,0),v.clone().normalize())
    box((x+a)*.5,(y+b)*.5,(z+c)*.5,w,v.length(),w,ink,em,q,0,0,aux)
  }
  function finish(){
    for(const [shape,b] of batches){
      let g
      switch(shape){
        case 'cyl':g=new T.CylinderGeometry(.5,.5,1,16);break
        case 'fan':case 'cheer':{
          // Tapered torso, coat hem and separately posed forearms in one indexed mesh.
          const p=[],id=[]
          function tube(rows){
            const k=5
            rows.forEach(([x,y,z,a,b],row)=>{
              const i=p.length/3
              for(let j=0;j<k;j++){
                const t=2*pi*j/k
                p.push(x+Math.sin(t)*a,y,z+Math.cos(t)*b)
                if(row){
                  const l=i+j,r=i+(j+1)%k
                  id.push(l-k,r-k,l,l,r-k,r)
                }
              }
              if(row===rows.length-1)for(let j=1;j<k-1;j++)id.push(i,i+j,i+j+1)
            })
          }
          tube([[0,.415,0,.141,.19],[0,.624,0,.119,.153],[-.039,.887,0,.14,.224],[-.051,.977,0,.094,.139],[-.053,1.049,0,.069,.068]])
          for(const s of [-1,1]){
            tube([[.03,0,.126*s,.077,.062],[0,.235,s*.101,.075,.084],[0,.489,.079*s,.102,.097]])
            const high=shape==='cheer'&&s>0
            tube(high?[[-.023,.801,s*.191,.067,.062],[-.167,1.06,s*.301,.06,.061],[-.195,1.264,s*.267,.039,.039]]:[[-.049,.481,s*.229,.052,.05],[-.044,.713,s*.242,.058,.064],[-.054,.916,s*.189,.079,.075]])
          }
          g=new T.BufferGeometry()
          g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(id);g.computeVertexNormals()
          break
        }
        case 'pennant':{
          g=new T.BufferGeometry()
          g.setAttribute('position',new T.Float32BufferAttribute([0,.5,-.5,.13,.441,0,0,.5,.5,.211,-.5,.08],3))
          g.setIndex([0,1,3,1,2,3,3,1,0,3,2,1]);g.computeVertexNormals()
          break
        }
        case 'tower':g=new T.CylinderGeometry(.326,.5,1,8);break
        case 'pyramid':g=new T.CylinderGeometry(.054,.618,1,4);g.rotateY(pi/4);break
        case 'cone':g=new T.ConeGeometry(.5,1,11);break
        case 'head':g=new T.IcosahedronGeometry(.5,0);break
        case 'sphere':g=new T.SphereGeometry(.5,12,8);break
        case 'ring':g=new T.TorusGeometry(.483,.017,7,26);break
        case 'wheel':g=new T.TorusGeometry(.389,.111,8,20);break
        case 'canopy':case 'hull':{
          // Cross sections use the measured bonnet, rocker and roof proportions.
          const roof=shape==='canopy'
          const rows=roof?[[.496,.395,-.189,.246],[.45,.421,-.259,.309],[.34,.454,-.291,.346],[.04,.472,-.392,.421],[-.39,.495,-.49,.5],[-.5,.476,-.48,.482]]:
            [[.5,.376,-.365,.266],[.411,.442,-.463,.442],[.31,.47,-.486,.478],[.171,.492,-.5,.499],[-.185,.5,-.491,.488],[-.431,.467,-.471,.469],[-.5,.42,-.453,.44]]
          const pts=[],indices=[],k=12
          rows.forEach(([y,r,f,l],idx)=>{
            for(let j=0;j<k;j++){
              const side=j<k/2?1:-1
              const profile=[[.74,f],[.923,f+.014],[1,f+.082],[1,l-.067],[.953,l-.014],[.796,l]]
              const [x,z]=profile[j<6?j:11-j]
              pts.push(x*r*side,y,z)
              const a=idx*k+j,b=idx*k+(j+1)%k
              if(idx)indices.push(a,a-k,b,b,a-k,b-k)
            }
          })
          const off=(rows.length-1)*k
          for(let j=1;j<k-1;j++)indices.push(0,j+1,j,off,off+j,off+j+1)
          g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pts,3))
          g.setIndex(indices);g.computeVertexNormals();break
        }
        default:g=coachGeometry(shape)||new T.BoxGeometry()
      }
      const mesh=new T.InstancedMesh(g,material,b.m.length/16)
      mesh.instanceMatrix.array.set(b.m)
      g.setAttribute('ink',new T.InstancedBufferAttribute(new Float32Array(b.ink),4))
      g.setAttribute('aux',new T.InstancedBufferAttribute(new Float32Array(b.aux),4))
      mesh.name=shape
      mesh.frustumCulled=false
      parent.add(mesh)
    }
    batches.clear()
  }
  return {box,cyl,beam,add,sphere,finish}
}


function skyline(scene,material,rand){
  const a=factory(scene,material),{box,add,cyl,beam}=a
  const pick=arr=>arr[Math.floor(rand()*arr.length)]
  const stone=[0x766e63,0x89847e,0x485465,0x686363,0x6b716f,0x8b7865,0x584846,0x625851,0x646368,0x545256]
  function facade(x,z,w,d,h,style=0,top=0){
    const hue=pick(stone),edge=pick([0x514b47,0x5b5e60,0x4c4746,0x62544b]),id=rand()
    const line=(x,y,z,w,h,d,c=hue,mode=-1)=>box(x,y,z,w,h,d,c,mode,0,0,0,[0,0,id,0])
    const steps=top===4?3:style===3?5:style===1?3:style===2?2:1
    let up=0,u=w,v=d
    for(let j=0;j<steps;j++){
      const high=steps===1?h:j===0?h*(top===4?.791:.554):(h*(top===4?.209:.446))/(steps-1)
      u=w*(1-j*.085);v=d*(1-j*.077)
      line(x,up+high*.5,z,u,high,v)
      up+=high
      line(x,up-.75,z,u+.68,1.64,v+.68,edge,0)
      line(x,up-2.79,z,u+.34,.64,v+.34,hue,0)
      if(z>-2240&&h>88){
        const pre=up-high
        for(let s of [-1,1]){
          line(x+s*(u*.5-.81),up-high*.5,z,1.568,high,v+.97,edge,0)
          if(h>179){
            for(let k=1;k<4;k++)line(x+s*k*u*.109,up-high*.5,z+v*.5,.77,high,.98,edge,0)
          }
        }
      }
    }
    if(top===1){
      add('pyramid',x,h+18,z,u*1.131,36,v*1.12,0x565354)
      box(x,h+37,z,4,4,4,edge)
      cyl(x,h+49,z,.706,24,.706,0x61554f)
    }else if(top===2){
      line(x,h+11,z,u*.72,22,v*.731,edge)
      add('pyramid',x,h+43,z,u*.78,42,v*.735,0x453e39)
      for(let s of [-1,1]){
        add('pyramid',x+s*u*.392,h+16,z+v*.36,u*.22,31,v*.22,0x4b4341)
      }
    }else if(top===3){
      for(let j=0;j<9;j++){
        const w=49-j*4,y=h+j*6.5
        cyl(x,y,z,w,7.3,w,0x9a907e)
        cyl(x,y+3.35,z,w+.32,.569,w+.32,0xbeb6af)
        for(let k=0;k<12;k++){
          const q=pi*k/6
          add('pyramid',x+Math.cos(q)*w*.486,y,z+Math.sin(q)*w*.486,w*.122,5.89,w*.122,0x3d4246)
        }
      }
      add('cone',x,h+63,z,16,23,16,0x9c927e)
      cyl(x,h+84,z,1.2,33,1.2,0x5e5d56)
    }else if(top===4){
      // Fluted limestone setbacks and the octagonal spire.
      for(const s of [-1,1]){
        for(let n=0;n<7;n++){
          const a=x+s*(n+.5)*4.03
          line(a,h*.542,z+d*.448,1.172,h*.89,2.207,0x9c9084,0)
          line(a,h-1.39,z+d*.435,1.416,5.97,1.992,0x78695a,0)
        }
        line(x+22.92*s,h+3.77,z,6.71,9.356,42,0x837a70,0)
        line(x+19.72*s,h+9.37,z,3.13,18.88,39,0x786c63,0)
      }
      for(let i=0;i<11;i++){
        const r=8.223-.29*i
        cyl(x,h+43.57+i*3.27,z,r*2,.651,r*2,0xbcb1a6)
      }
      line(x,h+16,z,34,32,35,0x8c8479)
      for(let i=0;i<7;i++)box(x,h+34+i*1.86,z,31-i*2.1,1.96,32-i*2.1,0x9a9289)
      add('tower',x,h+56,z,16.9,23,16.9,0x80715e)
      cyl(x,h+76,z,7.4,18,7.4,0x946f52)
      cyl(x,h+106,z,1.18,51,1.18,0x716557)
      for(let s of [-1,1]){
        line(x+s*17.69,h+12,z,3.5,32,34,0x605b58,0)
        for(let j=0;j<4;j++)box(x+s*(4.1+j*2.9),h+14,z+18,.86,32,1.15,0x968370)
      }
    }else if(z>-2700){
      for(let j=0;j<3;j++)box(x+(rand()-.5)*u*.61,h+1.8,z+(rand()-.5)*v*.59,2+rand()*u*.266,2.55+rand()*5,2+rand()*v*.23,edge)
      if(id>.66){
        const xx=x-u*.29,zz=z+v*.26
        for(let s of [-1,1])box(xx+s*1.894,h+2.8,zz,.32,5.6,.35,edge)
        cyl(xx,h+6.8,zz,5.21,4.36,5.21,0x503c2c)
        add('cone',xx,h+9.68,zz,5.87,1.7,5.87,0x252b2e)
      }
    }
  }
  const icons=[
    [81,-2051,73,77,343,3,4],[-216,-2159,69,71,233,1,2],[674,-2033,64,61,233,2,3],
    [-721,-2108,83,80,261,0,1],[-490,-2149,46,47,248,1,2],[-610,-2244,48,52,243,1,3],
    [360,-2221,47,48,143,1,2],[499,-2190,74,65,256,0,0],[-100,-2044,50,51,158,1,0]
  ]
  // The riverfront is backed by a second, distant line of distinct masonry towers.
  const rr=randomStream(2007)
  for(let k=0;k<114;k++){
    const p=-1916+k*35.07,q=-3548-rr()*239
    const h=122+rr()*180,w=27+rr()*42
    box(p,h*.5,q,w,h,w,0x6e6f72,-1)
    box(p,h+9,q,w*.63,18,w*.63,0x55565a,-1)
    if(rr()<.438)cyl(p,h+24,q,2,22,2,0x646469)
  }
  for(let row=0;row<15;row++){
    const z=-1864-row*101
    for(let x=-1690;x<1660;){
      const w=23+rand()*51,d=27+rand()*54,q=z+(rand()-.5)*14
      let h=25+rand()**1.775*(row<2?113:row<5?194:225)
      if(row<3&&Math.abs(x-82)<74)h*=.62
      if(row<5&&Math.abs(x-299)<133)h*=.47
      if(row>4&&Math.abs(x-400)<91)h*=.68
      const clear=icons.every(([a,b,l,m])=>Math.abs(x-a)>(w+l)*.5+3||Math.abs(q-b)>(d+m)*.5+4)
      if(clear)facade(x,q,w,d,h,pick([0,0,1,2,3]),row>2&&rand()>.812?1:0)
      x+=w+6+rand()*28
    }
  }
  for(const p of icons)facade(...p)
  box(0,-2,-2734,4000,12,1820,0x3f3d36)
  box(0,6,-1821,4000,6,10,0x857b6d)
  box(0,11,-1821,4000,1.45,14,0x696768)
  for(let x=-1180;x<1180;x+=14){
    box(x,15,-1815,.58,8,.58,0x585754)
    box(x,19,-1815,2.15,.75,1.2,0xfbc57b,rand()>.8?.69:.09)
    if(rand()<.24){
      box(x,2.3,-1788,11,4.16,58,0x6b6b62)
      for(let j=0;j<6;j++)box(x,5.6,-1761-j*8.6,12,.58,.47,0x858381)
    }
  }
  a.finish()
}

function bridge(scene,material){
  const a=factory(scene,material),{box,beam,add}=a
  const steel=0x536166,shadow=0x293133,cable=0x3b4243,stone=0x73695a
  const deck=z=>7+21*(1-Math.exp(Math.min(0,z+60)/303))*(1-Math.exp((-1816-z)/206))
  for(let i=0;i<177;i++){
    const z=-1815+i*10,y=deck(z)
    const aux=[1,z,Math.sin(i*21),Math.cos(i*7.224)*.7]
    const angle=-Math.atan2(deck(z+5)-deck(z-5),10)
    box(0,y-1.3-(i===176?.03:0),z,31.46,2.6,10.31,0x414649,-3,0,angle,0,aux)
    for(const s of [-1,1]){
      const x=s*15.12
      box(x,y-2.46,z,.613,7.46,10.37,shadow,0,0,angle,0,aux)
      box(x,y+1.46,z,.886,.32,10.32,steel,0,0,angle,0,aux)
      beam(x,y-5,z-5,x,y+.75,z+5,1.028,steel,0,aux)
      beam(x,y-5,z+5,x,y+.75,z-5,1.028,steel,0,aux)
      box(s*14.77,y+.48,z,.356,.961,10.32,steel,0,0,angle,0,aux)
      const edge=s*14.33
      box(edge,y+.74,z,.115,1.53,.116,steel,0,0,0,0,aux)
      for(const h of [.37,.81,1.29]){
        box(edge,y+h,z,.087,.067,10.33,steel,0,0,angle,0,aux)
      }
      box(x,y-5.49,z,.972,.378,10.34,steel,0,0,angle,0,aux)
      box(x,y-2.63,z,.982,.377,10.34,cable,0,0,angle,0,aux)
      if(!(i%4)){
        box(x,y+5,z,.19,10,.19,steel,0,0,0,0,aux)
        beam(x,y+9.86,z,s*13.43,y+10.51,z,.181,steel,0,aux)
        box(s*13.29,y+10.53,z,.84,.16,.348,0xffeab8,1.75,0,0,0,aux)
      }
    }
  }
  for(const z of [-1278,-683]){
    const aux=[2,z,0,0]
    const piece=(x,y,q,w,h,d,c=steel)=>box(x,y,q,w,h,d,c,0,0,0,0,aux)
    const bar=(x,y,q,X,Y,Z,w,c=steel)=>beam(x,y,q,X,Y,Z,w,c,0,aux)
    for(let s of [-1,1]){
      piece(s*15.831,11,z,13.62,23,27.91,stone)
      piece(s*15.831,24,z,14.11,3.87,28.95,0x857f6d)
    }
    for(let i of [-3,-1,1,3]){
      const x=i*6.93
      for(let side of [-1,1]){
        const q=z+side*5.41
        bar(x*1.17,24,q,x,136,q,2.36,steel)
        for(let j=0;j<13;j++){
          let y=24+j*8.26,xs=x*(1.17-.17*(y-24)/112)
          bar(xs,y,z-5.4,xs,y+8.26,z+5.4,.61)
          bar(xs,y,z+5.4,xs,y+8.26,z-5.4,.61)
          piece(xs,y,z,2.92,.61,12.62,shadow)
        }
      }
      for(let j=0;j<9;j++){
        const y=33+j*11.85,p=x*(1.17-.17*(y-24)/112)
        piece(p,y,z,3.542,.77,13.51,steel)
        piece(p,y+.671,z,3.292,.41,12.92,shadow)
      }
      piece(x,137,z,3.76,5.7,14.3,steel)
      for(let k=0;k<5;k++)piece(x,139+k*.467,z,5.39-k*.343,.404,15.4-k*.38,k%2?shadow:steel)
      add('pyramid',x,142,z,5.8,6.03,13,0x514c44,0,0,0,0,aux)
    }
    for(const q of [z-5.45,z+5.45]){
      piece(0,132,q,43.95,6.76,1.88,shadow)
      for(const j of [-1,1]){
        for(let k=0;k<9;k++)bar(j*(7+k*1.68),129,q,j*(7+k*1.68),134,q,.373)
        for(let k=0;k<5;k++){
          const y=48+k*15.86
          bar(j*7,y,q,j*21.16,y+15.86,q,1.14)
          bar(j*21.16,y,q,j*7,y+15.86,q,1.14)
          piece(j*14.14,y,q,15.21,.82,1.36)
        }
      }
      for(let i=0;i<16;i++)bar(7.1*Math.cos(i*pi/16),105+15.7*Math.sin(i*pi/16),q,
        7.1*Math.cos((i+1)*pi/16),105+15.7*Math.sin((i+1)*pi/16),q,1.29)
    }
  }
  const spans=[[-1807,-1278,24,137,17],[-1278,-683,137,137,82],[-683,-76,137,16,18]]
  for(const [a0,b0,h1,h2,sag] of spans){
    const n=91
    const path=u=>h1+(h2-h1)*u-sag*4*u*(1-u)
    for(const s of [-1,1])for(let j=0;j<n;j++){
      const u=j/n,v=(j+1)/n,z=a0+(b0-a0)*u,q=a0+(b0-a0)*v
      const aux=[3,z,s,1]
      for(const x of [15.8,20.65])beam(s*x,path(u),z,s*x,path(v),q,1.32,cable,0,aux)
      if(j===n-1&&b0===-76){
        for(const side of [15.8,20.65]){
          beam(s*side,16,b0,s*17.78,-1,b0,1.56,steel,0,[2,b0,0,0])
          box(s*side,6.7,b0,1.778,12.3,4.732,shadow,0,0,0,0,[2,b0,0,0])
        }
      }
      if(path(u)>deck(z))beam(s*15.8,path(u),z,s*15.8,deck(z),z,.279,steel,0,aux)
    }
  }
  a.finish()
}


const path=[
  [77.28,-66.7,289,-778,-.0625],
  [77.633,-59,266,-716,-.05],
  [78,-51,242,-651,-.037],
  [79,-43,182,-504,-.026],
  [80,-32,110,-260,.001],
  [80.5,-24,72,-150,.009],
  [81,-16,45,-69,.017],
  [81.5,-6.5,32,-22,.024],
  [82,-1.85,24,5,.03],
  [82.5,.4,17.53,11,.036],
  [83,.6,13.87,14,.041],
  [83.5,.65,11.58,15.36,.044],
  [84.033,.65,10.15,16,.045],
  [84.566,.65,11.58,15.36,.044] // mirrored tangent settles into player control
]
function cameraPath(t,cam){
  let i=0
  while(i<path.length-2&&path[i+1][0]<t)i++
  const a=path[i],b=path[i+1],p=path[Math.max(0,i-1)],q=path[Math.min(i+2,path.length-1)]
  const d=b[0]-a[0],u=clamp((t-a[0])/d,0,1),v=1-u
  const f=k=>(1+2*u)*v*v*a[k]+(1+2*v)*u*u*b[k]+u*v*v*d*(b[k]-p[k])/(b[0]-p[0])-v*u*u*d*(q[k]-a[k])/(q[0]-a[0])
  cam.position.set(f(1),f(2),f(3));cam.rotation.set(f(4),0,0,'YXZ')
}
function splashes(scene,u,rand){
  const count=12984,source=new Float32Array(3*count)
  for(let i=0;i<source.length;i++)source[i]=rand()
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.BufferAttribute(source,3))
  const spray=new T.Points(g,new T.ShaderMaterial({
    uniforms:u,transparent:true,depthWrite:false,
    vertexShader:`
      uniform float film,front;
      varying float opacity;
      void main(){
        float phase=fract(position.x+.89*film);
        float side=position.z<.5?-1.:1.;
        float size=1.-smoothstep(-380.,-47.,front)*.821;
        vec3 p=vec3(side*(1.+12.*position.y+phase*(31.+73.*position.y)*size),4.+position.z*4.,min(-67.,front)-phase*size*185.);
        p.y+=sin(phase*3.14159)*(8.+81.*fract(141.*position.y))*size;
        p.z+=85.*sin(43.*position.z)*size;
        opacity=smoothstep(78.77,79.5,film)*(1.-smoothstep(83.96,84.639,film))*(1.-phase)*.188;
        vec4 eye=modelViewMatrix*vec4(p,1.);
        gl_Position=projectionMatrix*eye;
        gl_PointSize=clamp(993.*size/max(1.,-eye.z),1.,4.);
      }`,
    fragmentShader:`
      varying float opacity;
      void main(){
        float r=length(gl_PointCoord-.5);
        gl_FragColor=vec4(.77,.87,.92,opacity*(1.-smoothstep(.17,.5,r)));
      }`
  }))
  spray.frustumCulled=false;scene.add(spray)
  const group=new T.Group()
  const bank=new SplatBuilder()
  for(let i=0;i<896;i++){
    const r=rand(),s=rand()**1.54*8+.579,x=(i%2?-1:1)*(4+rand()*r*113)
    bank.add(x,1+rand()*(1-r)*81,rand()*134-69-r*191,s*1.2,s*1.31,s,[0,0,r*(i%2?-1:1)],.675,.79,.89,.043*(1-r))
  }
  const render=bank.finish(group)
  const cloud=group.children[0],prepare=cloud.onBeforeRender
  const localEye={projectionMatrix:new T.Matrix4(),matrixWorldInverse:new T.Matrix4()}
  cloud.onBeforeRender=(renderer,scene,cam)=>{
    localEye.projectionMatrix.copy(cam.projectionMatrix)
    localEye.matrixWorldInverse.multiplyMatrices(cam.matrixWorldInverse,cloud.matrixWorld)
    prepare(renderer,scene,localEye)
  }
  scene.add(group)
  return t=>{
    spray.visible=t>78.7&&t<84.7
    group.position.z=Math.min(-63,u.front.value)
    const s=1-T.MathUtils.smoothstep(group.position.z,-390,-66)*.783
    group.scale.setScalar(s)
    render(t,T.MathUtils.smoothstep(t,78.7,79.6)*(1-T.MathUtils.smoothstep(t,84,84.9)))
  }
}

export function createCity(){
  const scene=new T.Scene()
  const rand=randomStream(31981247)
  const uniforms={crownGlow:{value:0},clockTime:{value:0},film:{value:0},front:{value:-2097},sun:{value:V(.34,.22,-1).normalize()}}
  const material=new T.ShaderMaterial({uniforms,vertexShader:vs,fragmentShader:fs})
  const dome=sky(scene,uniforms)
  const water=eastRiver(scene,uniforms)
  const horizon=new T.Group(),span=new T.Group()
  scene.add(horizon,span)
  skyline(horizon,material,rand)
  bridge(span,material)
  const grid=raceGrid(scene,factory,material,rand,true)
  const spray=splashes(scene,uniforms,rand)
  const lampbank=new SplatBuilder()
  for(const [x,y,z,r,red,green,blue] of grid.lamps){
    lampbank.add(x,y,z+.081,r*.849,r*.667,r*.24,[0,0,0],red,green,blue,.43)
    lampbank.add(x,y,z+.23,r*1.43,r*.071,r*.21,[0,0,0],red,green,blue,.22)
    if(r>3)for(let i=0;i<28;i++){
      lampbank.add(x*(1-i*.031),y-i*.361,z+.381*i,1+i*.16,.581+i*.149,1.55+i*.26,[0,.31,.31],.326,.521,.67,.056*(1-i/29))
    }
  }
  for(let i=0;i<256;i++){
    const r=rand(),x=(rand()-.5)*51,z=rand()*60-115
    lampbank.add(x,7.8+10*r,z,1+rand()*4,1.6+rand()*3,1+rand()*4,[0,.1,(rand()-.5)*.74],.266,.348,.38,.022)
  }
  const lamp=lampbank.finish(scene)
  const start={x:.65,y:10.15,z:16,yaw:0,pitch:.045,fov:24.6}
  let timeSinceEnd=0
  function update({camera,t,time=t,aspect=2.4,drive}){
    const s=drive?.s??0
    uniforms.clockTime.value=time
    uniforms.film.value=t
    timeSinceEnd=Math.max(0,t-84.033)
    const built=clamp((t-78.871)/4.497,0,1)
    uniforms.front.value=-1847+1857*built
    if(t<=84.033){
      cameraPath(t,camera)
      camera.near=t<81?.71:.08
      camera.far=6600
      camera.aspect=aspect
      camera.fov=start.fov
      camera.updateProjectionMatrix()
    }
    grid.update(t,!drive?.go)
    span.visible=!drive
    // The far bank stays planted at water level. The near waterfront owns
    // parallax as we reach the channel, with the old skyline behind it.
    // Once on the long span the newer harbour district fills the middle
    // distance. Ease the prologue's distant skyline back behind it while
    // still separated by river haze. The landing and walking views agree.
    horizon.position.z=-608*T.MathUtils.smoothstep(s,55,1050)
    horizon.visible=s<2720

    horizon.position.y=0
    spray(t)
    lamp(t,T.MathUtils.smoothstep(t,81.36,81.998))
    water.material.uniforms.tidalStretch.value=drive?.go?T.MathUtils.smoothstep(s,12,140):0
    water.visible=s<2704
    dome.position.copy(camera.position)
  }
  function constrain(p){
    p.x=clamp(p.x,-15.11-14*T.MathUtils.smoothstep(-p.z,58,647),15.11)
    p.z=clamp(p.z,-135,45)
    for(const [x,z,w,d] of grid.blockers){
      const dx=p.x-x,dz=p.z-z
      if(Math.abs(dx)<w&&Math.abs(dz)<d){
        // The player has a radius, and the car has rounded bumpers.
        // Project against the rounded rectangle so a glancing walk
        // reaches the side at 30/60 Hz as well as at longer time steps.
        const r=Math.min(.62,w*.68,d*.48)
        const a=Math.abs(dx)-w+r,b=Math.abs(dz)-d+r
        if(a>0&&b>0){
          const size=Math.hypot(a,b)
          if(size<r){
            p.x+=Math.sign(dx)*a*(r/size-1)
            p.z+=Math.sign(dz)*b*(r/size-1)
          }
          continue
        }
        if(w-Math.abs(dx)<d-Math.abs(dz))p.x=x+(dx<0?-w:w)
        else p.z=z+(dz<0?-d:d)
      }
    }
    p.y=8.65+1.5*(1-T.MathUtils.smoothstep(timeSinceEnd,0,1.69))
    if(p.z<-60)p.x=clamp(p.x,-14.-14*T.MathUtils.smoothstep(-p.z,58,647),14.-14*T.MathUtils.smoothstep(-p.z,58,647))
    if(p.z<-60)p.y+=21*(1-Math.exp((p.z+60)/303))*(1-Math.exp((-1816-p.z)/206))
    return p
  }
  return {scene,dome,water,update,start,constrain,crownGlow:uniforms.crownGlow,beacons:[],blockers:grid.blockers}
}
