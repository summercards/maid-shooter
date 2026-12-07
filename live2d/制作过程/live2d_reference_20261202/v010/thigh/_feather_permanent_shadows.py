from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8-sig")
s=s.replace('reuse=.81*(has_refine&its_skin)','reuse=.43*ndi.gaussian_filter((has_refine&its_skin).astype(float),3.25)')
start=s.index('    v0=np.maximum(band,np.maximum(dead')
end=s.index('    result=src*',start)
s=s[:start]+'''    broad=(1-smooth(-d,13,31))*(1-smooth(d,16,40))*xfade*yfade
    target_ink=ndi.gaussian_filter((dead|((abs(d)<13)&marked)).astype(float),2.7)
    v0=np.maximum(broad,target_ink*.89)
    v0=ndi.gaussian_filter(v0,1.8)
    real_rim=ndi.gaussian_filter(genuine_rim.astype(float),1.90)
    v0*=1-.89*real_rim
    v0*= (Y<408)&(alpha>0)&(X>=xlo)&(X<xhi)&(Y>=ylo)&(Y<=yhi)
''' + s[end:]
p.write_text(s,encoding="utf-8")

