from pathlib import Path
import json, math, statistics
p=Path(__file__).resolve().parent
q=json.loads((p/"初检.json").read_text("utf-8"))
sel=q["selected"]
idle=q["idle"]
dims=lambda a,b,dims=(0,1,2):max(abs(v[l]-w[l]) for k in a for v,w in zip(a[k],b[k]) for l in dims)
print("start baseline match:",dims(sel["1"],idle["1"]))
print("frame7 camera local unchanged at small progress (XY):",dims(sel["7"],idle["7"],(0,1)))
print("hold duplicate/repeat XY:",dims(sel["192"],sel["229"],(0,1)))
print("hold motion XY:",dims(sel["192"],sel["205"],(0,1)))
samples=list(q["samples"].values())
print("cam start/finish in frame 192:",samples[0]["cam"],samples[191]["cam"])
print("camera always moves left or still:",max(b["cam"]-a["cam"] for a,b in zip(samples,samples[1:])))
print("feet stationary in hold:",max(abs(x-y) for s in samples[191:] for a,b in zip(samples[191]["feet"],s["feet"]) for x,y in zip(a,b)))
for k in ("skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_lace_back_join"):
    a,b=idle["7"][k],sel["192"][k]
    left=[(v[1]-w[1])*100 for v,w in zip(a,b) if v[0]<7.55 and v[1]<7]
    right=[(v[1]-w[1])*100 for v,w in zip(a,b) if v[0]>8.7 and v[1]<7]
    print(k, "left/right median dy(px):", *(round(statistics.median(v),2) if v else None for v in (left,right)))

