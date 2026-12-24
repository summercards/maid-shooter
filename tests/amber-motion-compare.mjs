// node tests/amber-motion-compare.mjs [before.mp4 after.mp4 comparison.mp4]
// Inputs are the matched 1280x720 movies from amber-dialogue.mjs.
// A 60 fps input gets sampled at the end of each 1/30 s game tick.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {access, mkdir} from 'node:fs/promises'
import {dirname, resolve} from 'node:path'

const args = process.argv.slice(2)
assert.ok(!args.length || args.length === 3, 'Specify both captures and the comparison output, or omit all three.')
const [before, after, output] = (args.length ? args : [
  'releases/女仆射击-2.7-琥珀出场.mp4',
  'releases/女仆射击-2.8-琥珀出场.mp4',
  'releases/女仆射击-2.8-出场动作对比.mp4'
]).map(file => resolve(file))
assert.ok(output !== before && output !== after, 'Refusing to replace an input movie.')
const font = process.env.AMBER_FONT || '/System/Library/Fonts/STHeiti Medium.ttc'
await Promise.all([before, after, font].map(file => access(file)))
await mkdir(dirname(output), {recursive:true})

// Match the dialogue timeline by frame index. Each reply includes the whole idle hold.
// Stack before retiming so even the repeated frames at half speed stay in sync.
const fps = 30, driver = 75, reply = 145, count = 3, entrance = 60
const pair = driver + reply, normal = reply * count, total = normal + 2 * count * entrance
const ink = '0x191525', white = '0xfff6e6', amber = '0xffb331'
const prepare = "fps=30:round=down,trim=end_frame=" + pair * count +
  ",select='gte(mod(n," + pair + ")," + driver + ")',settb=1/30,setpts=N,crop=632:654:0:0"
const graph = [
  '[0:v]' + prepare + ',pad=648:654:0:0:' + ink + '[a]',
  '[1:v]' + prepare + '[b]',
  '[a][b]hstack=shortest=1,split[full][replay]',
  "[replay]select='lt(mod(n," + reply + ")," + entrance + ")',setpts=2*N," +
    'tpad=stop=1:stop_mode=clone,fps=30,trim=end_frame=' + 2 * count * entrance + '[slow]',
  '[full][slow]concat=n=2:v=1:a=0,settb=1/30,setpts=N,pad=1280:720:0:66:' + ink
]
const labels = []
function box(x,y,w,h,color) {
  labels.push('drawbox=x='+x+':y='+y+':w='+w+':h='+h+':color='+color+':t=fill')
}
function text(title, x, y, size, color, when) {
  labels.push("drawtext=fontfile='"+font+"':text='"+title+"':fontsize="+size+
    ':fontcolor='+color+':x='+x+'-tw/2:y='+y+"-th/2"+(when ? ":enable='"+when+"'" : ''))
}
for (const offset of [0,648]) {
  const color = offset ? amber : white
  text(offset ? '新版  2.8' : '原版  2.7', offset+316, 31, 28, color)
  box(offset, 62, 632, 4, color)
  // The counter covers the remaining speech pointer at the right of each crop.
  box(offset+550, 356, 82, 68, ink)
  box(offset+550, 356, 4, 68, color)
  for (let i=0; i<count; i++) {
    const first = i*reply, slow = normal + i*entrance*2
    text((i+1)+' / '+count, offset+594, 389, 21, color,
      'between(n,'+first+','+(first+reply-1)+')+between(n,'+slow+','+(slow+entrance*2-1)+')')
  }
}
box(564, 11, 152, 40, amber)
text('原速  1×', 640, 30, 21, ink, 'lt(n,'+normal+')')
text('慢放  0.5×', 640, 30, 21, ink, 'gte(n,'+normal+')')
const progress = execFileSync('ffmpeg',[
  '-v','error','-nostats','-progress','pipe:1','-y','-i',before,'-i',after,
  '-filter_complex', graph.join(';')+','+labels.join(',')+'[compare]', '-map','[compare]','-an',
  '-r',String(fps),'-c:v','libx264','-threads','4','-preset','veryfast','-crf','15',
  '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
  '-movflags','+faststart',output
],{encoding:'utf8',stdio:['ignore','pipe','inherit']})
const frames = Number([...progress.matchAll(/^frame=(\d+)/gm)].at(-1)?.[1])
assert.equal(frames, total, 'Unexpected frame count. Verify the source recordings and dialogue timing.')
console.log(output, frames+' frames, '+frames/fps+' s')
