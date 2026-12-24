"""Pack cropped colour and discrete RGBA16 part IDs into two fixed, unrotated UV pages."""
from pathlib import Path
import csv,json
import cv2
import numpy as np
from PIL import Image
from rectpack import newPacker, MaxRectsBssf, MaxRectsBaf, MaxRectsBlsf, SORT_AREA
P=Path(__file__).resolve().parents[1];A=P/'Art';T=P/'Textures'
parts=json.loads((A/'parts.json').read_text())
PAD=3

def pack(group,factor,algorithm):
    q=newPacker(rotation=False,pack_algo=algorithm,sort_algo=SORT_AREA)
    q.add_bin(1024,1024)
    for idx,t in enumerate(group):
        _,_,w,h=t['rect']
        priority=1.15 if t['name'].startswith(('Head','Hair.Rose','Hair.Fringe','Hand','Prop','Chain','Waist.Bow')) else 1.
        scale=min(1.,factor*priority)
        q.add_rect(max(2,round(w*scale))+2*PAD,max(2,round(h*scale))+2*PAD,rid=idx)
    q.pack()
    return q.rect_list()

def edge_colour(im):
    rgba=np.array(im)
    if not (rgba[:,:,3]>0).any():return rgba
    from scipy.ndimage import distance_transform_edt
    dist,ind=distance_transform_edt(rgba[:,:,3]==0,return_indices=True)
    b=(dist>0)&(dist<=4);rgba[b,:3]=rgba[ind[0][b],ind[1][b],:3]
    return rgba

def uid(index):
    return [int(c) for c in cv2.cvtColor(np.uint8([[[int((index*67)%180),145+index%5*15,196+index%3*23]]]),cv2.COLOR_HSV2RGB)[0,0]]

with (P/'部件登记表.csv').open(encoding='utf-8-sig') as f:headers=next(csv.reader(f))
ledger=[];report={}
for page in (1,2):
    group=[t for t in parts if (t['view']=='R')==(page==2)]
    best=-1;result=None
    for alg in (MaxRectsBssf,MaxRectsBaf,MaxRectsBlsf):
        low=.18;high=1.001
        for j in range(12):
            mid=(low+high)/2
            slots=pack(group,mid,alg)
            if len(slots)==len(group):
                low=mid
                if mid>best:best=mid;result=slots
            else:high=mid
    assert result
    colour=np.zeros((1024,1024,4),np.uint8);data=np.zeros((1024,1024,4),np.uint16)
    for _,xx,yy,ww,hh,i in result:
        t=group[i];x=xx+PAD;y=yy+PAD;w=ww-2*PAD;h=hh-2*PAD
        t.update(page=page,slot=[x,y,w,h],key=t['view']+'_'+t['name'],id_rgb=uid(parts.index(t)+1))
        im=Image.open(P/t['source']).convert('RGBA').resize((w,h),Image.Resampling.LANCZOS)
        rgba=np.pad(edge_colour(im),((PAD,PAD),(PAD,PAD),(0,0)),mode='edge')
        colour[yy:yy+hh,xx:xx+ww]=rgba
        idtile=data[yy:yy+hh,xx:xx+ww]
        idtile[:,:,:3]=np.uint16(t['id_rgb'])*257
        idtile[:,:,3]=rgba[:,:,3].astype('uint16')*257
        label=t['name'];v=t['view'];mask=t['source'].replace('.png','_mask.png');role='正背推定稿' if v=='B' else '左右原图可见像素'
        ledger.append([label,str(page),x,y,w,h,'#'+bytes(t['id_rgb']).hex(),'Alpha × 257；ID 近邻采样',t['key'],{'L':'图1全身','R':'图2','B':'两侧推导'}[v],t['source'],f'{role}。{mask} 中白色为可见、灰色为搭口。','1672×941',','.join(map(str,t['rect'])),0,f"背到前序位 {t['rank']}",f"{t['lap_px']} px 补画；延伸上限 {t['lap_limit']} px", 'RS_'+t['key'],page-1,'见 Art/skin.json 中相同格位键','Review/Checks；第一阶段'])
    Image.fromarray(colour).save(T/f'Rosalia_{page}_Color.png')
    cv2.imwrite(str(T/f'Rosalia_{page}_ID.png'),cv2.cvtColor(data,cv2.COLOR_RGBA2BGRA))
    report[page]=dict(parts=len(group),base_scale=round(best,4),gutter=PAD)
with (P/'部件登记表.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow(headers);writer.writerows(sorted(ledger,key=lambda r:(r[1],r[8])))
(A/'slots.json').write_text(json.dumps(parts,ensure_ascii=False,indent=2))
(P/'Review/Checks/装箱.json').write_text(json.dumps(report,indent=2))
print(report)

# The visible canvas map and the atlas share the same high-byte IDs, including across views.
for view in 'LBR':
    pose=np.array(Image.open(A/f'Poses/{view}.png').convert('RGBA'))
    visible=np.zeros_like(pose);count=np.zeros(pose.shape[:2],np.uint8)
    for part in (p for p in parts if p['view']==view):
        x,y,w,h=part['rect'];mask=np.array(Image.open(P/part['source'].replace('.png','_mask.png')))==255
        core=visible[y:y+h,x:x+w];core[mask,:3]=part['id_rgb']
        count[y:y+h,x:x+w]+=mask
    assert np.array_equal(count,(pose[:,:,3]>0).astype('uint8'))
    visible[:,:,3]=pose[:,:,3];Image.fromarray(visible).save(A/f'Poses/{view}_Ownership.png')
