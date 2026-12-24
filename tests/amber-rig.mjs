// Run from the project root: node tests/amber-rig.mjs
// Pass --baseline to self-test against an unmodified Stage03 release.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { gzipSync, gunzipSync } from 'node:zlib'
import { chromium } from 'playwright-core'
import { build } from 'vite'

const stage = 'live2d/Characters/Amber/Stage03'
const source = name => readFileSync(stage + '/' + name)
const live = name => readFileSync('public/riders/amber-' + name)
const clips = {
  Idle_Left:37, Idle_Back:37, Idle_Right:37,
  Fire_Left:12, Fire_Back:12, Fire_Right:12,
  Turn_Left_Back:55, Turn_Back_Right:55, Settle_Left:35, Settle_Right:35,
}
const baseline = process.argv.includes('--baseline')
const original = source('Export/Amber_Base.glb')
const current = gunzipSync(live('model.glb.gz'))

// Only the two colour PNGs may change. Validate all other buffer contents
// independently of their offsets, which shift when the PNG lengths change.
function inspect(glb) {
  assert.equal(glb.toString('ascii',0,4),'glTF')
  assert.equal(glb.readUInt32LE(8),glb.length)
  const end = 20 + glb.readUInt32LE(12)
  const doc = JSON.parse(glb.toString('utf8',20,end))
  const atlas = doc.images.filter(image=>/^Amber_[12]_Color$/.test(image.name))
  assert.equal(atlas.length,2)
  assert.equal(doc.buffers.length,1)
  assert.ok(Math.abs(doc.buffers[0].byteLength - (glb.length-end-8))<=3)
  delete doc.buffers[0].byteLength
  for (const [i,view] of doc.bufferViews.entries()) {
    const offset = end+8+(view.byteOffset??0)
    const bytes = glb.subarray(offset,offset+view.byteLength)
    assert.equal(bytes.length,view.byteLength)
    delete view.byteOffset
    if (atlas.some(image=>image.bufferView===i)) delete view.byteLength
    else view.hash = createHash('sha256').update(bytes).digest('hex')
  }
  return doc
}
const reference = inspect(original)
assert.deepEqual(inspect(current),reference,'Unexpected change outside colour textures')
for (const clip of Object.keys(clips))
  assert.ok(gunzipSync(live(clip+'.fbx.gz')).equals(source('Export/'+clip+'.fbx')),clip)
assert.ok(live('coverage.png').equals(source('Textures/Amber_Coverage.png')))
// Pre-repaint shape drivers and part order from tools/riders/rig.py.
assert.equal(createHash('sha256').update(live('rig.json')).digest('hex'),
  '154105ca19c44eff983ac69ce0ffa1a44ea224f42702141007fcb1514c2c8389')

// Bundle the game's real loader and pose evaluator without writing to dist.
const [bundle] = await build({
  configFile:false, logLevel:'error',
  build:{write:false, minify:false, lib:{entry:'src/rider.ts',name:'AmberProbe',formats:['iife']}},
  plugins:[{name:'expose-amber-rig', enforce:'pre', transform(code,id) {
    if (id.endsWith('/src/rider.ts')) return code+'\nexport {loadRider}\nexport {Vector3} from "three"'
  }}],
})
const browser = await chromium.launch({channel:'chrome'})
try {
  const page = await browser.newPage()
  let useSource = true
  await page.route('**/*', route => {
    const path = new URL(route.request().url()).pathname
    if (path==='/') return route.fulfill({contentType:'text/html',body:'<!doctype html>'})
    const file = /^\/riders\/amber-([\w.]+)$/.exec(path)?.[1]
    if (!file) return route.abort()
    const body = file==='model.glb.gz' && useSource ? gzipSync(original) : live(file)
    const contentType = file.endsWith('.png')?'image/png':file.endsWith('.json')?'application/json':'application/octet-stream'
    return route.fulfill({contentType,body})
  })
  await page.goto('http://amber.test/')
  await page.addScriptTag({content:bundle.output[0].code})
  await page.evaluate(async()=>{window.before = await AmberProbe.loadRider('amber')})
  useSource = false
  const result = await page.evaluate(async clips=>{
    const after = await AmberProbe.loadRider('amber')
    const meshes = rider => rider.body.children.filter(o=>o.isSkinnedMesh)
    const a = meshes(window.before), b = meshes(after)
    const check = (value,message) => { if (!value) throw Error(message) }
    check(a.length===b.length && a.length>0,'Missing skinned meshes')
    const canvas = document.createElement('canvas')
    const ctx = canvas.getContext('2d',{willReadFrequently:true})
    function pixels(list,material) {
      const name = material==='M00_LeftBack' ? 'AM_L_Prop' : 'AM_R_Prop'
      const image = list.find(m=>m.userData.name===name).material.map.image
      canvas.width = image.width
      canvas.height = image.height
      check(image.width===1024 && image.height===1024,material+' size')
      ctx.drawImage(image,0,0)
      return ctx.getImageData(0,0,image.width,image.height).data
    }
    const changed = {}
    for (const material of ['M00_LeftBack','M01_Right']) {
      const src = pixels(a,material), dst = pixels(b,material)
      let count = 0
      for (let i=0;i<src.length;i+=4) {
        check(src[i+3]===dst[i+3],material+' alpha')
        if (src[i+3] && (src[i]!==dst[i] || src[i+1]!==dst[i+1] || src[i+2]!==dst[i+2])) count++
      }
      changed[material] = count
    }
    const p = new AmberProbe.Vector3(), q = new AmberProbe.Vector3()
    const bones = a[0].skeleton.bones, otherBones = b[0].skeleton.bones
    let frames=0,vertices=0,maxDelta=0
    const seen = new Set()
    for (const [index,[clip,length]] of Object.entries(clips).entries()) {
      for (let frame=0;frame<length;frame++) {
        // The three idle clips include one extra interpolation interval.
        const time = frame/(index<3 ? length : length-1)
        for (const rider of [window.before,after]) {
          rider.pose(index,time)
          rider.body.updateMatrixWorld(true)
        }
        const label = clip+' frame '+(frame+1)
        for (let i=0;i<bones.length;i++) {
          const left=bones[i].matrixWorld, right=otherBones[i].matrixWorld
          check(left.equals(right) && left.elements.every(Number.isFinite),label+' '+bones[i].name)
        }
        for (let i=0;i<a.length;i++) {
          const src = a[i], dst = b[i]
          const name = src.userData.name
          check(name===dst.userData.name && src.visible===dst.visible,label+' visibility '+name)
          if (!src.visible) continue
          seen.add(name)
          const colors = src.geometry.attributes.color, next = dst.geometry.attributes.color
          for (let j=0;j<colors.count;j++) {
            if (colors.getW(j)!==next.getW(j)) throw Error(label+' coverage '+name)
            src.getVertexPosition(j,p).applyMatrix4(src.matrixWorld)
            dst.getVertexPosition(j,q).applyMatrix4(dst.matrixWorld)
            maxDelta=Math.max(maxDelta,p.distanceTo(q))
            vertices++
          }
          check(maxDelta===0,label+' displacement '+name)
        }
        frames++
      }
    }
    for (const side of ['L','R']) {
      for (const part of ['Shoe.L','Shoe.R','Prop']) check(seen.has('AM_'+side+'_'+part),side+' '+part)
      check(seen.has('Pulse.'+side),side+' muzzle flash')
    }
    window.before.dispose()
    after.dispose()
    return {changed,frames,bones:bones.length,meshes:a.length,visibleMeshes:seen.size,vertices,maxDelta}
  },clips)
  assert.equal(result.frames,327)
  assert.equal(result.bones,reference.skins[0].joints.length)
  assert.equal(result.meshes,reference.meshes.length)
  for (const [name,n] of Object.entries(result.changed)) assert.equal(n===0,baseline,name+' changed pixels: '+n)
  console.log('Amber Stage03 comparison passed',JSON.stringify(result))
} finally {
  await browser.close()
}
