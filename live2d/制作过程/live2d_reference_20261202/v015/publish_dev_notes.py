from pathlib import Path
import hashlib
import shutil

repo=Path(r"I:/工作项目/shellstrom2/ShellStorm2")
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v015")
work=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v015")
scope=repo/"art_source/characters/live2d_reference_study"
staging=backup/"original_tree/art_source/characters/live2d_reference_study"
staging.mkdir(exist_ok=True,parents=True)
old=scope/"live2d_reference_puppet_v014.blend"
new=scope/"live2d_reference_puppet_v015.blend"
assert old.is_file() and new.is_file()
saved=staging/old.name
assert not saved.exists()
fingerprint=hashlib.sha256(old.read_bytes()).hexdigest()
shutil.move(str(old),str(saved))
assert hashlib.sha256(saved.read_bytes()).hexdigest()==fingerprint
dev=repo/"docs/v0.1/development"
dev_backup=backup/"before_edits/docs"
dev_backup.mkdir(exist_ok=True,parents=True)
last_note=dev/"2026-12-03_live2d_reference_puppet_v014.md"
next_note=dev/"2026-12-03_live2d_reference_puppet_v015.md"
log=dev/"CHANGELOG.md"
assert not next_note.exists()
for p in (last_note,log):
    shutil.copy2(p,dev_backup/p.name)
t=last_note.read_text("utf-8-sig")
t=t.replace("[Blender v014](../../../art_source/characters/live2d_reference_study/live2d_reference_puppet_v014.blend)","Blender v014 ")
last_note.write_text(t.rstrip()+"\n\n当前 Blender 母版更新至 [v015](2026-12-03_live2d_reference_puppet_v015.md)，PSD 继续用作分层源。\n",encoding="utf8")
next_note.write_text((work/"note_source.txt").read_text("utf-8-sig").strip()+"\n",encoding="utf8")
before=log.read_bytes()
eol=b"\r\n" if b"\r\n" in before[:4000] else b"\n"
head=(work/"changelog_entry.txt").read_text("utf-8-sig").strip().encode("utf8").replace(b"\n",eol)+eol*2
bom=b"\xef\xbb\xbf"
log.write_bytes(bom+head+before[len(bom):] if before.startswith(bom) else head+before)

