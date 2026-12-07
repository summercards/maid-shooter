from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8-sig")
s=s.replace('        upper=(Y<294)&(X>901)&(X<966)&~cap_hides\n        tip=(Y<259)&(X>789)&(X<930)&~cap_hides',
'''        limit=np.interp(np.arange(H),[222,238,252,267,280,297,313,331,350,372,392,408],
                        [884,901,912,920,926,930,933,936,941,946,952,959])[:,None]
        upper=(Y<409)&(Y>219)&(X>limit+.65)&(X<975)&~cap_hides
        tip=(Y<259)&(X>789)&(X<930)&~cap_hides
        rim=(Y>255)&(Y<405)&(X>=limit-1.0)&(X<=limit+.65)&~cap_hides
        coverage=np.clip((limit+.65-X)/1.65,0,1)
        art[rim,3]=np.rint(art[rim,3]*coverage[rim]).astype(np.uint8)''')
s=s.replace('    if part in {"skirt_front","skirt_lace","skirt_edge","skirt_bow","torso"}:',
            '    if part not in {"skirt_back","leg_left","leg_right","pelvis","sock_left","sock_right","shoe_left","shoe_right"}:')
p.write_text(s,encoding="utf-8")

