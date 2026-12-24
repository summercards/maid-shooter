import { asset } from './resource'
import * as THREE from 'three'

export interface HordeEnemy {
  id: number
  kind: number
  x: number
  z: number
  y?: number
  height?: number
  pace?: number
  arrival?: number
  boss?: boolean
  hit?: number
  death?: number
  lunge?: number
}

// Blender encodes a texture index, a tight UV region, the foot offset and the
// signed dimensions of each individual pose. Width changes sign on stride 2.
type Pose = [sheet: number, u: number, v: number, du: number, dv: number,
  sway: number, lift: number, width: number, height: number]

const shader = {
  vertexShader: /* glsl */ `
    attribute vec4 foot;
    attribute vec4 shape;
    attribute vec4 region;
    attribute vec4 feedback;
    varying vec2 vUv;
    varying vec4 vState;
    varying float vFog;

    void main() {
      vec3 p = foot.xyz;
      float atlas = shape.w;
      if (position.z == 0.) {
        // Horizontal shadow. Move the feet, shadow and recoil together.
        p.xz += vec2(position.x, -position.y * .68) * foot.w;
        vUv = uv;
        atlas = 5.;
      } else {
        // Keep the card vertical, yaw it towards the tracking camera.
        vec2 right = normalize(vec2(viewMatrix[0].x, viewMatrix[2].x));
        p.xz += right * (position.x * abs(shape.x) + feedback.w * uv.y);
        p.y += shape.z + uv.y * shape.y;
        vUv = region.xy + vec2(shape.x < 0. ? 1. - uv.x : uv.x, uv.y) * region.zw;
      }
      vec4 eye = viewMatrix * vec4(p, 1.);
      vFog = clamp((-eye.z - 10.) * .005, 0., .50);
      vState = vec4(atlas, feedback.xyz);
      gl_Position = projectionMatrix * eye;
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D maps[6];
    varying vec2 vUv;
    varying vec4 vState;
    varying float vFog;

    // Constant sampler indices also work on mobile drivers.
    vec4 sprite(float index) {
      if (index < .5) return texture2D(maps[0], vUv);
      if (index < 1.5) return texture2D(maps[1], vUv);
      if (index < 2.5) return texture2D(maps[2], vUv);
      if (index < 3.5) return texture2D(maps[3], vUv);
      if (index < 4.5) return texture2D(maps[4], vUv);
      return texture2D(maps[5], vUv);
    }

    void main() {
      vec4 texel = sprite(vState.x);
      if (vState.x < 4.5) {
        if (texel.a < .09) discard;
        texel.rgb *= 1.03;
        texel.rgb = mix(texel.rgb, vec3(.39, .195, .24), vFog);
        texel.rgb += vState.z * vec3(.16, .004, .003);
        texel.rgb = mix(texel.rgb, vec3(1., .95, .73), .34 * vState.y);
      }
      texel.a *= vState.w;
      if (texel.a < .015) discard;
      gl_FragColor = texel;
      #include <colorspace_fragment>
    }
  `,
}

function buildGeometry(capacity: number) {
  const geometry = new THREE.InstancedBufferGeometry()
  // Two quads per instance, one for ground contact and one for the actor.
  geometry.setIndex([0,1,2,2,3,0, 4,5,6,6,7,4])
  geometry.setAttribute('position', new THREE.Float32BufferAttribute([
    -.5,-.5,0, .5,-.5,0, .5,.5,0, -.5,.5,0,
    -.5,-.5,1, .5,-.5,1, .5,.5,1, -.5,.5,1,
  ], 3))
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute([
    0,0, 1,0, 1,1, 0,1, 0,0, 1,0, 1,1, 0,1,
  ], 2))
  function attribute(name: string) {
    const attr = new THREE.InstancedBufferAttribute(new Float32Array(capacity * 4), 4)
    geometry.setAttribute(name, attr.setUsage(THREE.DynamicDrawUsage))
    return attr
  }
  geometry.instanceCount = 0
  return {geometry, foot: attribute('foot'), shape: attribute('shape'),
    region: attribute('region'), feedback: attribute('feedback')}
}

export async function createHorde(scene: THREE.Scene) {
  const loader = new THREE.TextureLoader()
  const paths = ['Motion0.webp', 'Motion1.webp', 'Motion2.webp', 'Motion3.webp', 'Stride.webp', 'contact.png']
  const [poses, maps] = await Promise.all([
    fetch(asset('/horde/poses.json')).then(response => response.json() as Promise<Pose[][]>),
    Promise.all(paths.map(path => loader.loadAsync(asset('/horde/' + path)))),
  ])
  for (const map of maps) map.colorSpace = THREE.SRGBColorSpace
  const heights = poses.map(clip => clip.slice(0, 16).reduce((h, p) => h + p[8] / 16, 0))
  const material = new THREE.ShaderMaterial({
    ...shader,
    uniforms: { maps: { value: maps } },
    transparent: true,
    depthWrite: true,
    toneMapped: false,
  })
  let batch = buildGeometry(64)
  const mesh = new THREE.Mesh(batch.geometry, material)
  mesh.frustumCulled = false
  mesh.renderOrder = 2
  mesh.name = 'V110 • Pursuit'
  scene.add(mesh)

  const ordered: HordeEnemy[] = []
  const direction = new THREE.Vector3()

  function update(enemies: readonly HordeEnemy[], time: number, camera: THREE.Camera, incoming:readonly HordeEnemy[]=[]) {
    const size=enemies.length+incoming.length
    if (size > batch.foot.count) {
      batch.geometry.dispose()
      batch = buildGeometry(size * 2)
      mesh.geometry = batch.geometry
    }
    camera.getWorldDirection(direction)
    ordered.length = 0
    for (const enemy of enemies) ordered.push(enemy)
    for (const enemy of incoming) ordered.push(enemy)
    ordered.sort((a, b) => direction.x * (b.x - a.x) + direction.z * (b.z - a.z))

    const {geometry, foot, shape, region, feedback} = batch
    geometry.instanceCount = ordered.length
    for (let i = 0; i < ordered.length; i++) {
      const e = ordered[i]
      const {kind, death, lunge, hit = 0} = e
      const runFrame = Math.floor(time * 24 * (e.pace ?? 1) + e.id * 7) % 16
      const frame = death !== undefined ? 24 + Math.min(7, Math.floor(death * 8))
        : lunge !== undefined ? 16 + Math.min(7, Math.floor(lunge * 8)) : runFrame
      const [atlas, u, v, du, dv, sway, lift, w, h] = poses[kind][frame]
      const height = e.height ?? 1.8
      const scale = height / heights[kind]
      const fall = death ?? 0
      const fade = (e.arrival??1)*Math.min(1, (1 - fall) * 5)
      const recoil = hit * height * (e.id % 2 ? .035 : -.035)
      foot.setXYZW(i, e.x + sway * scale, e.y ?? .028, e.z, height * (.63 + .54 * fall))
      shape.setXYZW(i, w * scale, h * scale, lift * scale, atlas)
      region.setXYZW(i, u, v, du, dv)
      feedback.setXYZW(i, hit, e.boss ? .9 + .1 * Math.sin(time * 9) : 0, fade, recoil)
    }
    foot.needsUpdate = shape.needsUpdate = region.needsUpdate = feedback.needsUpdate = true
  }

  function dispose() {
    scene.remove(mesh)
    batch.geometry.dispose()
    material.dispose()
    for (const map of maps) map.dispose()
  }

  return {update, dispose}
}
