from pathlib import Path
import sys,json
r=Path(sys.argv[1])
q=r/"register_model_pelvis.py"
s=q.read_text(encoding="utf-8")
s=s.replace("ImageDraw.Draw(mask).polygon(points,fill=255)","ImageDraw.Draw(mask).polygon([tuple(xy) for xy in points],fill=255)")
s=s.replace('mask&=(pix[...,1]-np.maximum(pix[...,0],pix[...,2])<25)', '''mask&=(pix[...,1]-np.maximum(pix[...,0],pix[...,2])<25)
    mask&=~((pix[...,2]>pix[...,0]+25)&(pix[...,1]>pix[...,0]+23)&
           (pix[...,2]>=125)&(pix[...,1]>=115))''')
s=s.replace('weights=np.ones(len(origin),float)\n','')
q.write_text(s,encoding="utf-8")
xy=[(686,243),(710,213),(733,203),(769,201),(800,207),(835,214),(865,229),(897,251),
    (918,300),(923,326),(885,299),(865,293),(846,294),(827,304),(809,316),(791,341),
    (773,325),(746,305),(720,280),(692,260),(781,226),(776,264),(784,310)]
model=[(15+(x-676)*508/255,165+(y-196)*300/151) for x,y in xy]
config={
"reference_file":"probe guide, not a generated asset","submitted_model_id":"probe_only",
"target_fabric_landmarks_xy":xy,"model_fabric_landmarks_xy":model,
"donor_mask_polygon_xy":[[16,165],[524,165],[524,466],[16,466]],"minimum_model_coverage":.62}
(r/"probe_registration.json").write_text(json.dumps(config),encoding="utf-8")

