from pathlib import Path
import json
o=Path(__file__).resolve().parent
a,b=[json.loads((o/f"probe_{tag}.json").read_text("utf-8")) for tag in ("v032","live")]
for k in a:
    if a[k]==b[k]:
        print(k,"same")
    elif isinstance(a[k],dict):
        print(k,"diff",[v for v in a[k] if a[k][v]!=b[k].get(v)][:20])
    else:
        print(k,"diff",a[k],b[k])
