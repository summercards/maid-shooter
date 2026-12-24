import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { closeIdle, idleFrames, idleKnee } from '../src/idle.ts'
import idleSource from './idle-source.json' with {type:'json'}
import { AnimationMixer, LoopOnce, Vector3, PropertyBinding } from 'three'
import { FBXLoader } from 'three/addons/loaders/FBXLoader.js'

const motions = {
  Idle_Left:37, Idle_Back:37, Idle_Right:37,
  Fire_Left:12, Fire_Back:12, Fire_Right:12,
  Turn_Left_Back:55, Turn_Back_Right:55, Settle_Left:35, Settle_Right:35,
}
for (const id of ['rose','amber','rosalia']) {
  test(id+' has all FBX keys and a compatible skinned model',()=>{
    const read = name=>gunzipSync(readFileSync('public/riders/'+id+'-'+name+'.gz'))
    const glb=read('model.glb')
    const doc=JSON.parse(glb.toString('utf8',20,20+glb.readUInt32LE(12)))
    const joints=doc.skins[0].joints.map(index=>PropertyBinding.sanitizeNodeName(doc.nodes[index].name))
    assert.equal(new Set(joints).size,joints.length)
    for(const [name,count] of Object.entries(motions)){
      const raw=read(name+'.fbx')
      const rig=new FBXLoader().parse(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.length),'')
      const bones=new Set()
      rig.traverse(o=>{if(o.isBone)bones.add(o.name)})
      assert.deepEqual(bones,new Set(joints))
      const clip=rig.animations[0]
      assert.equal(Math.round(clip.duration*24),count)
      if(id==='rose' && name.startsWith('Idle_')){
        const reference=idleSource[name.slice(5)]
        closeIdle(clip)
        const mixer=new AnimationMixer(rig)
        const action=mixer.clipAction(clip).setLoop(LoopOnce,1).play()
        action.paused=true
        for(let i=0;i<=idleFrames;i++){
          action.time=(i+1)/24
          mixer.update(0)
          const points=['Hips','ShinL','ShinR','FootL','FootR'].flatMap(n=>
            rig.getObjectByName(n).getWorldPosition(new Vector3()).multiplyScalar(.01).toArray())
          points.forEach((v,j)=>assert.ok(Math.abs(v-reference[i%idleFrames][j])<1e-6,name+' frame '+(i+1)))
        }
      }
      const timeline=clip.tracks.find(t=>t.name==='Hips.position').times
      assert.equal(timeline.length,count+Number(id==='rose' && name.startsWith('Idle_')))
      for(const [index,t] of timeline.entries())assert.ok(Math.abs(t*24-index-1)<.0001)
    }
  })
}

test('Idle knee correction stays on the idle curve through the loop',()=>{
  for(let i=0;i<idleFrames*4;i++){
    assert.ok(Math.abs(idleKnee(i/4)-idleKnee((i+1)/4))<.0011)
  }
  assert.equal(idleKnee(37),idleKnee(0))
})
