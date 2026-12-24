import test from 'node:test'
import assert from 'node:assert/strict'
import {Run, stages, heroes} from '../src/game.ts'
import {exchange, ending} from '../src/dialogue.ts'

test('All 48 comics fit two lines and keep the radio rescue out of the opening five chapters',()=>{
  const scripts=new Set()
  for(const [stage,course] of stages.entries()){
    for(const roster of [[1,0,0],[1,6,0],[1,0,3],[1,18,17]]) {
      for(const [active,rank] of roster.entries()){
        if(!rank)continue
        const run=new Run(stage,active,rank,()=>.5,roster)
        const comic=exchange(run)
        if(active===0 && !roster[1] && !roster[2])scripts.add(comic.join(''))
        assert.ok([2,4,6].includes(comic.length),course.name)
        const text=comic.join('').replace(/<[^>]+>/g,'')
        if(stage===0){
          assert.match(text,/后视镜/)
          assert.match(text,/冲出僵尸群/)
          assert.match(text,/负数.*正数/)
        }
        if(stage<30)assert.doesNotMatch(text,/求救|救援|救人|救出|接上车|被困|头像/)
        if(stage===30 || stage===36) {
          const role=stage===30?1:2
          if(!roster[role]){
            assert.ok(text.includes(heroes[role].name))
            assert.match(text,/第三道门/)
          }else assert.doesNotMatch(text,/求救|被困|第三道门/)
        }
        for(const bubble of [...comic,...ending(run)]){
          const lines=bubble.replace(/<\/?mark>/g,'').split('<br>')
          assert.equal(lines.length,2)
          assert.ok(lines.every(line=>line.length<=11),bubble)
        }
      }
    }
  }
  assert.equal(scripts.size,48)
})
test('The final exchange changes when a crew member is missing',()=>{
  for(const ranks of [[20,0,0],[20,5,0],[20,0,5],[20,5,5]]){
    const r=new Run(stages.length-1,0,20,()=>.5,ranks)
    const lines=ending(r).join('')
    if(ranks.includes(0))assert.ok(lines.includes(heroes[ranks.indexOf(0)].name))
    else assert.match(lines,/双人券/)
  }
})
