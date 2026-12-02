from pathlib import Path
import zipfile,re
root=Path(__file__).parent

def bundle(path):
 html=path.read_text(encoding='utf-8')
 html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(root/'style.css').read_text(encoding='utf-8')+'</style>')
 for name in ['assets.js','audio.js','animation-data.js','animator.js','scene-ambience.js','game.js']:
  pattern=r'<script src="'+re.escape(name)+r'"[^>]*></script>'
  if re.search(pattern,html):
   code=(root/name).read_text(encoding='utf-8')
   html=re.sub(pattern,lambda m:'<script>'+code+'</script>',html)
 return html

html=bundle(root/'index.html')
for name in ['Lunaire.html','Lunaire-v3.html']:
 out=root.parent/name;out.write_text(html,encoding='utf-8');print('Built',name,out.stat().st_size)
preview=root.parent/'Noelle-animation-preview.html'
preview.write_text(bundle(root/'animation-preview.html'),encoding='utf-8')
(root.parent/'Lunaire-atmosphere-preview.html').write_text(bundle(root/'atmosphere-preview.html'),encoding='utf-8')
with zipfile.ZipFile(root.parent/'Lunaire-source.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ['index.html','style.css','game.js','audio.js','assets.js','animation-data.js','animator.js','scene-ambience.js','atmosphere-preview.html','animation-preview.html','build.py','prepare_assets.py','bake_animations.py']:
  z.write(root/name,'lunaire/'+name)
 for p in (root/'assets').rglob('*'):
  if p.is_file():z.write(p,'lunaire/'+p.relative_to(root).as_posix())
with zipfile.ZipFile(root.parent/'Noelle-animation-assets.zip','w',zipfile.ZIP_DEFLATED) as z:
 for sub in ['noelle-v2','noelle-8dir']:
  for p in (root/'assets'/sub).iterdir():
   if p.is_file():z.write(p,sub+'/'+p.name)
 for name in ['animator.js','bake_animations.py','prepare_assets.py']:
  z.write(root/name,name)
print('Built standalone animation preview and downloadable atlas pack')
