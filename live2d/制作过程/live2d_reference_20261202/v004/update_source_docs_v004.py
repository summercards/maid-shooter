from pathlib import Path
from uuid import uuid4
import os
import shutil
import sys

directory=Path("docs/v0.1/development")
new_name="2026-12-02_live2d_reference_puppet_v004.md"
new_path=directory/new_name
review=Path(sys.argv[1])
archive=Path("..")/"ShellStorm2-backup/2026-12-02_live2d_reference_v004/before_edits/docs/v0.1/development"
archive.mkdir(parents=True,exist_ok=True)
with new_path.open("x",encoding="utf8",newline="\n") as out:
    out.write((review/"v004_development_note.md").read_text("utf-8-sig").rstrip()+"\n")

def update(name, lines):
    path=directory/name
    destination=archive/name
    if not destination.exists():
        shutil.copy2(path,destination)
    initial=path.read_bytes()
    newline="\r\n" if b"\r\n" in initial[:4096] else "\n"
    prefix=newline.join(lines+["",""]).encode("utf8")
    bom=b"\xef\xbb\xbf"
    result=bom+prefix+initial[len(bom):] if initial.startswith(bom) else prefix+initial
    stage=path.with_name(f".{name}.{uuid4().hex}.stage")
    try:
        stage.write_bytes(result)
        if path.read_bytes()!=initial:
            raise RuntimeError(f"{path} changed concurrently")
        os.replace(stage,path)
    finally:
        if stage.exists():
            stage.unlink()

update("CHANGELOG.md",["### 2026-12-02 · Live2D 开枪循环与裙装补绘","",
       "- ASSET-PIPELINE · [v004 制作与验收]("+new_name+")。背视开枪为 24 fps 下 12 帧循环，外裙与衬裙重描，胸骨独立回弹，鞋底及首尾实渲像素核对通过。"])
print(new_path)

