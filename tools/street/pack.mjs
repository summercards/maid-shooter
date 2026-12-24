/** From repo root, run after extract.py, with a single argument pointing at its output folder. */
import { gunzipSync } from 'node:zlib'
import { readFileSync, mkdirSync, existsSync } from 'node:fs'
import { resolve, join } from 'node:path'
import { Document, NodeIO } from '@gltf-transform/core'
import { EXTMeshoptCompression, EXTTextureWebP, KHRMeshQuantization, KHRMaterialsUnlit } from '@gltf-transform/extensions'
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'

const folder = resolve(process.argv[2])
const input = JSON.parse(gunzipSync(readFileSync(join(folder, 'meshes.json.gz'))))
await Promise.all([MeshoptEncoder.ready,MeshoptDecoder.ready])
const io = new NodeIO()
  .registerExtensions([EXTMeshoptCompression,EXTTextureWebP,KHRMeshQuantization,KHRMaterialsUnlit])
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const doc = new Document()
const scene = doc.createScene('Coast')
const buffer = doc.createBuffer()
doc.createExtension(EXTMeshoptCompression).setRequired(true)
doc.createExtension(EXTTextureWebP).setRequired(true)
doc.createExtension(KHRMeshQuantization).setRequired(true)
const unlit = doc.createExtension(KHRMaterialsUnlit)
const groups = new Map()
const materials = new Map()
const textures = new Map()
function texture(name) {
  const file = join(folder, name + '.webp')
  if (!existsSync(file)) return null
  if (!textures.has(name)) {
    const tex = doc.createTexture(name).setImage(readFileSync(file)).setMimeType('image/webp')
    textures.set(name, tex)
  }
  return textures.get(name)
}
function material(name) {
  if (!materials.has(name)) {
    const mat = doc.createMaterial(name).setDoubleSided(true).setMetallicFactor(0)
    const atlas = ({ Tint:'Glass', Bed:'Top', Hub:'Side' })[name] ?? name
    mat.setBaseColorTexture(texture(atlas))
    if (['Top','Side'].includes(atlas)) {
      mat.setNormalTexture(texture(atlas+'Normal')).setRoughnessFactor(name === 'Bed' ? .54 : .36).setMetallicFactor(.14)
    } else if (!['Trim','Tint','Retired','Paint'].includes(name)) {
      mat.setExtension('KHR_materials_unlit',unlit.createUnlit())
    }
    if (['Palms','Buildings','Town'].includes(name)) mat.setAlphaMode('MASK').setAlphaCutoff(.34)
    if (name === 'Contact') mat.setAlphaMode('BLEND')
    materials.set(name, mat)
  }
  return materials.get(name)
}
const accessor = (type,array,normalized=false) => doc.createAccessor()
  .setType(type).setArray(array).setNormalized(normalized).setBuffer(buffer)
for(const b of input.batches) {
  if(!groups.has(b.group)) {
    const group = doc.createNode(b.group)
    if(input.groups[b.group]) group.setTranslation(input.groups[b.group])
    groups.set(b.group,group)
    scene.addChild(group)
  }
  const near = b.group === 'Pickup' || b.group.startsWith('Wheel')
  const grid = near ? 16384 : 2048
  const vertices = Float32Array.from(b.pos,n=>Math.round(n*grid)/grid)
  const primitive = doc.createPrimitive().setMaterial(material(b.name))
    .setIndices(accessor('SCALAR', b.pos.length/3 > 65535 ? new Uint32Array(b.index) : new Uint16Array(b.index)))
    .setAttribute('POSITION',accessor('VEC3',vertices))
  if (b.color.length) primitive.setAttribute('COLOR_0',accessor('VEC3',Uint8Array.from(b.color,c=>Math.round(c*255)),true))
  if (b.norm.length) primitive.setAttribute('NORMAL',accessor('VEC3',Int8Array.from(b.norm,v=>Math.round(v*127)),true))
  if (b.uv.length) primitive.setAttribute('TEXCOORD_0',accessor('VEC2',new Float32Array(b.uv)))
  const name = b.group+'_'+b.name
  const node = doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(primitive))
  groups.get(b.group).addChild(node)
}
mkdirSync('public/street',{recursive:true})
const path = 'public/street/coast.glb'
await io.write(path,doc)
const check = (await io.read(path)).getRoot()
if (check.listMeshes().length !== input.batches.length) throw new Error('Missing meshes')
console.log(path, check.listMeshes().length, 'batches,',check.listTextures().length,'maps')
