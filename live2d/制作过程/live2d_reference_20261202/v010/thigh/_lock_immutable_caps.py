from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text(encoding="utf-8-sig")
s=s.replace('image=np.asarray(Image.open(source/(fn or q["file"])).convert("RGBA"))',
'''if name=="pelvis":
        asset=root/"pelvis_original_v001_fixed.png"
    elif name in ("leg_left","leg_right"):
        asset=root/(name+("_cleaned_lift_original_hips_alpha.png" if fn else "_cleaned_base.png"))
    else:
        asset=source/(fn or q["file"])
    image=np.asarray(Image.open(asset).convert("RGBA"))''')
p.write_text(s,encoding='utf-8')

