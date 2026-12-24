/** node tools/street/frostline/pack.mjs INPUT.json OUTPUT.glb */
import { mkdirSync, readFileSync, statSync } from 'node:fs'
import { gunzipSync } from "node:zlib"
import { dirname, resolve } from 'node:path'
import { NodeIO } from '@gltf-transform/core'
import { EXTMeshoptCompression, EXTTextureWebP, KHRMaterialsUnlit, KHRMeshQuantization } from '@gltf-transform/extensions'
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'

const [, , inputFile, outputFile] = process.argv
if (!inputFile || !outputFile) throw new Error('Usage: node tools/street/frostline/pack.mjs INPUT.json OUTPUT.glb')
const coast = resolve(import.meta.dirname, '../../../public/street/coast.glb')
const source = statSync(coast)
const target = statSync(outputFile, { throwIfNoEntry: false })
if (target?.dev === source.dev && target.ino === source.ino) throw new Error('Cannot overwrite coast.glb')
const { batches, tiles = {}, white } = JSON.parse(readFileSync(inputFile, 'utf8'))

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready])
const io = new NodeIO()
  .registerExtensions([EXTMeshoptCompression, EXTTextureWebP, KHRMeshQuantization, KHRMaterialsUnlit])
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const doc = await io.read(coast)
const root = doc.getRoot()
const scene = doc.createScene('FrostlineStreet')
root.setDefaultScene(scene)
const groups = new Map()
function group(name) {
  if (!groups.has(name)) {
    const node = doc.createNode(name)
    groups.set(name, node)
    scene.addChild(node)
  }
  return groups.get(name)
}

// Reuse the original nodes to preserve wheel pivots and all vehicle attributes.
const original = new Map(root.listNodes().map(node => [node.getName(), node]))
function fromCoast(name) {
  if (!original.has(name)) throw new Error('Missing coast node: ' + name)
  return original.get(name)
}
for (const name of ['Pickup', 'WheelLFront', 'WheelLRear', 'WheelRFront', 'WheelRRear']) {
  scene.addChild(fromCoast(name))
}
for (let i = 0; i < 4; i++) {
  const strip = 'Strip' + i
  group(strip).addChild(fromCoast(strip + '_Retired')).addChild(fromCoast(strip + '_Contact'))
  if(original.has(strip+'_Glass'))group(strip).addChild(fromCoast(strip+'_Glass'))
}
group('Frostline')
if (white) group('FrostlineWhite')

// Prune by reference, including shared maps such as Glass needed by Pickup_Tint.
const graph = doc.getGraph()
const retained = new Set([scene])
for (const property of retained) {
  for (const child of graph.listChildren(property)) retained.add(child)
}
for (const property of graph.listChildren(root)) {
  if (!retained.has(property)) property.dispose()
}
const originalMeshes = root.listMeshes().length
const buffer = root.listBuffers()[0]
const unlit = doc.createExtension(KHRMaterialsUnlit)
const materials = new Map()
const textures = new Map()
if (!tiles.Contact) materials.set('Contact', root.listMaterials().find(m => m.getName() === 'Contact'))
function material(name) {
  if (materials.has(name)) return materials.get(name)
  const mat = doc.createMaterial(name).setDoubleSided(true).setMetallicFactor(0)
    .setExtension('KHR_materials_unlit', unlit.createUnlit())
  if (Object.hasOwn(tiles, name) && tiles[name]) {
    const path = resolve(dirname(inputFile), tiles[name])
    if (!textures.has(path)) {
      textures.set(path, doc.createTexture(name).setImage(readFileSync(path)).setMimeType('image/webp'))
    }
    mat.setBaseColorTexture(textures.get(path))
  }
  if (['Palms', 'Town', 'Buildings', 'Drape'].includes(name)) mat.setAlphaMode('MASK').setAlphaCutoff(.4)
  if (['Contact', 'Soft'].includes(name)) mat.setAlphaMode('BLEND')
  materials.set(name, mat)
  return mat
}

const accessor = (type, array, normalized = false) => doc.createAccessor()
  .setType(type).setArray(array).setNormalized(normalized).setBuffer(buffer)
// In coast.glb, the chassis and wheels of the parked cars are part of Paint.
// Restore those faces by their original object membership, never by clipping
// the old road geometry or recolouring the whole neighbourhood.
const refPath=resolve(dirname(inputFile),'references.json.gz')
const refs=JSON.parse(gunzipSync(readFileSync(refPath)))
const trim=doc.createMaterial('SalvageTrim').setDoubleSided(true).setMetallicFactor(0)
for(const [name,b] of Object.entries(refs)){
  const meshName=name+'_SalvageTrim'
  const primitive=doc.createPrimitive().setMaterial(trim)
    .setIndices(accessor('SCALAR',new Uint16Array(b.idx)))
    .setAttribute('POSITION',accessor('VEC3',new Float32Array(b.pos)))
    .setAttribute('NORMAL',accessor('VEC3',new Int8Array(b.normal),true))
    .setAttribute('COLOR_0',accessor('VEC3',new Uint8Array(b.color),true))
  group(name).addChild(doc.createNode(meshName).setMesh(doc.createMesh(meshName).addPrimitive(primitive)))
}
for (const b of batches) {
  const name = b.group + '_' + b.name
  const count = b.pos.length / 3
  if (!Number.isInteger(count) || !count || !b.index.length || b.index.length % 3 ||
      b.index.some(i => !Number.isInteger(i) || i < 0 || i >= count) ||
      (b.uv?.length && b.uv.length !== count * 2) || (b.color?.length && b.color.length !== count * 3)) {
    throw new Error('Invalid triangle batch: ' + name)
  }
  const indices = count > 65535 ? new Uint32Array(b.index) : new Uint16Array(b.index)
  const primitive = doc.createPrimitive().setMaterial(material(b.name))
    .setIndices(accessor('SCALAR', indices))
    .setAttribute('POSITION', accessor('VEC3', new Float32Array(b.pos)))
  if (b.uv?.length) primitive.setAttribute('TEXCOORD_0', accessor('VEC2', new Float32Array(b.uv)))
  if (b.color?.length) {
    const colors = Uint8Array.from(b.color, c => Math.round(c * 255))
    primitive.setAttribute('COLOR_0', accessor('VEC3', colors, true))
  }
  group(b.group).addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(primitive)))
}

mkdirSync(dirname(outputFile), { recursive: true })
await io.write(outputFile, doc)
const check = (await io.read(outputFile)).getRoot()
if (check.listMeshes().length !== originalMeshes + batches.length + Object.keys(refs).length) throw new Error('Missing meshes')
console.log(outputFile, check.listMeshes().length, 'batches,', check.listTextures().length, 'maps')
