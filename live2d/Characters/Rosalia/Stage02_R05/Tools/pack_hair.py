"""Pack the independently inked locks into the vacated hair slots of the two original atlases."""
import csv
import json
import shutil
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile,ZIP_DEFLATED

import cv2
import numpy as np
from PIL import Image
from rectpack import MaxRectsBssf, MaxRectsBaf, MaxRectsBlsf
from rectpack.geometry import Rectangle
from scipy import ndimage as ndi

from locks import ROOT, OLD, ART, CHECKS, NAMES, LABELS, PATHS, box, chain, key, save_json
from decompose import drawing

TEXTURES=ROOT/'Textures'
PAD=3
CANVAS=(1672,941)
ORIGINAL=json.loads((OLD/'Art/slots.json').read_text())
RETIRED={'Hair.Curl','Hair.Trail'}

def islands(row):
    if 'islands' in row:
        return row['islands']
    return [row]

def source_art():
    for rel in ('Art/UV/L_Leg.L.png','Art/pivots.json','Art/裙侧转角.json','Art/裙边投影.json','Textures/Rosalia_FX.png'):
        (ROOT/rel).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(OLD/rel,ROOT/rel)
    (ART/'Poses').mkdir(exist_ok=True)
    rows=[]
    for r in ORIGINAL:
        if r['name'] in RETIRED:
            continue
        (ROOT/r['source']).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(OLD/r['source'],ROOT/r['source'])
        rows.append(r.copy())
    locks={}
    for view in 'LBR':
        x0,y0,w,h=box(view)
        layers,original=drawing(view)
        for lock,image in layers.items():
            tag=key(view,lock)
            part='Hair.'+lock
            ranks={'Air':.65,'Thread':.30,'Core':1,'Wave':{'L':10.65,'B':9.65,'R':11.65}[view],
                   'Spiral':{'L':11,'B':10,'R':12}[view]}
            r=dict(key=tag,name=part,view=view,source=f'Art/Layers/{view}/{part}.png',
                   page=2 if view=='R' else 1,rank=ranks[lock],islands=[])
            locks[tag]=image
            art=Image.fromarray(image)
            x,y,right,bottom=art.getbbox()
            r['rect']=[x+x0,y+y0,right-x,bottom-y]
            art.crop((x,y,right,bottom)).save(ROOT/r['source'])
            rows.append(r)
    return sorted(rows,key=lambda t:('LBR'.index(t['view']),t['rank'])),locks

def tile_bounds(image,step):
    h,w=image.shape[:2]
    for sy in range(0,h,step):
        for sx in range(0,w,step):
            y,x=np.nonzero(image[sy:sy+step,sx:sx+step,3])
            if len(y)==0:
                continue
            left=int(x.min())//8*8
            top=int(y.min())//8*8
            right=(int(x.max())//8+1)*8
            bottom=(int(y.max())//8+1)*8
            yield (sx+left,sy+top,right-left,bottom-top)

def choose_slots(page,art):
    reserved=[]
    for r in ORIGINAL:
        if r['page']!=page or r['name'] in RETIRED:
            continue
        for item in islands(r):
            x,y,w,h=item['slot']
            reserved.append(Rectangle(x-PAD,y-PAD,w+2*PAD,h+2*PAD))
    for unit in (8,7,6,5):
        for step in (64,48,40,32):
            tiles=[(k,*rect) for k,img in art.items() for rect in tile_bounds(img,step)]
            for algorithm in (MaxRectsBssf,MaxRectsBaf,MaxRectsBlsf):
                packing=algorithm(1024,1024,rot=False)
                for obstacle in reserved:
                    packing._split(obstacle)
                    packing._remove_duplicates()
                allocated=[]
                for tag,x,y,w,h in sorted(tiles,key=lambda t:-t[-1]*t[-2]):
                    rect=packing.add_rect(w*unit//8+6,h*unit//8+6)
                    if rect is None:
                        break
                    allocated.append((tag,(x,y,w,h),(rect.x+3,rect.y+3,rect.width-6,rect.height-6)))
                if len(allocated)==len(tiles):
                    return unit,step,allocated
    raise ValueError('Cannot fit the lock layers in the free atlas regions')

def resample(img,unit):
    h,w=img.shape[:2]
    # One common grid per lock. Adjacent UV islands take their gutters from their real neighbours.
    padded=np.pad(img,((8,8+(-h)%8),(8,8+(-w)%8),(0,0)))
    ow,oh=padded.shape[1]*unit//8,padded.shape[0]*unit//8
    data=np.array(Image.fromarray(padded).resize((ow,oh),Image.Resampling.LANCZOS))
    empty=data[:,:,3]==0
    distance,idx=ndi.distance_transform_edt(empty,return_indices=True)
    border=empty&(distance<6)
    data[border,:3]=data[idx[0][border],idx[1][border],:3]
    return data

def atlas(rows,art):
    index={r['key']:r for r in rows}
    counter=1
    used={tuple(t['id_rgb']) for r in ORIGINAL for t in islands(r)}
    packing={}
    for page in [1,2]:
        colname=f'Rosalia_{page}_Color.png'
        idname=f'Rosalia_{page}_ID.png'
        colour=np.array(Image.open(OLD/'Textures'/colname))
        ids=cv2.cvtColor(cv2.imread(str(OLD/'Textures'/idname),-1),cv2.COLOR_BGRA2RGBA)
        for r in ORIGINAL:
            if r['page']==page and r['name'] in RETIRED:
                x,y,w,h=r['slot']
                colour[y-3:y+h+3,x-3:x+w+3]=0
                ids[y-3:y+h+3,x-3:x+w+3]=0
        subset={k:a for k,a in art.items() if index[k]['page']==page}
        unit,step,placements=choose_slots(page,subset)
        packing[page]=dict(island_count=len(placements),ratio=unit/8,tile_px=step)
        print('Atlas',page,packing[page],flush=True)
        data={k:resample(img,unit) for k,img in subset.items()}
        for tag,(rx,ry,rw,rh),slot in placements:
            r=index[tag]
            x0,y0=box(r['view'])[:2]
            x,y,w,h=slot
            u=unit+rx*unit//8
            v=unit+ry*unit//8
            tile=data[tag][v-3:v+h+3,u-3:u+w+3]
            colour[y-3:y+h+3,x-3:x+w+3]=tile
            while True:
                counter+=1
                rgb=(37+(counter*113)%191,43+(counter*67)%199,66+(counter*39)%171)
                if rgb not in used:
                    break
            used.add(rgb)
            region=ids[y-3:y+h+3,x-3:x+w+3]
            region[:,:,:3]=np.uint16(rgb)*257
            region[:,:,3]=np.uint16(tile[:,:,3])*257
            r['islands'].append(dict(rect=[x0+rx,y0+ry,rw,rh],slot=list(slot),id_rgb=list(rgb)))
            r.setdefault('id_rgb',list(rgb))
        assert np.array_equal(ids[:,:,3],np.uint16(colour[:,:,3])*257)
        Image.fromarray(colour).save(TEXTURES/colname)
        cv2.imwrite(str(TEXTURES/idname),cv2.cvtColor(ids,cv2.COLOR_RGBA2BGRA))
    save_json(CHECKS/'发束装箱.json',packing)

def composite(rows,view):
    parts=[r for r in rows if r['view']==view]
    pose=Image.new('RGBA',CANVAS)
    for r in parts:
        pose.alpha_composite(Image.open(ROOT/r['source']),tuple(r['rect'][:2]))
    pose.save(ART/f'Poses/{view}.png')
    trans=np.ones((941,1672),np.float32)
    largest=np.zeros_like(trans)
    owner=np.full(trans.shape,-1,np.int16)
    for i,r in reversed(list(enumerate(parts))):
        x,y,w,h=r['rect']
        area=np.s_[y:y+h,x:x+w]
        strength=np.asarray(Image.open(ROOT/r['source']))[:,:,3]/255
        weight=trans[area]*strength
        take=weight>largest[area]
        owner[area][take]=i
        largest[area][take]=weight[take]
        trans[area]*=1-strength
    ids=np.zeros((941,1672,4),np.uint8)
    ids[:,:,3]=np.array(pose)[:,:,3]
    root=ET.Element('image',w='1672',h='941',name='Rosalia '+view+' R05',version='0.0.3')
    stack=ET.SubElement(root,'stack')
    with ZipFile(ART/f'Rosalia_{view}.ora','w') as ora:
        ora.writestr('mimetype','image/openraster')
        for i,r in reversed(list(enumerate(parts))):
            x,y,w,h=r['rect']
            vis=owner[y:y+h,x:x+w]==i
            rgba=np.asarray(Image.open(ROOT/r['source']))
            hidden=(rgba[:,:,3]>0)&~vis
            mask=np.uint8(np.where(vis,255,np.where(hidden,120,0)))
            Image.fromarray(mask).save(ROOT/r['source'].replace('.png','_mask.png'))
            r.update(visible_px=int(vis.sum()),lap_px=int(hidden.sum()),
                     lap_limit=int(np.ceil(ndi.distance_transform_edt(~vis)[hidden].max(initial=0))))
            for island in islands(r):
                u,v,a,b=island['rect']
                ids[v:v+b,u:u+a][owner[v:v+b,u:u+a]==i,:3]=island['id_rgb']
            path='data/'+r['name']+'.png'
            ora.write(ROOT/r['source'],path)
            ET.SubElement(stack,'layer',name=r['name'],x=str(x),y=str(y),src=path,visibility='visible',
                          opacity='1.0',attrib={'composite-op':'svg:src-over'})
        ora.writestr('stack.xml',ET.tostring(root,encoding='utf-8'),compress_type=ZIP_DEFLATED)
        ora.write(ART/f'Poses/{view}.png','mergedimage.png')
    Image.fromarray(ids).save(ART/f'Poses/{view}_Ownership.png')
    a=np.array(pose,dtype='i2')
    b=np.array(Image.open(OLD/f'Art/Poses/{view}.png'),dtype='i2')
    print('Pose',view,'pixels with RGB delta >16',int(np.count_nonzero((np.abs(a-b).max(2)>16)&(a[:,:,3]>100))))

def ledger(rows):
    with (OLD/'部件登记表.csv').open(encoding='utf-8-sig') as f:
        reader=csv.DictReader(f)
        headers=reader.fieldnames
        old={item['格位键']:item for item in reader}
    with (ROOT/'部件登记表.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=headers)
        writer.writeheader()
        for row in rows:
            view=row['view']
            lock=row['name'].split('.')[-1]
            for i,t in enumerate(islands(row)):
                uid=row['key']+(f'.uv{i+1:02d}' if 'islands' in row else '')
                if lock not in NAMES:
                    record=old[uid].copy()
                else:
                    record=old[view+'_Hair.Trail'].copy()
                    x,y,w,h=t['slot']
                    record.update({'部件':row['name'],'格位键':uid,'左px':x,'上px':y,'宽px':w,'高px':h,
                        '区域ID高8位':'#'+bytes(t['id_rgb']).hex(),'源图层或文件':row['source'],
                        '可见或补画依据与遮罩':LABELS[lock]+'，本视角原位可见区及 Nano Banana 3 搭口。'+row['source'].replace('.png','_mask.png'),
                        '裁切框左上宽高px':','.join(map(str,t['rect'])),'前后遮挡与例外':f"由远至近序位 {row['rank']}，发根压在发饰下",
                        '使用网格':'RS_'+row['key'],'驱动骨或修形':'、'.join(chain(view,lock))})
                record['极值与搭口']=f"整件搭口 {row['lap_px']} px，延伸上限 {row['lap_limit']} px"
                record['验收状态与证据']='R05 局部修订，见 Review/Checks'
                writer.writerow(record)

if __name__=='__main__':
    rows,drawings=source_art()
    atlas(rows,drawings)
    for v in 'LBR':
        composite(rows,v)
    save_json(ART/'slots.json',rows)
    save_json(ART/'parts.json',[{k:v for k,v in r.items() if k not in ('islands','slot','id_rgb','page')} for r in rows])
    ledger(rows)

