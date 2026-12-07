from pathlib import Path
root=Path(__file__).resolve().parent
p=root/"retarget_fabric.py"
s=p.read_text("utf8")
mark='        r["file"]=f"{name}_v013.png"'
insert='''        solid=pre[:,:,3]>=112
        labels,n=ndi.label(solid)
        area=np.bincount(labels.ravel())
        area[0]=0
        significant=area[np.argmax(area)] if n else 0
        if significant:
            attached=(labels>0)&(area[labels]>=14)
            small=((pre[:,:,3]>0)&(ndi.distance_transform_edt(~attached)>2.15))
            pre[small,3]=0
            stats["stray_alpha_pixels_removed"]=int(small.sum())
'''
assert mark in s
p.write_text(s.replace(mark,insert+mark),encoding="utf8")
p=root/"build_v013.py"
s=p.read_text("utf8").replace('Vector((0,.01*height*weight,0))','Vector((0,.014*height*weight,0))')
p.write_text(s,encoding="utf8")
