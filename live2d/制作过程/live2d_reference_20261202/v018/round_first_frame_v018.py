from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter1d
p=Path(__file__).resolve().parent/'first_frame_fit_v018.json'
d=json.loads(p.read_text('utf8'))
for val in d.values():
    if 'refit_screen_y' in val:
        a=np.array(val['refit_screen_y'])
        val['refit_screen_y']=(a*.43+gaussian_filter1d(a,5.9)*.57).round(5).tolist()
p.write_text(json.dumps(d,indent=2),encoding='utf8')

