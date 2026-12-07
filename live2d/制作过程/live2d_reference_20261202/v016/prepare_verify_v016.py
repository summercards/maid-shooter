from pathlib import Path
import shutil
root=Path(__file__).resolve().parent
p=(root.parent/'v015/verify_atlas_v015.py').read_text('utf8')
p=p.replace('live2d_reference_atlas_v015.json','live2d_reference_atlas_v016.json')
p=p.replace('atlas_native_qa.json','native_qa_v016.json')
z='    assert scene["主贴图 SHA256"]==atlas_sha'
p=p.replace(z,z+'\n    uv_receipt=hashlib.sha256(json.dumps({ob.name:{m.name:[tuple(v.uv) for v in m.data] for m in ob.data.uv_layers} for ob in parts.values()},sort_keys=True).encode()).hexdigest()\n    assert uv_receipt==scene["原图集 UV SHA256"]')
p=p.replace('for f in range(1,14):\n    render', 'for f in range(1,14):\n    render')
(root/'verify_repaint_v016.py').write_text(p,encoding='utf8')
shutil.copyfile(root.parent/'v015/pose_baseline.json',root/'pose_baseline.json')

