from pathlib import Path
import json
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parent
def read(relative):
    return np.asarray(Image.open(root/relative).convert('RGBA'))
base=read('baseline/frame_01.png')
new=read('peak_candidate/frame_01.png')
opening_delta=int(np.abs(base.astype(int)-new.astype(int)).max())
assert opening_delta<=1 and np.array_equal(base[:,:,3],new[:,:,3])
assert np.array_equal(new,read('peak_candidate/frame_13.png'))
m=read('peak_candidate/frame_06.png').astype(int)
layers={}
for k in ('skirt_front','skirt_lace','skirt_back','skirt_lace_back'):
    alt=read(f'peak_candidate/without_{k}_06.png').astype(int)
    count=int((np.abs(m-alt).max(axis=2)>7).sum())
    assert count>80,(k,count)
    layers[k]=count
region=(slice(148,438),slice(599,977))
assert np.count_nonzero(np.abs(m[region]-read('baseline/frame_06.png')[region].astype(int)).max(axis=2)>7)>1500
output={'opening_rgb_max_step_vs_depth_baseline':opening_delta,'opening_alpha_exact_vs_depth_baseline':True,'freeze_f1_and_f13_exact':True,
        'visible_pixels_contributed_by_each_layer_f06':layers}
(root/'render_qa_v020.json').write_text(json.dumps(output,indent=2),'utf8')
print(json.dumps(output))


