// Print Blender-space samples for blend.py. Match tests/frost-city.mjs,
// including the 60 Hz simulation and the review-only push along the view axis.
import * as T from 'three'
import { Run } from '../../../src/game.ts'
import { chase } from '../../../src/chase.ts'

const fps = 24
const controls = new Map([[24,-1],[72,1],[108,1],[156,-1]])
let seed = 1248
const run = new Run(0, 1, 1, () => (seed = (Math.imul(seed,1664525) + 1013904223) >>> 0) / 2**32)
run.rail.step(-1, 0, 1/60)
run.travel = run.destination = run.lane = run.x = 0
const camera = new T.PerspectiveCamera(42, 16/9, .1, 600)
const truck = new T.Group()
const up = new T.Quaternion().setFromAxisAngle(new T.Vector3(1,0,0), Math.PI/2)
const inverse = up.clone().invert()
const position = p => [p.x - run.x, -p.z, p.y]
function rotation(q, lens = false) {
  // Three and Blender cameras both look down local -Z. Mesh axes also rotate.
  const b = up.clone().multiply(q)
  if (!lens) b.multiply(inverse)
  return [b.w, b.x, b.y, b.z]
}

const frames = []
let tick = 0
for (let i = 0; i < fps * 12; i++) {
  if (controls.has(i)) run.move(controls.get(i))
  while (tick < Math.floor(i * 60/fps)) {
    run.step(1/60)
    tick++
  }
  run.events.length = 0
  const rider = chase(camera, truck, run.time, run)
  const ease = (a,b) => T.MathUtils.smoothstep(i,a,b)
  camera.translateZ(-.55 * (ease(184,220) - ease(236,272)))
  // Keep the landscape crop and off-axis projection in Blender's 36 mm gate.
  const m = camera.projectionMatrix.elements
  frames.push({
    road: [run.x, run.distance, 0],
    eye: position(camera.position), rotation: rotation(camera.quaternion, true),
    lens: 18*m[0], shift_x: m[8]/2, shift_y: m[9]/(2*camera.aspect),
    truck: position(truck.position), suspension: rotation(truck.quaternion),
    mount: position(rider), orientation: rotation(rider.rotation), scale: rider.scale,
  })
}
console.log(JSON.stringify({fps, speed:run.course.speed, frames}))
