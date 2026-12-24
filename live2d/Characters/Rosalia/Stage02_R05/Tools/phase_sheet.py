"""Measured joint orientation in the local head frame, aligned with source action shots."""
from review_film import *
def delay_sheet():
    w,h=1650,1125
    im=Image.new('RGB',(w,h),base)
    txt(im,(32,23),'罗莎莉娅    /    R05       ·       左右到位回摆',20,rose)
    txt(im,(31,59),'长卷发的上扬与回落',36,ink,True)
    txt(im,(w-32,75),'24 fps     /     角度相对头部与首帧，正值为向上转动',20,quiet,False,'rt')
    d=ImageDraw.Draw(im)
    for j,side in enumerate(('Left','Right')):
        name=studies[side]
        y=119+j*475
        box=(752,44,1308,334) if j==0 else (750,76,1246,336)
        k=key(side[0],'Wave')
        fmax=movement[name][k]['joint_peak_frames']
        txt(im,(33,y),labelled[side]+'主卷',24,rose,True)
        txt(im,(181,y+4),f'首节到末节相隔 {fmax[-1]-fmax[0]} 帧',19,quiet)
        for col,(f,what) in enumerate(zip([fmax[0],fmax[2],fmax[-1],19],['发根段上扬','中段跟随','卷梢跟上','反向回摆'])):
            x=31+col*400
            tile(im,(x,y+40,x+389,y+269))
            reg=paste(im,source(cache,'native',name,f,box),(x+1,y+44,x+388,y+238))
            graph(im,name,f,'Wave',box,reg)
            txt(im,(x+12,y+243),f'F{f:02d}    {what}',17,ink)
        a=np.asarray([angles[name][str(f)][k]['local'] for f in range(1,36)])
        u=np.diff(a,axis=1)
        turn=np.unwrap(np.arctan2(-u[:,:,1],u[:,:,0]),axis=0)
        turn=np.degrees(turn-turn[0])*(1 if side=='Right' else -1)
        xmax=1615
        def point(f,z):
            return (round(295+(f-1)/34*(xmax-300)),round(y+372-z*4.6))
        for z in (10,0,-10):
            line(im,point(1,z),point(35,z),rule if not z else '#333542')
            txt(im,(282,point(1,z)[1]),str(z)+'°',16,quiet,False,'rm')
        for f in (1,4,7,10,13,16,19,22,25,28,31,35):
            x,_=point(f,0)
            txt(im,(x,y+441),str(f),15,quiet,False,'mt')
        for i,(index,part,col) in enumerate([(0,'首节','#81dcd4'),(2,'中段','#ffc375'),(5,'末节',rose)]):
            x0,y0=39,y+312+i*44
            line(im,(x0,y0+9),(x0+25,y0+9),col,3)
            txt(im,(x0+40,y0),f'{part}    F{fmax[index]:02d}',18,col,True)
            tr=[point(i+1,z) for i,z in enumerate(turn[:,index])]
            d.line(tr,fill=col,width=3,joint='curve')
            x,y1=tr[fmax[index]-1]
            d.ellipse((x-5,y1-5,x+5,y1+5),fill=col,outline=base)
    txt(im,(32,1086),'图中圆点标出首节、第 3 节、第 6 节的上扬峰值。帧号取自各自的 35 帧动作，画面与曲线均来自同一份 Blender 工程。',18,quiet)
    im.save(D/'左右回摆与骨节峰值.png')
if __name__=='__main__':delay_sheet()
