// Inline the compiled entry point and assets, including font licences. No
// service worker, local server or network fetch is needed for the HTML file.
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { extname } from 'node:path'

const types={
  '.gz':'application/octet-stream','.ogg':'audio/ogg',
  '.glb':'model/gltf-binary','.webp':'image/webp','.png':'image/png','.json':'application/json',
  '.svg':'image/svg+xml','.woff':'font/woff','.woff2':'font/woff2',
}
const file=path=>readFileSync('dist'+path)
const asText=path=>file(path).toString('utf8')
const inline=path=>'data:'+types[extname(path)]+';base64,'+file(path).toString('base64')

let html=asText('/index.html')
const entry=html.match(/<script type="module" crossorigin src="([^"]+)"><\/script>/)
const style=html.match(/<link rel="stylesheet" crossorigin href="([^"]+)">/)
const css=asText(style[1]).replace(/url\((\/[^)]+)\)/g,(_,path)=>'url('+inline(path)+')')
html=html.replace(entry[0],'')
  .replace(style[0],()=>'<style>'+css+'</style>')
  .replace(/<link rel="preload"[^>]+>/,'')
  .replace('/mark.svg',inline('/mark.svg'))

const scripts=[]
for(const dir of ['street','horde','riders','audio']) {
  for(const name of readdirSync('dist/'+dir).sort()){
    const type=types[extname(name)]
    if(!type) continue
    const path='/'+dir+'/'+name
    scripts.push('<script type="application/octet-stream" id="file:'+path+'" data-mime="'+type+'">'+file(path).toString('base64')+'</script>')
  }
}
for (const path of ['/fonts/OFL.txt','/fonts/Barlow-OFL.txt','/licenses.txt']){
  scripts.push('<script type="text/plain">'+asText(path)+'</script>')
}
const source=asText(entry[1]).replace(/<\/script/gi,'<\\/script')
scripts.push('<script type="module">'+source+'</script>')
html=html.replace('</body>',()=>scripts.join('\n')+'\n</body>')
writeFileSync('dist/女仆射击.html',html)
console.log('Portable build: dist/女仆射击.html ('+(Buffer.byteLength(html)/1048576).toFixed(1)+' MiB)')
