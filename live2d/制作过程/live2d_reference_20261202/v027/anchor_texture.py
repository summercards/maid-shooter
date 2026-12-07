from anchor_uv import *
for f in (1,5,6,7,8,10):
    print(f,[(u,tuple(round(a,1) for a in forward_uv("skirt_lace",f,np.array(u)))) for u in ((13,953),(18,958),(12,965),(20,973),(21,975.3),(26,964))])
for bx in [(539,493,577,527),(538,482,570,514),(540,502,578,542),(531,505,566,532),(552,505,580,542)]:
    x,y,u,v=bx
    ar=atlas[y:v,x:u]
    print(bx,ar[...,3].min(),ar[...,:3].mean(0).mean(0),ar[...,:3].min(),ar[...,:3].max())

