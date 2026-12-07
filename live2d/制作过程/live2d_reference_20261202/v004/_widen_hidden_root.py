from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8-sig")
s=s.replace('dest=p/"wide_sway_trial"/"layers"', 'smooth="--smooth" in sys.argv\ndest=p/("wide_sway_trial_smooth" if smooth else "wide_sway_trial")/"layers"')
s=s.replace('wrong=(X<edge-.1)&(Y>255)&(Y<363)&(X>622)&(left[...,3]>0)', '''
if smooth:
    choice=np.interp(np.arange(H),
        [213,221,231,241,252,268,285,301,318,334,349,363,381],
        [725,703,694,686,684,683,678,673,667,664,661,657,654])[:,None]
    wrong=(X<choice-.40)&(Y>212)&(Y<365)&(X>622)&(left[...,3]>0)
else:
    wrong=(X<edge-.1)&(Y>255)&(Y<363)&(X>622)&(left[...,3]>0)''')
s=s.replace('left[wrong]=0','''left[wrong]=0
if smooth:
    # Feather the new curved, normally hidden skin edge. Do not erase
    # pixels around the visible planted leg or the historical cut tips.
    roll=(X>=choice-.40)&(X<choice+1.20)&(Y>213)&(Y<362)&higher_cover("leg_left")
    factor=np.clip((X-choice+.4)/1.6,0,1)
    left[roll,3]=np.uint8(np.round(left[roll,3]*factor[roll]))
''')
p.write_text(s,encoding="utf-8")
