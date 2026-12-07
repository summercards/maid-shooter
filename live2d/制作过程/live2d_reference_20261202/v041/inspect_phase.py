from pathlib import Path
import json
o=Path(__file__).resolve().parent
qa=json.loads((o.parent/"v037/qa_37.json").read_text("utf-8"))
for k in ("shoulder","waist","hem_near_left","hem_near_right"):
    y=[(1+i/2,p[k][1]) for i,p in enumerate(qa["tracks"])]
    print(k,min(y,key=lambda x:x[1]),max(y,key=lambda x:x[1]))
    print([(t,round(v,2)) for t,v in y if t%1==0 and 21<=t<=38])
