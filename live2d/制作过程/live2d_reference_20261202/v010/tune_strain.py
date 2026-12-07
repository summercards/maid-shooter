from pathlib import Path
r=Path(__file__).resolve().parent/"build_v010.py"
s=r.read_text("utf8")
s=s.replace('d=min(1,max(0,(y-y0)/max(63,y1-y0)))',
'''# A shared baseline gives adjacent panels the same weight gradient.
        # The cutoff never follows individual pixel nicks of the lace contour.
        upper_y=211+.0028*(x-786)**2
        if control in {"skirt_back","skirt_lace_back"}: upper_y-=4
        d=min(1,max(0,(y-upper_y)/126))''')
s=s.replace('pin=smooth(contact[i],.18,.81)',
'''pin=smooth(contact[i],.07,.80)
        if control in {"skirt_front","skirt_lace"}:
            pin=max(pin,.68*smooth(x,864,947)*smooth(y,244,337))''')
s=s.replace('influence=(.14+.86*d)*(1-pin)\n        influence*=1-.82*w[i].get("skirt_gap_tab",0)',
'''gap=w[i].get("skirt_gap_tab",0)
        keep_legacy=max(pin,.91*gap,.16)
        influence=(.44+.43*d)*(1-keep_legacy)
        if sheet=="skirt_edge":
            keep_legacy=max(keep_legacy,.42)''')
s=s.replace('folded=smooth(d,.42,.96)','folded=smooth(d,.24,1.)')
s=s.replace('total={name:q*(1-influence) for name,q in w[i].items()}',
'''total={name:q*keep_legacy for name,q in w[i].items()}
        total["pelvis"]=total.get("pelvis",0)+(1-influence-keep_legacy)''')
s=s.replace('radians(s["root_angle"][j]*primary)','radians(s["root_angle"][j]*primary*.56)')
s=s.replace('radians(s["tip_angle"][j]*trailing)','radians(s["tip_angle"][j]*trailing*.65)')
r.write_text(s,encoding="utf8")
