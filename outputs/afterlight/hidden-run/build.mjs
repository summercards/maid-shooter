import {build} from "esbuild";
import {readFile,writeFile} from "node:fs/promises";
const read=name=>readFile(name,'utf8');
const js=await build({
  entryPoints:['src/main.js'], target:'es2022', bundle:true, minify:true,
  format:'iife',write:false,charset:'utf8',legalComments:'none'
});
const readCSS=await read('src/look.css')+'\n'+await read('src/race.css'),license=(await read('../node_modules/three/LICENSE'))+'\nRapier 3D, Dimforge contributors, Apache-2.0\n'+(await read('../node_modules/playwright/LICENSE'));
const html=(await read('src/shell.html'))
  .replace('/* STYLES */',()=>readCSS)
  .replace('/* SCRIPT */',()=>('/*!\n'+license+'\n*/\n'+js.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')));
await writeFile('Afterlight-Secret-Race.html',html.replace('<html lang=', '<html data-race lang=').replace('<title>余晖 · AFTERLIGHT','<title>余晖 · 逆向通道'));
console.log('Afterlight-Secret-Race.html', Math.round(Buffer.byteLength(html)/1024),'KiB');

