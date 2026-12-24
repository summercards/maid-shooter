import { streetLooks } from './streetLooks'
import { asset } from './resource'
import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'

const length = 246
const section = length/4
const start = 3

// The Blender smoked glass blends two ramps. The first follows reflected
// sky elevation and the second keeps a sunset streak across the rear window.
function pickupGlass(cold:boolean) {
  return new T.ShaderMaterial({
    side:T.DoubleSide,
    uniforms:{overcast:{value:cold?1:0}},
    vertexShader:`
      varying vec3 p;
      varying vec3 n;
      varying vec3 eye;
      void main(){
        p=position;
        n=mat3(modelMatrix)*normal;
        vec4 world=modelMatrix*vec4(position,1.);
        eye=world.xyz-cameraPosition;
        gl_Position=projectionMatrix*viewMatrix*world;
      }
    `,
    fragmentShader:`
      uniform float overcast;
      varying vec3 p;
      varying vec3 n;
      varying vec3 eye;
      void main(){
        vec3 ray=reflect(normalize(eye),normalize(n));
        float t=clamp((ray.y+.55)/1.27,0.,1.);
        vec3 sky=mix(vec3(.0084,.006,.019),vec3(.03,.025,.066),smoothstep(.0,.353,t));
        sky=mix(sky,vec3(.087,.032,.068),smoothstep(.353,.49,t));
        sky=mix(sky,vec3(.404,.104,.136),smoothstep(.49,.519,t));
        sky=mix(sky,vec3(.22,.058,.13),smoothstep(.519,.556,t));
        sky=mix(sky,vec3(.04,.037,.128),smoothstep(.556,.636,t));
        sky=mix(sky,vec3(.032,.053,.136),smoothstep(.636,.865,t));
        float f=clamp((dot(p,vec3(.082,1.,-.075))-1.21)/.49,0.,1.);
        sky=mix(vec3(.006,.005,.016),sky,.27+.73*f);
        float h=clamp((p.y-1.26)/.432,0.,1.)+.025*sin(ray.x*8.+ray.y*33.);
        vec3 strip=mix(vec3(.013,.008,.025),vec3(.029,.02,.051),smoothstep(0.,.22,h));
        strip=mix(strip,vec3(.13,.037,.076),smoothstep(.22,.38,h));
        strip=mix(strip,vec3(.298,.082,.136),smoothstep(.38,.44,h));
        strip=mix(strip,vec3(.17,.062,.142),smoothstep(.44,.52,h));
        strip=mix(strip,vec3(.055,.045,.13),smoothstep(.52,.78,h));
        strip=mix(strip,vec3(.029,.028,.072),smoothstep(.78,1.,h));
        vec3 tint=mix(sky,strip,.58)*vec3(.49,.39,.42);
        vec3 reflection=mix(vec3(.009,.017,.029),vec3(.085,.134,.167),smoothstep(.32,.63,t));
        reflection+=vec3(.046,.066,.083)*exp(-85.*pow(abs(h-.50),2.));
        gl_FragColor=vec4(mix(tint,reflection,overcast),1.);
        #include <colorspace_fragment>
      }
    `
  })
}

// Frostline keeps the original track coordinates, vehicle and camera rig.
// The campaign clock only changes the light on the environment.
const frostSkies=[
  // sky, cloud plate, upper stories, storefronts, bare trees, asphalt, fog, density
  [0xbbc8d1,0xf4faff,0xe8f2fc,0xf1f7ff,0xd5e4ec,0xf2f7fc,0xadbcc5,.0105],
  [0x9fb1c3,0xd0deef,0xb8cedb,0xe2eaf8,0xb1c3d4,0xc0d4e4,0x93a9ba,.0115],
  [0xb5c6c8,0xe1f2f3,0xc2d6d9,0xd0e4e6,0xbecbcc,0xd1dce2,0x95abb1,.012],
  [0x697e92,0x9fbed7,0x91a6bb,0xb5ccdc,0x8a9cb0,0x8fa9bc,0x647d94,.0135],
  [0x465970,0x798fac,0x7892ab,0x99b5ce,0x70859a,0x7d98ac,0x4a5e75,.0127],
  [0x717e97,0xb1c1dc,0x94abc3,0xc1cde5,0x939bb2,0x95a9c6,0x6f84a1,.012],
  [0x879fba,0xb2ccde,0xaecbd6,0xc4d5e8,0xa4b8c9,0xb6cddd,0x879fb5,.0125],
  [0xccd6d8,0xf7fdff,0xe9f0f4,0xfffbf3,0xe4edef,0xe1e7eb,0xbac7ca,.010],
]

function wind(material:T.Material,clock:{value:number},cloth:boolean) {
  material.onBeforeCompile=shader=>{
    shader.uniforms.frostClock=clock
    shader.vertexShader='uniform float frostClock;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      float sway=sin(frostClock*1.7+position.z*.39+position.x*.08)
                 +.34*sin(frostClock*3.3+position.z*.81);
      ${cloth?'transformed.x+=.15*sway*(1.-smoothstep(5.6,8.2,position.y));':
        'transformed.x+=.087*sway*smoothstep(1.7,7.3,position.y);'}
    `)
  }
  material.customProgramCacheKey=()=>cloth?'frostDrape':'frostBranches'
}

export async function createStreet(scene:T.Scene) {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  const params=new URLSearchParams(location.search)
  const lookId=Number(params.get('look'))
  const look=streetLooks[lookId-1]
  const openingLook=params.has('street') || params.has('look') ? undefined : streetLooks[4]
  const legacy=(look?.scene ?? params.get('street'))==='coast'
  const {scene:coast}=await loader.loadAsync(asset(legacy?'/street/coast.glb':'/street/frostline.glb'))
  const cold=!!coast.getObjectByName('Frostline')
  const white=!!coast.getObjectByName('FrostlineWhite')
  const clock={value:0}
  const groups = coast.children.slice()
  const pickup = new T.Group()
  pickup.name = 'Lark'
  const wheels = groups.filter(g=>g.name.startsWith('Wheel'))
  const strips = [0,1,2,3].map(i=>coast.getObjectByName('Strip'+i)!)
  const mats = new Map<string,T.MeshBasicMaterial | T.MeshStandardMaterial>()
  coast.traverse(node=>{
    if (node instanceof T.Mesh) {
      const mat = node.material as T.MeshBasicMaterial | T.MeshStandardMaterial
      mats.set(mat.name,mat)
      if (mat.map) mat.map.anisotropy = mat.name === 'Asphalt' ? 8 : 4
      if (node.name === 'Horizon_Pacific') {
        node.renderOrder = -10
        mat.depthWrite = false
      }
      if (node.name === 'Pickup_Tint') node.material = pickupGlass(cold)
      node.castShadow = ['Pickup_Top','Pickup_Side','Pickup_Trim'].includes(node.name)
        || ['Palms','Retired','SalvageTrim'].includes(mat.name)
        || (node.name.startsWith('Strip') && mat.name==='Paint')
    }
  })
  const asphalt = mats.get('Asphalt')!
  asphalt.color.set(0x8d819f)
  const map = asphalt.map
  if(map){
    map.wrapS = map.wrapT = cold ? T.MirroredRepeatWrapping : T.RepeatWrapping
    map.needsUpdate = true
  }
  mats.get('Pacific')!.fog=false
  if(!cold)mats.get('Town')!.fog=false
  if(cold&&!white){
    // The lower part of the cylindrical plate disappears into the exact
    // same fog as the receding road, independent of the camera pitch.
    const clouds=mats.get('Pacific')!
    clouds.fog=true
    clouds.onBeforeCompile=shader=>{
      shader.fragmentShader=shader.fragmentShader.replace('#include <fog_fragment>',`
        #ifdef USE_FOG
          gl_FragColor.rgb=mix(gl_FragColor.rgb,fogColor,smoothstep(.54,.90,vMapUv.y));
        #endif
      `)
    }
    // Use the pale patches already painted in the wet asphalt as a
    // reflection mask. At low angles the same puddles catch more sky.
    asphalt.onBeforeCompile=shader=>{
      shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`
        #include <map_fragment>
        float wet=smoothstep(.095,.23,diffuseColor.g);
        float glancing=smoothstep(3.,18.,vFogDepth);
        diffuseColor.rgb+=vec3(.051,.064,.072)*wet*glancing*diffuseColor.b/.16;
      `)
    }
    wind(mats.get('Palms')!,clock,false)
    const cloth=mats.get('Drape')!
    cloth.alphaTest=.4
    wind(cloth,clock,true)
  }
  const contact = mats.get('Contact')!
  contact.depthWrite = false
  contact.polygonOffset = true
  contact.polygonOffsetFactor = -1
  contact.polygonOffsetUnits = -1
  mats.get('Brake')!.color.setRGB(1.55,1.1,1.08)
  mats.get('Lantern')!.color.setRGB(1.4,1.6,2.2)
  mats.get('Pacific')!.color.set(0xffecf8)
  mats.get('Buildings')!.color.set(0xffeaed)
  mats.get('Palms')!.color.set(0xf4e7e9)
  mats.get('Paint')!.color.set(0xc3bdcb)
  mats.get('Trim')!.color.set(0xc0bef0)
  // The bed and hubcaps share atlases with painted metal but reflect less red.
  const bed = mats.get('Bed') as T.MeshStandardMaterial
  bed.color.set(0x98abc4)
  bed.normalScale.set(.71,.71)
  mats.get('Hub')!.color.set(0xb5cdec)
  for(const name of ['Top','Side']) {
    const body = mats.get(name) as T.MeshStandardMaterial
    body.emissiveMap = body.map
    body.emissive.set(0x6d305d)
    body.color.set(name==='Top'?0xf39aec:0xe7d6ff)
    body.normalScale.set(.71,.71)
  }

  scene.background = new T.Color(0xfcba92)
  scene.fog = new T.FogExp2(0xb88c99,.0086)
  const sky = new T.HemisphereLight(0xffe9f4,0x9582b9,1.94)
  const sun = new T.DirectionalLight(0xffca9c,1.85)
  const bounce = new T.DirectionalLight(0xcaddee,.92)
  bounce.position.set(-3,4,6)
  if(cold){
    sky.color.set(0xd2e0eb)
    sky.groundColor.set(0x98a2b1)
    sun.color.set(0xe1e9f4)
    sun.intensity=1.36
    bounce.color.set(0xbacdd9)
    mats.get('Lantern')!.color.setRGB(1.55,1.23,.98)
  }
  scene.add(coast, pickup, sky, sun, sun.target, bounce)
  pickup.add(coast.getObjectByName('Pickup')!, ...wheels)

  // Sunset west: the source light points (-.7375, -.4388, -.5134) in Z-up.
  sun.target.position.set(0,0,-11)
  sun.position.set(29.5,20.54,-28.55)
  sun.castShadow = true
  sun.shadow.mapSize.set(1024,1024)
  sun.shadow.camera.left = sun.shadow.camera.bottom = -27
  sun.shadow.camera.right = sun.shadow.camera.top = 27
  sun.shadow.camera.far = 80
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.bias = -.0008
  const floor = new T.Mesh(new T.PlaneGeometry(19,44).rotateX(-Math.PI/2),
    new T.ShadowMaterial({color:0x171933,opacity:cold?.24:.4,depthWrite:false,
      polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1}))
  floor.position.set(0,.025,-14)
  floor.receiveShadow = true
  scene.add(floor)

  // Soft road contact and two small heel shadows on the floor of the truck.
  const plane = new T.PlaneGeometry(1,1).rotateX(-Math.PI/2)
  for (const side of [0,-1,1]) {
    const shadow = new T.Mesh(plane,contact)
    shadow.position.set(side*.36, side ? .824 : .024, side ? .55 : 0)
    shadow.scale.set(side ? .44 : 4.15,1,side ? .64 : 7.8)
    pickup.add(shadow)
  }

  // Eight passes from sunset to dawn. Tint only the road and background
  // materials, keeping the rider, pickup and the authored Blender light rig intact.
  const skies = [
    // sky,       horizon,   town,      buildings,  palms,     asphalt,   mist,     density
    [0xfcba92, 0xffecf8, 0xffffff, 0xffeaed, 0xf4e7e9, 0x8d819f, 0xb88c99, .0086],
    [0xf48daa, 0xffbdff, 0xffc5ef, 0xe3b4fa, 0xbda5e7, 0x796b96, 0xbd79b3, .0096],
    [0xa596e7, 0xcca8ff, 0xd4c7ff, 0xb7b7f4, 0xb5aedc, 0x726e9e, 0x937fbc, .0105],
    [0x514985, 0x795fba, 0x816cbf, 0x736aa4, 0x71688d, 0x58527e, 0x544480, .014],
    [0x264074, 0x6760ac, 0x676599, 0x696da2, 0x505381, 0x4c5078, 0x3c4887, .012],
    [0x5863a3, 0x9d88ed, 0xa99eec, 0x918cd9, 0x8380b6, 0x5a5a8e, 0x6b69a3, .010],
    [0xae9dcb, 0xc3c1ff, 0xbad8f7, 0xabcef5, 0x99bcdc, 0x677ca1, 0x93accc, .012],
    [0xffd396, 0xfff4d9, 0xffeed5, 0xfff0ce, 0xf4efd8, 0x9a8790, 0xe0a783, .009],
  ]
  const horizon = scene.background
  const mist = scene.fog
  function setChapter(index:number) {
    const [background,sea,town,buildings,palms,road,fog,density] = (look ?? (index===0 && cold ? openingLook : undefined))?.palette ?? (cold?frostSkies:skies)[index]
    if(white){
      for(const name of ['Pacific','Town','Buildings','Palms','Asphalt','Paint','Lantern'])mats.get(name)!.color.set(0xffffff)
      horizon.set(0xd8e0e5)
      mist.color.set(0xc5ced3)
      mist.density=.009
      return
    }
    horizon.set(background)
    mist.color.set(fog)
    mist.density=density
    mats.get('Pacific')!.color.set(sea)
    mats.get('Town')!.color.set(town)
    mats.get('Buildings')!.color.set(buildings)
    mats.get('Palms')!.color.set(palms)
    if(cold){
      mats.get('Drape')!.color.set(buildings)
      mats.get('Paint')!.color.set(road)
      mats.get('Retired')!.color.set(road).multiplyScalar(.56)
      mats.get('SalvageTrim')!.color.set(road).multiplyScalar(.60)
      mats.get('Glass')!.color.set(0x597883)
    }
    asphalt.color.set(road)
  }

  function update(distance:number) {
    for (let i=0; i<strips.length; ++i) {
      const trigger = start + (i+1)*section + 14
      strips[i].position.z = distance - length*Math.ceil((distance-trigger)/length)
    }
    // The doubled period prevents mirror parity flipping at a tile boundary.
    if(map)map.offset.y = cold ? -(distance/19 % 2) : -(distance*.137 % 1)
    clock.value=distance/6.35
    for (const wheel of wheels) wheel.rotation.x = -distance/.374
  }
  setChapter(0)
  update(0)
  return {truck:pickup,update,setChapter}
}
