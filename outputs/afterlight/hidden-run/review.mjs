import {readFileSync,writeFileSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
const base='review/'
const run=JSON.parse(readFileSync(base+'run.json','utf8'))
const frames=JSON.parse(readFileSync(base+'telemetry.json','utf8'))
let cursor=0
for(const shot of run.log){
 while(cursor<frames.length&&frames[cursor][1]<shot.t-1e-7)cursor++
 if(Math.abs(frames[cursor][1]-shot.t)>1e-7)throw Error(shot.name+' not in stream')
 shot.frame=cursor;shot.seconds=cursor/24
}
const call=(...args)=>execFileSync('ffmpeg',['-v','error','-y',...args],{stdio:'inherit'})
const select=run.log.map(s=>'eq(n\\,'+s.frame+')').join('+')
call('-i',base+'reverse.mp4','-vf','select='+select,'-fps_mode','vfr','-q:v','2','-start_number','0',base+'f%02d.jpg')
writeFileSync(base+'run.json',JSON.stringify(run,null,2))
const list=[1,5,8,13,16,19,23,25,27,32,38,41,45,47,49,51,55,57]
call('-i',base+'f%02d.jpg','-vf','select='+list.map(i=>'eq(n\\,'+i+')').join('+')+',scale=480:270:flags=lanczos,tile=3x6:padding=4:color=0x141519','-frames:v','1','-q:v','2',base+'shots.jpg')
console.log('verified',frames.length,'frames',frames.length/24,'s',run.log.map(s=>[s.name,s.seconds.toFixed(2)]).filter((s,i)=>list.includes(i)))