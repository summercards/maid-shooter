from pathlib import Path
import re
repo=Path(r"I:/工作项目/shellstrom2/ShellStorm2")
backup=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-03_live2d_reference_v014")
dev=repo/"docs/v0.1/development"
before=(backup/"before_edits/docs/CHANGELOG.md").read_bytes()
target=dev/"CHANGELOG.md"
current=target.read_text("utf-8-sig")
header=current[:current.index("### 2026-12-03 · Live2D 四层")].strip()
eol="\r\n" if b"\r\n" in before[:1000] else "\n"
head=header.replace("\n",eol).encode("utf8")+(eol*2).encode("ascii")
if before.startswith(b"\xef\xbb\xbf"):
    head=b"\xef\xbb\xbf"+head
    before=before[3:]
target.write_bytes(head+before)
note=dev/"2026-12-03_live2d_reference_puppet_v014.md"
with note.open("a",encoding="utf8") as f:
    f.write("\n运行资源命名检查退出 0。项目文档契约退出 1，报告已有的 11 处断链和一项未登记的楼梯升降测试。v014 交付链接及说明未出现新增诊断。\n")

