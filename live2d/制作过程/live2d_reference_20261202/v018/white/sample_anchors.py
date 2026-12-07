from pathlib import Path
import numpy as np, json
from PIL import Image
here=Path(__file__).parent
w=here.parent.parent
data={}
def profile(path,columns):
    a=np.array(Image.open(path).convert("RGBA"))[:,:,3]>=128
    ans=[]
    for x in columns:
        y=np.flatnonzero(a[:,x])
        if len(y):
            ans.append([int(x),int(y[0]),int(y[-1])])
    return ans
for key in ("white_front","white_back"):
    p=w/'v017/skirt_parts_v017'/f'{key}.png'
    a=Image.open(p).getchannel("A")
    print(key,a.size,a.point(lambda x: 255 if x>=128 else 0).getbbox())
    cols=[36,38,51,62,76,95,125,145,192,234,267,306,343,371,411,478,504,535,566,625,654,682,725,752,794,840,873,908,945,984,1031,1087,1129,1137,1165,1200,1254,1290,1315,1350,1372,1390,1400,1410]
    data[key]={"native_profile_x_top_bottom":profile(p,cols)}
    print(data[key]["native_profile_x_top_bottom"])
for key in ("skirt_lace","skirt_lace_back"):
    p=w/'v017/renders_original'/f'{key}_01.png'
    data[key]={"frame1_profile_x_top_bottom":profile(p,[*range(635,954,5)])}
data["near_native_to_screen_xy"]=[
    [[38,729],[651,323]],[[125,787],[660,343]],
    [[234,574],[680,284]],[[306,555],[692,278]],
    [[371,448],[708,250]],[[478,533],[727,259]],
    [[566,452],[740,254]],[[682,550],[771,277]],
    [[752,473],[784,264]],[[840,574],[802,280]],
    [[908,534],[814,267]],[[984,649],[837,287]],
    [[1087,601],[852,289]],[[1137,744],[876,308]],
    [[1200,736],[887,306]],[[1254,840],[906,327]],
    [[1315,820],[928,346]],[[1372,872],[942,378]],
    [[1410,844],[947,368]],
]
data["recommendation"]={
 "coords":"canvas top-left source and 1672 x 941 screen pixels, sample anchors combined near hem rather than affine solve",
 "approach":"horizontal monotone source x mapping with smoothed near-hem spokes, project each top y from solo v016 frame1 top envelope; retain whole RGBA atlas. Far bottom profile preserves central dark skirt opening; avoid white in x760–845 with y>=330."
}
(here/'white_anchor_profiles.json').write_text(json.dumps(data,indent=2),'utf-8')

