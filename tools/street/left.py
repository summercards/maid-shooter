"""Run in CoastalRun_V109.blend from the project root, with Blender -b -P."""
import json, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).parent))
from chase import frames
poses,refs=[],[]
for row,probe,_ in frames(range(900,961)):
    assert all(abs(x-1.09)<.00001 for x in row[26:29])
    poses.append([round(x,8) for x in row[:26]+row[29:]])
    refs.append([round(x,8) for x in probe])
for file,data in [('src/left.json',poses),('tests/left.json',refs)]:
    (root/file).write_text(json.dumps(data,separators=(',',':'))+'\n')
