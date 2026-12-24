// node --experimental-strip-types tools/street/looks.mjs
// Build an independent offline preview. Do not overwrite dist or the approved release.
import {build} from 'vite'
import {execFileSync} from 'node:child_process'
import {mkdtemp, mkdir, rm, copyFile} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {resolve,join} from 'node:path'

const temp=await mkdtemp(join(tmpdir(),'street-preview-'))
const out='playtest-output/looks'
try {
  await mkdir(out,{recursive:true})
  await build({configFile:false,logLevel:'error',build:{outDir:join(temp,'dist')}})
  execFileSync(process.execPath,[resolve('tools/portable.mjs')],{cwd:temp})
  await copyFile(join(temp,'dist','女仆射击.html'),join(out,'drive.html'))
} finally {
  await rm(temp,{recursive:true,force:true})
}
await import('../../tests/looks.mjs')
