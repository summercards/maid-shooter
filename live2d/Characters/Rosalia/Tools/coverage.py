"""Sample evaluated per-part angle and event masks from the actual ten actions."""
import csv,json,struct,zlib,shutil
from pathlib import Path
import bpy,numpy as np
P=Path(__file__).resolve().parents[1]
spec=json.loads((P.parents[1]/'制作文档/流程复核/V091_空间与动作基准.json').read_text())['clips']
source=P/'Animations';report={};cols=[];rows=[];idx=[];channels=[];ownership=[]
for name,entry in spec.items():
    bpy.ops.wm.open_mainfile(filepath=str(source/(name+'.blend')),load_ui=False,use_scripts=False)
    s=bpy.context.scene;r=s['CharacterRig'];assert (s.frame_start,s.frame_end)==tuple(entry['scene']) and s.render.fps==24
    meshes=sorted([o for o in s.objects if o.type=='MESH' and (o.get('part') or o.get('fx_type'))],key=lambda obj:obj.name)
    names=[('RS_'+o['part'] if o.get('part') else 'RS_FX_'+o['view']+'_'+o['fx_type']) for o in meshes]
    if not cols:cols=sorted(names)
    assert set(names)==set(cols) and len(cols)==len(names)
    by_name=dict(zip(names,meshes));maskrows=[]
    for f in range(1,s.frame_end+1):
        s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
        mask=[int(len(by_name[n].evaluated_get(dg).data.vertices)>0)*255 for n in cols]
        assert any(mask)
        fx=[n for n,val in zip(cols,mask) if val and '_FX_' in n]
        active=''.join(v for v in 'LBR' if any(val and n.startswith('RS_'+v+'_') for n,val in zip(cols,mask)))
        idx.append([len(rows),name,f,int(r['View']),active,' '.join(fx)]);rows.append(mask);maskrows.append(mask)
    report[name]=dict(first_row=len(rows)-s.frame_end,frame_count=s.frame_end,visibility_states=len(set(map(tuple,maskrows))))
def chunk(kind,payload):
    return struct.pack('>I',len(payload))+kind+payload+struct.pack('>I',zlib.crc32(kind+payload))
image=np.uint8(rows)
packed=b''.join(b'\0'+row.tobytes() for row in image)
hdr=struct.pack('>IIBBBBB',len(cols),len(rows),8,0,0,0,0)
(P/'Textures/Rosalia_Coverage.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',hdr)+chunk(b'IDAT',zlib.compress(packed))+chunk(b'IEND',b''))
(P/'Textures/Rosalia_Coverage.json').write_text(json.dumps(dict(format='R8',sample='nearest',origin='top left',off=0,on=255,width=len(cols),height=len(rows),column_objects=cols,clips=report),ensure_ascii=False,indent=2))
with (P/'Review/Checks/动作显隐逐帧.csv').open('w',newline='',encoding='utf-8-sig') as fw:
    w=csv.writer(fw);w.writerow(['查找图行','动作','本地帧','View','可见视角','可见特效']);w.writerows(idx)
target=P/'Stage03/Textures'
if target.is_dir():
    for ext in ('png','json'):
        file=P/f'Textures/Rosalia_Coverage.{ext}'
        shutil.copyfile(file,target/file.name)
print('COVERAGE',len(cols),len(rows),report)
