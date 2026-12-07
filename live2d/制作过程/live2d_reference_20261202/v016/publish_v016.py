from pathlib import Path
import hashlib
import shutil

repo=Path(r"I:/工作项目/shellstrom2/ShellStorm2")
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v016")
work=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v016")
art=repo/"art_source/characters/live2d_reference_study"
saved=backup/"original_tree/art_source/characters/live2d_reference_study"
saved.mkdir(exist_ok=True,parents=True)
old_names=("live2d_reference_puppet_v015.blend","live2d_reference_atlas_v015.png")
assert all((art/n).is_file() and not (saved/n).exists() for n in old_names)
assert (art/"live2d_reference_puppet_v016.blend").is_file() and (art/"live2d_reference_atlas_v016.png").is_file()
for name in old_names:
    src=art/name
    ref=hashlib.sha256(src.read_bytes()).hexdigest()
    shutil.move(str(src),str(saved/name))
    assert hashlib.sha256((saved/name).read_bytes()).hexdigest()==ref

dev=repo/"docs/v0.1/development"
db=backup/"before_edits/docs"
db.mkdir(exist_ok=True,parents=True)
history=dev/"2026-12-03_live2d_reference_puppet_v015.md"
log=dev/"CHANGELOG.md"
fresh=dev/"2026-12-03_live2d_reference_puppet_v016.md"
assert not fresh.exists()
for p in (history,log):
    shutil.copy2(p,db/p.name)
old=history.read_text("utf-8-sig")
old=old.replace("[透明图集](../../../art_source/characters/live2d_reference_study/live2d_reference_atlas_v015.png)","v015 透明图集")
old=old.replace("[Blender v015](../../../art_source/characters/live2d_reference_study/live2d_reference_puppet_v015.blend)","Blender v015 ")
history.write_text(old.rstrip()+"\n\n当前重绘版图集和模型见 [v016](2026-12-03_live2d_reference_puppet_v016.md)。\n",encoding="utf8")
fresh.write_text((work/"note_source.txt").read_text("utf-8-sig").strip()+"\n",encoding="utf8")
before=log.read_bytes()
eol=b"\r\n" if b"\r\n" in before[:4000] else b"\n"
prefix=(work/"changelog_entry.txt").read_text("utf-8-sig").strip().encode("utf8").replace(b"\n",eol)+2*eol
bom=b"\xef\xbb\xbf"
log.write_bytes(bom+prefix+before[len(bom):] if before.startswith(bom) else prefix+before)

