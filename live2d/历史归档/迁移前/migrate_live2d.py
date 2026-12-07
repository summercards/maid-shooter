from pathlib import Path
import hashlib
import json
import os
import re
import shutil

old_repo=Path(r"I:/工作项目/shellstrom2/ShellStorm2")
old_work=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202")
old_backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup")
target=Path(r"I:/工作项目/女仆射击/live2d")
old_art=old_repo/"art_source/characters/live2d_reference_study"
old_docs=old_repo/"docs/v0.1/development"
record_dir=target/"历史归档/迁移前"
history=target/"历史归档"
production=target/"制作过程"
project_notes=target/"制作记录"
references=target/"参考素材"

# Only these project paths are eligible to move. Avoid following redirects
# outside the explicitly named source and destination directories.
for d in (old_repo,old_work,old_backup,target,old_art,old_docs):
    assert d.exists() and d.resolve(strict=True)==d.absolute(), d
for d in (history,production,project_notes,references):
    assert d.parent.resolve(strict=True)==target.resolve(strict=True),d
    d.mkdir(exist_ok=True)
    assert d.resolve(strict=True).is_relative_to(target),d

package=[]
art_items=sorted(old_art.iterdir())
assert any(f.name=="live2d_reference_puppet_v022.blend" for f in art_items)
assert all(f.is_file() or f.name=="skirt_parts_v017" for f in art_items)
for p in art_items:
    package.append(("制作源",p,target/p.name))
package.append(("制作过程",old_work,production/old_work.name))
arc_pattern=re.compile(r"2026-12-(?:02|03|04)_live2d_reference(?:_v\d+)?$")
archives=[p for p in sorted(old_backup.iterdir()) if p.is_dir() and arc_pattern.fullmatch(p.name)]
assert len(archives)>=10
package.extend(("历史版本",p,history/p.name) for p in archives)
notes=sorted(old_docs.glob("*_live2d_reference_puppet*.md"))
assert any(p.name=="2026-12-04_live2d_reference_puppet_v022.md" for p in notes)
package.extend(("制作记录",p,project_notes/p.name) for p in notes)
for kind,src,dst in package:
    assert src.exists() and src.resolve(strict=True)==src.absolute(),src
    assert src.drive==dst.drive==target.drive and dst.parent.resolve(strict=True).is_relative_to(target),dst
    assert not dst.exists(),dst

def checksum(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

important=[p for p in art_items if p.is_file()]+list((old_art/"skirt_parts_v017").glob("*.png"))
core={str(f.relative_to(old_art)):{"bytes":f.stat().st_size,"sha256":checksum(f)} for f in important}
capture=json.loads((record_dir/"live_capture.json").read_text("utf8"))
assert not capture["dirty"]
assert core["live2d_reference_puppet_v022.blend"]["sha256"]==capture["source_sha256"]
refsource={
    "角色原画.png": r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-dcc84f93-5e9b-4827-82cc-af3f641db8e8.png",
    "腰臀拆分原画.jpg":r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-4bbc172b-7b4e-472c-993f-5442fae45d50.jpg",
    "酒红外裙原画.png":r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-477208d2-7220-4151-be91-4446ebfd14e8.png",
    "白色衬裙原画.png":r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-e03529a9-cf9e-4a04-a0a1-3699eca1ba27.png",
    "抬裙峰值参考.png":r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-f6c33f5f-4640-4992-aeb9-ccc34d53cf95.png",
    "exp_4v10a_00273-audio.mp4":r"C:/Users/zhuangmenghong/Desktop/exp_4v10a_00273-audio.mp4",
}
copied={}
for name,loc in refsource.items():
    p=Path(loc)
    f=references/name
    assert p.is_file() and not f.exists(),(p,f)
    shutil.copy2(p,f)
    digest=checksum(f)
    assert digest==checksum(p),f
    copied[name]={"sha256":digest,"bytes":f.stat().st_size}
plan={"target":str(target),"current_assets":core,"reference_copies":copied,
      "moves":[{"class":k,"from":str(p),"to":str(q.relative_to(target))} for k,p,q in package]}
journal=record_dir/"migration_plan.json"
journal.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

renamed=[]
try:
    for kind,src,dst in package:
        src.rename(dst)
        renamed.append((src,dst))
        assert dst.exists() and not src.exists(),(src,dst)
    for rel,entry in core.items():
        f=target/rel
        assert f.stat().st_size==entry["bytes"] and checksum(f)==entry["sha256"],f
    old_art.rmdir()
except Exception:
    old_art.mkdir(exist_ok=True)
    for source,sink in reversed(renamed):
        if sink.exists() and not source.exists():
            sink.rename(source)
    raise
(record_dir/"migration_complete.json").write_text(json.dumps(
    {"moves":len(package),"historical_version_directories":len(archives),"notes":len(notes),
     "core_verified":len(core),"current_master":str(target/"live2d_reference_puppet_v022.blend")},
    ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps({"moves":len(package),"archives":len(archives),"notes":len(notes),"core_hashes":len(core),
                  "references":len(copied)},ensure_ascii=True))

