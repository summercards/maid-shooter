from pathlib import Path
r=Path(__file__).resolve().parent/"build_v010.py"
s=r.read_text("utf8")
s=s.replace('                    primary=amounts[f]\n                    trailing=primary*.86',
'''                    primary=amounts[f]
                    trailing=primary*.86
                if layer=="skirt_back":
                    scale=.84 if mode=="fire" else .72 if mode=="lift" else 1.
                    primary*=scale
                    trailing*=scale''')
r.write_text(s,encoding="utf8")
