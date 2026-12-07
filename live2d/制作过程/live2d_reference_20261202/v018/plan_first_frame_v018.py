from pathlib import Path
import json
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter1d

root=Path(__file__).resolve().parent
m=json.loads((root/'live2d_reference_atlas_v018.json').read_text('utf8'))
atlas=Image.open(root/'live2d_reference_atlas_v018.png').convert('RGBA')
ref=json.loads((root.parent/'v017/original_fold_guides.json').read_text('utf8'))

def smooth_extent(points,limit):
    values=np.full(1024,-1000.)
    for a,b in zip(points,points[1:]):
        a,b=np.array(a),np.array(b)
        run=a+np.linspace(0,1,max(6,abs(a[0]-b[0])*3))[:,None]*(b-a)
        np.maximum.at(values,np.rint(run[:,0]).astype(int),run[:,1])
    indices=np.flatnonzero(values>0)
    yi=np.interp(np.arange(len(values)),indices,values[indices])
    return gaussian_filter1d(yi,limit)

config={
 'skirt_front':     {'box':[624,183,969,413],'profile':'near','source_blend':.71,'hold_at':[668,698,925,960]},
 'skirt_back':      {'box':[622,188,966,416],'profile':'affine'},
 'skirt_lace':      {'box':[649,202,951,379],'profile':'near','source_blend':.72,'hold_at':[654,689,926,948]},
 'skirt_lace_back': {'box':[651,199,943,353],'profile':'far_liner',
                     'floor':[(651,302),(662,307),(681,315),(700,304),(721,292),(742,280),(763,271),(786,270),
                              (809,278),(832,279),(856,268),(880,279),(901,294),(921,324),(943,345)]},
}
white_anchors=[[38,651],[125,660],[306,692],[371,708],[478,727],[682,771],[840,802],[984,837],[1137,876],
               [1254,906],[1372,942],[1413,951]]
for name,data in config.items():
    area=m['rectangles'][name]
    l,t,r,b=area['rect']
    alpha=np.array(atlas.crop((l,t,r,b)))[:,:,3]>=128
    y,x=np.where(alpha)
    left,right=int(x.min()),int(x.max()+1)
    top,bottom=int(y.min()),int(y.max()+1)
    local_end=np.full(r-l,-1000.)
    np.maximum.at(local_end,x,y+1)
    real=np.flatnonzero(local_end>0)
    cs=np.arange(r-l)
    local_end=np.interp(cs,real,local_end[real])
    end_smooth=gaussian_filter1d(local_end,6.5)
    data['alpha_atlas_box']=[left+l,top+t,right+l,bottom+t]
    data['hem_v']=[float((j-top)/(bottom-top)) for j in end_smooth]
    data['atlas_rect']=area['rect']
    data['source_sample_box']=area['source_sample_box']
    data['atlas_scale']=area['uniform_scale']
    if name in ref:
        data['source_frame1_hem']=smooth_extent(ref[name]['path'],7.8).tolist()
    if name=='skirt_lace':
        data['x_anchors']=[[36,649]]+[k for k in white_anchors if k[0]>=125]
(root/'first_frame_fit_v018.json').write_text(json.dumps(config,indent=2),encoding='utf8')

