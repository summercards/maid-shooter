from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d

root=Path(__file__).resolve().parent
fit=root/'first_frame_fit_v018.json'
layout=json.loads(fit.read_text('utf8'))
guides=json.loads((root.parent/'v017/original_fold_guides.json').read_text('utf8'))
xx=np.arange(1024)
for key,guide in guides.items():
    white=key=='skirt_lace'
    alpha=np.asarray(Image.open(root/'frame1_candidate'/f'{key}.png').convert('RGBA'))[:,:,3]>=128
    ys,xs=np.nonzero(alpha)
    have=np.full(1024,-1000.)
    keep=xs<1024
    np.maximum.at(have,xs[keep],ys[keep])
    wanted=np.full(1024,-1000.)
    for a,b in zip(guide['path'],guide['path'][1:]):
        line=np.linspace(a,b,max(8,abs(b[0]-a[0])*6))
        np.maximum.at(wanted,np.rint(line[:,0]).astype(int),line[:,1])
    def continuous(q,sigma):
        populated=np.where(q>0)[0]
        return gaussian_filter1d(np.interp(xx,populated,q[populated]),sigma)
    actual=continuous(have,5.5)
    reference=continuous(wanted,5.1)
    left,right=(661,948) if white else (661,949)
    window=np.clip((xx-left)/17,0,1)*np.clip((right-xx)/17,0,1)
    correction=np.clip((reference-actual)*(1.10 if white else 1.02),-32 if white else -42,14)*window
    # Favor continuous cloth coverage just underneath the near skirt on the right.
    if white:
        correction+=3*np.exp(-.5*((xx-891)/31)**2)*window
    layout[key]['refit_screen_y']=correction.round(5).tolist()
fit.write_text(json.dumps(layout,indent=2),encoding='utf8')

