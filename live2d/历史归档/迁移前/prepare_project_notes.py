from pathlib import Path
import hashlib
import json
import re

root=Path(r"I:/工作项目/女仆射击/live2d")
origin=Path(r"I:/工作项目/shellstrom2/ShellStorm2")/"docs/v0.1/development/CHANGELOG.md"
save=root/"历史归档/迁移前"
assert (save/"migration_complete.json").is_file()
area=root/"制作记录"
docs=sorted(area.glob("*_live2d_reference_puppet*.md"))
ids={v.name for v in docs}
assert len(docs)>=15
before=origin.read_bytes()
encoding="utf-8-sig" if before.startswith(b"\xef\xbb\xbf") else "utf-8"
split=re.split(r"(?m)(?=^### )",before.decode(encoding))
moved=[]
kept=[]
seen=set()
for entry in split:
    found=set(re.findall(r"\]\(([^)]+\.md)\)",entry)) & ids
    if found:
        head=entry.splitlines()[0]
        assert head.startswith("### ") and "Live2D" in head,head
        moved.append(entry)
        seen.update(found)
    else:
        kept.append(entry)
assert seen==ids,(seen,ids)
assert len(moved)==len(docs)
fall=save/"ShellStorm2_CHANGELOG_迁移前.md"
assert not fall.exists()
fall.write_bytes(before)
digest=hashlib.sha256(before).hexdigest()
(save/"changelog_original_sha256.txt").write_text(digest+"\n",encoding="ascii")
(save/"ShellStorm2_CHANGELOG_去除独立工程记录.md").write_bytes("".join(kept).encode(encoding))
(area/"CHANGELOG.md").write_text("# 女仆射击 Live2D 制作记录\n\n"+"".join(moved).rstrip()+"\n",encoding="utf-8")

for p in docs:
    inp=p.read_text("utf-8-sig")
    current=inp.replace("../../../art_source/characters/live2d_reference_study/","../")
    current=current.replace("ShellStorm2-work/live2d_reference_20261202/","制作过程/live2d_reference_20261202/")
    current=current.replace("ShellStorm2-work/live2d_reference_20261202","制作过程/live2d_reference_20261202")
    current=current.replace("ShellStorm2-backup/","历史归档/")
    if current!=inp:
        p.write_text(current,encoding="utf-8")

for p in [*docs,area/"CHANGELOG.md"]:
    for dest in re.findall(r"\]\(([^)]+)\)",p.read_text("utf8")):
        if "://" not in dest:
            assert (p.parent/dest).is_file(),(p,dest)

readme="""# 女仆射击 Live2D

- [当前 Blender 母版 v022](live2d_reference_puppet_v022.blend)包含裙骨、补帧动画和图集。打开后停在第 6 帧。
- [1024 贴图](live2d_reference_atlas_v018.png)、[分层 PSD v014](live2d_reference_import_v014.psd)和裙片原图位于当前目录。较早的 v003 Blender 与 PSD 也在目录中。
- 参考素材保留原画、红裙和白衬附件以及射击参考视频。
- [制作记录](制作记录/CHANGELOG.md)保留各版本验收。制作过程目录只有本工程的工作源、渲染和预览。历史归档保存旧版本和本次迁移前的现场备份。
"""
(root/"README.md").write_text(readme,encoding="utf8")
print(json.dumps({"notes":len(docs),"changelog_sections_removed":len(moved),"before_sha256":digest},ensure_ascii=True))

