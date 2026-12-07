from pathlib import Path
from uuid import uuid4
import os
import sys

def commit_file(path, before, after):
    temp = path.with_name(f".{path.name}.{uuid4().hex}.stage")
    try:
        temp.write_bytes(after)
        if path.read_bytes() != before:
            raise RuntimeError(f"{path} changed concurrently")
        os.replace(temp,path)
    finally:
        if temp.exists():
            temp.unlink()

directory = Path("docs/v0.1/development")
new_note = directory / "2026-12-02_live2d_reference_puppet_v003.md"
contents = Path(sys.argv[1]).read_text("utf-8-sig")
with new_note.open("x", encoding="utf-8", newline="\n") as document:
    document.write(contents.rstrip() + "\n")

v1 = directory / "2026-12-02_live2d_reference_puppet_v002.md"
prior = v1.read_bytes()
v1text = prior.decode("utf8").replace("[Blender v002 母版](../../../art_source/characters/live2d_reference_study/live2d_reference_puppet_v002.blend)", "v002 Blender 母版")
v1text = v1text.replace("[PSD v002](../../../art_source/characters/live2d_reference_study/live2d_reference_import_v002.psd)", "v002 分层 PSD")
header = "## 交付"
line_end = "\r\n" if "\r\n" in v1text else "\n"
archive = "此页保留 v002 交付记录。母版与 PSD 已移至本机 ShellStorm2-backup/2026-12-02_live2d_reference_v003/original_tree/。[当前 v003 交付](2026-12-02_live2d_reference_puppet_v003.md)。"
v1text = v1text.replace(header, archive + line_end * 2 + header, 1)
commit_file(v1, prior, v1text.encode("utf8"))

log = directory / "CHANGELOG.md"
old_log = log.read_bytes()
eol = "\r\n" if b"\r\n" in old_log[:4096] else "\n"
title = "### 2026-12-02 · Live2D 双脚支撑待机与裙摆蒙皮"
entry = "- ASSET-PIPELINE · [v003 制作与验收](2026-12-02_live2d_reference_puppet_v003.md)。参照视频前段背视布料关系，补齐外裙、浅色衬裙与后片内衬，新增衣料分区和胸部局部骨骼。Blender 验证 97 帧，两侧鞋底位移均为 0。"
front = eol.join([title,"",entry,"",""]).encode("utf8")
bom = b"\xef\xbb\xbf"
new_log = bom + front + old_log[len(bom):] if old_log.startswith(bom) else front + old_log
commit_file(log, old_log, new_log)
print(new_note)

