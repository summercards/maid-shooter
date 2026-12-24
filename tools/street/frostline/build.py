"""Build editable Blender parts & matching draw-call batches in the V109 coordinate frame.
All painted surfaces use the five NB3 sheets. No source pixels are changed here.
Usage from the project root: python3 tools/street/frostline/build.py [--white]
"""
import collections, json, math, random, sys
from pathlib import Path
root=Path(__file__).resolve().parents[3]/'live2d/Scenes/Frostline'
white='--white' in sys.argv
rng=random.Random(70231)
parts=[]
contacts=[]
serial=collections.Counter()
tiles={} if white else {k:'../Textures/'+v+'.webp' for k,v in {
 'Pacific':'Sky','Asphalt':'Road','Buildings':'Shops','Town':'Towers','Palms':'Props','Drape':'Props'
}.items()}
group='Highway'
def color(hex):
    return tuple(((i/255+.055)/1.055)**2.4 if i>10 else i/3294.6 for i in bytes.fromhex(hex))
def shade(rgb,s):
    if isinstance(rgb,str):rgb=color(rgb)
    if isinstance(rgb,(int,float)):rgb=(rgb,)*3
    return tuple(round(min(c*s,1),5) for c in rgb)
def begin(label,material='Paint'):
    global obj
    serial[label]+=1
    obj=dict(group=group,label=label+'_%03d'%serial[label],name=material,pos=[],index=[],color=[],uv=[])
    parts.append(obj)
def xyz(v):
    return (round(v[0],5),round(v[2],5),round(-v[1],5))
def quad(a,b,c,d,tint=1,uv=(0,0,1,1),bottom=1):
    n=len(obj['pos'])//3
    top=shade(tint,1); bot=shade(tint,bottom)
    for v in (a,b,c,d):obj['pos'].extend(xyz(v))
    obj['color'].extend(top+top+bot+bot)
    u,v,r,t=uv
    obj['uv'].extend([u,v,r,v,r,t,u,t])
    obj['index'].extend([n,n+1,n+2,n,n+2,n+3])
def floor(x1,y1,x2,y2,z,tint=1,uv=(0,0,1,1)):
    quad((x1,y2,z),(x2,y2,z),(x2,y1,z),(x1,y1,z),tint,uv)
def wall(x1,y1,x2,y2,lo,hi,tint,uv=(0,0,1,1),bottom=1):
    quad((x1,y1,hi),(x2,y2,hi),(x2,y2,lo),(x1,y1,lo),tint,uv,bottom)
def block(x,y,base,w,l,h,tint):
    a,b=x-w/2,x+w/2
    c,d=y-l/2,y+l/2
    z=base+h
    wall(a,c,b,c,base,z,tint,bottom=.77)
    wall(b,c,b,d,base,z,shade(tint,.77),bottom=.8)
    wall(b,d,a,d,base,z,shade(tint,.57))
    wall(a,d,a,c,base,z,shade(tint,.64),bottom=.8)
    floor(a,c,b,d,z,shade(tint,1.28))
    floor(a,c,b,d,base,shade(tint,.37))
def rod(a,b,r,tint):
    # Prismatic beams with a vertical cross section, for lamps and cables.
    x,y,z=a; X,Y,Z=b
    d=max(.0001,math.hypot(X-x,Y-y))
    u,v=(Y-y)*r/d,-(X-x)*r/d
    wall(x+u,y+v,X+u,Y+v,z-r,z+r,tint) if z==Z else quad(
        (x+u,y+v,z+r),(X+u,Y+v,Z+r),(X+u,Y+v,Z-r),(x+u,y+v,z-r),tint)
    quad((x-u,y-v,z+r),(X-u,Y-v,Z+r),(X-u,Y-v,Z-r),(x-u,y-v,z-r),shade(tint,.7))
    quad((x-u,y-v,z+r),(X-u,Y-v,Z+r),(X+u,Y+v,Z+r),(x+u,y+v,z+r),shade(tint,1.4))
    quad((x-u,y-v,z-r),(X-u,Y-v,Z-r),(X+u,Y+v,Z-r),(x+u,y+v,z-r),shade(tint,.5))
def tile(n):
    # Half-texel bleed protection plus a gutter for mipmapped oblique views.
    x=(n%2)*.5;y=(n//2)*.5
    return x+.008,y+.008,x+.492,y+.492
def chip(label,x,y,bottom=.129):
    contacts.append([group,label,round(x,4),round(y,4),bottom])
def contact(x,y,w,h,z=.129):
    if not white:
        begin('GroundShade','Contact')
        floor(x-w/2,y-h/2,x+w/2,y+h/2,z+.004,1)
stone='a1a9ae' if white else '727975'
steel='818d94' if white else '313c46'
concrete='c0c8cc' if white else '919794'
light='f3f5f8' if white else 'c5c5bb'
yellow='ecedeb' if white else 'c7a157'
# Keep long surfaces in place. Texture coordinates track distance, including the
# joint after exactly 246 m of travel. Only marks and props are recycled.
begin('Pavement','Asphalt')
floor(-9.5,-40,9.5,305,-.005,'969ea3' if white else .86,(0,-305/19,1,40/19))
begin('Pavements')
for s in (-1,1):
    block(24.75*s,130,-.4,30.6,350,.529,stone)
    block(9.50*s,130,.0,.22,350,.213,concrete)
    floor(s*9.075,-40,s*9.205,305,.011,light)
    floor(s*9.26,-40,s*9.39,305,.013,steel)
    floor(s*.07,-40,s*.14,305,.013,yellow)
# A cylindrical matte at optical infinity. The distant leaning tower is just
# to the left of the road centre so the openings of both side shots see it.
group='Horizon'
begin('StormSky','Pacific')
for i in range(72):
    def polar(j):
        a=(j/72-.5)*math.pi*1.28
        return math.sin(a)*322,math.cos(a)*322
    p,q=polar(i),polar(i+1)
    # Spread the centre of the plate across a wider field for the 38 mm
    # side shots. Continue the top cloud colour above the low horizon.
    def sky_u(j):return .403+.398*math.tanh((j/72-.5)*3.42)
    for lo,hi,v1,v2 in [(-14,146,.012,1),(146,318,.002,.012)]:
        wall(*p,*q,lo,hi,'d8e0e5' if white else 1,(sky_u(i),v1,sky_u(i+1),v2))
# Foreground and rear facade sides use the same architectural family.
def tower(s,y0,y1,x,w,tiers,shop,skin,depth):
    height=.129+5.25
    sign=1 if s<0 else -1
    a,b=(y0,y1) if s<0 else (y1,y0)
    far=x+s*depth
    chip('Block',x,(a+b)*.5)
    base='bdc7cf' if white else .97
    family=[1,.82,.89,.98][skin]
    begin('Shop_%d'%shop,'Buildings')
    wall(x,a,x,b,.129,height,base,tile(shop),.74)
    for side,dim in ((y0,.89),(y1,.55)):
        wall(min(x,far),side,max(x,far),side,.129,height,shade(base,dim),tile(2 if shop!=2 else 3),.69)
    begin('Tower_%d'%skin,'Town')
    for j in range(tiers):
        lo=height+j*w
        upper='c9d0d2' if white else family
        wall(x,a,x,b,lo,lo+w,upper,tile(skin),.8)
        wall(min(x,far),y0,max(x,far),y0,lo,lo+w,shade(upper,.69),tile(skin),.79)
        wall(max(x,far),y1,min(x,far),y1,lo,lo+w,shade(upper,.55),tile(skin))
        wall(far,b,far,a,lo,lo+w,shade(upper,.65),tile(skin))
    begin('Cornice')
    mid=(a+b)*.5
    span=y1-y0
    block(x-s*.12,mid,height-.09,.50,span+.03,.21,stone)
    block(x-s*.17,mid,height-.18,.44,span,.10,steel)
    block((x+far)/2,mid,height+w*tiers,depth+.18,span+.2,.27,stone)
    block(x-s*.06,y0+.13,.129,.31,.25,5.18,concrete)
    if shop in (0,2):
        block(x-.47*s,mid+.145*sign*span,3.30,.98,span*.665,.13,'a1aaae' if white else ('394e5e' if shop==0 else '767671'))
        block(x-.88*s,mid+.145*sign*span,3.09,.09,span*.67,.25,stone if white else '374353')
    if shop==0:
        # A two-sided projecting pharmacy sign gives the near corner depth.
        sy=mid+.435*span
        begin('CrossBracket')
        block(x-s*.76,sy,4.76,1.72,.11,.11,steel)
        block(x-s*1.33,sy,3.61,1.02,.24,1.08,steel)
        if not white:
            block(x-s*1.33,sy-.122,3.675,.89,.016,.95,'6d5038')
        begin('PharmacyLamp','Lantern')
        for offset in (-.13,.13):
            block(x-s*1.33,sy+offset,4.01,.75,.018,.25,light if white else 'ffbb61')
            block(x-s*1.33,sy+offset,3.77,.25,.018,.74,light if white else 'ffbb61')
    if not white:
        begin('RoofDrain')
        block(x-s*.17,y0+.41,.13,.115,.115,min(17,height+w*tiers-.13),'424b51')
        for z in (.6,1.9,3.2,4.8,6.2,8.5):
            block(x-s*.17,y0+.41,z,.16,.16,.065,'636766')
        if skin==2:
            begin('TornCanvas','Drape')
            uv=(1929/2720,151/1530,2586/2720,625/1530)
            wall(x-s*.31,mid-1.8*sign,x-s*.31,mid+1.8*sign,5.6,8.2,.9,uv)
def lamp(s,y,signal):
    x=s*10.04
    chip('Lamp',x,y)
    contact(x,y,1.15,1.1)
    begin('Signal' if signal else 'Lamp')
    block(x,y,.129,.32,.32,.13,steel)
    block(x,y,.259,.22,.22,.86,steel)
    block(x,y,1.119,.126,.126,6.28,steel)
    rod((x,y,6.59),(s*8.7,y,7.47),.064,steel)
    rod((s*8.7,y,7.47),(s*7.82,y,7.52),.058,steel)
    block(s*7.66,y,7.37,.78,.25,.16,steel)
    if signal:
        rod((x,y,5.61),(s*5.72,y,5.84),.065,steel)
        rod((x,y,5.97),(s*8.13,y,5.71),.038,steel)
        block(5.78*s,y,4.64,.46,.37,1.21,steel)
        block(x,y,2.43,.46,.39,.67,steel)
        for l in range(3):
            block(5.78*s,y-.192,4.75+.36*l,.255,.08,.25,'58606a' if white else '16212a')
    begin('LampLED','Lantern')
    block(s*7.66,y,7.345,.58,.22,.06,light if white else 'f0bc78')
    if signal:
        block(5.78*s,y-.25,5.474,.217,.03,.192,light if white else 'ff6731')
        block(x,y-.2,2.72,.23,.025,.09,light if white else 'f8b659')
def barrier(s,x,y):
    begin('ConcreteBarricade')
    block(x,y,.129,2.34,.68,.24,stone)
    block(x,y,.369,2.24,.39,.75,concrete)
    chip('ConcreteBarricade',x,y)
    if not white:
        wall(x-1.1,y-.199,x+1.1,y-.199,.45,1.03,'c09d52')
        for i in range(5):
            u=x-1.09+i*.418
            quad((u+.204,y-.21,1.03),(u+.396,y-.21,1.03),(u+.196,y-.21,.45),(u,y-.21,.45),'343b3f')
        for xx in (-.8,.8):
            block(x+xx,y-.32,.14,.32,.1,.125,'33393d')
        block(x,y-.067,1.12,1.86,.26,.045,'686e6b')
    contact(x,y,3.15,1.32)
def tree(s,y,i,h):
    x=s*10.82
    chip('WinterTree',x,y)
    contact(x,y,2,1.3)
    if white:
        begin('BareTree','Palms')
        block(x,y,.129,.27,.25,h*.69,steel)
        for j in (-1,1):
            rod((x,y,.39*h),(x+j*.21*h,y,.86*h),.073,steel)
        return
    # The root of each sprite is measured from the alpha channel. It sits
    # on the pavement even though the bottom pixels of the sheet are empty.
    begin('WinterTree','Palms')
    u,v,r,t,axis=[(64,98,869,1452,390),(928,78,1825,1445,1380)][i]
    width=h*(r-u)/(t-v)
    for facing in [0,.5*math.pi]:
        angle=facing+(.32 if s==1 else -.32)
        dx,dy=math.cos(angle)*width,math.sin(angle)*width
        p=(axis-u)/(r-u)
        wall(x-p*dx,y-p*dy,x+(1-p)*dx,y+(1-p)*dy,.129,h+.129,.87,(u/2720,v/1530,r/2720,t/1530),.64)
def sandbag(s,x,y,kind):
    chip('Sandbags' if kind else 'Masonry',x,y)
    if white:
        begin('Rubble')
        block(x,y,.129,1.5,.84,.53,stone)
        return
    contact(x,y,2.92,1.15)
    begin('Sandbags' if kind else 'Masonry','Palms')
    u,v,r,t=(1890,720,2615,1001) if kind else (1875,1090,2640,1454)
    wall(x-1.14,y-s*.395,x+1.14,y+s*.395,.129,.129+2.4*(t-v)/(r-u),.81,(u/2720,v/1530,r/2720,t/1530),.67)
    begin('RubbleFoot')
    block(x,y+.37,.129,1.16,.46,.16,'434745')
def cable(x,a,b,z):
    begin('HangingWire')
    for k in range(6):
        def path(u):
            return (x,a+u*(b-a),z-2.66*u*(1-u))
        rod(path(k/6),path((k+1)/6),.023,steel)
# Measured 61.5 m modules. Keep the intersection and facade setbacks varied.
shops=[[[2,0,3,2,3],[2,1,2,3,1]],[[3,2,3,1,2],[3,2,0,3,2]],
       [[3,1,2,3,0],[1,3,2,3,2]],[[2,3,2,1,3],[3,2,3,0,2]]]
for k in range(4):
    group='Strip'+str(k)
    start=3+61.5*k
    # Aged markings sit above the road, and below game markers.
    begin('Markings')
    for s in (-1,1):
        for i in range(41):
            y=3+i*6
            if not start<=y<start+61.5:continue
            if 27.8<(y-3)%61.5<41.0:continue
            floor(s*3.446,y,s*3.554,y+2.4,.019,shade(light,rng.uniform(.62,.88)))
    for cross in [28.42,39.65]:
        y=start+cross
        for i in range(-11,12):
            x=.76*i
            floor(x-.195,y,x+.195,y+2.04,.019,shade(light,rng.uniform(.52,.79)))
    for side,s in enumerate((-1,1)):
        # Street-facing returns on the cross street give each corner depth.
        spans=[(0,15.9),(16.04,28.35),(37.3,45.85),(46,53.8),(53.95,61.4)]
        for j,(a,b) in enumerate(spans):
            setback=[.28,.0,.5,.04,.0][j]+(k%2)*.14
            tower(s,start+a,start+b,s*(13.55+setback),[14,13,11,12,11][j],
                  1+((k*3+side+j*2)%3),shops[k][side][j],(k+j+2*side)%4,12.8)
        begin('FarStreet','Town')
        for i in (0,1):
            x=(28+10*i)*s
            wall(x,start,x,start+61.5,.129,23+11*i,'90989e' if white else .58,tile(3-i))
        begin('Paving')
        for i in range(41):
            y=start+1.5*i
            floor(9.625*s,y,13.65*s,y+1.485,.13,shade(stone,.89+.14*rng.random()))
            floor(9.395*s,y,9.605*s,y+.016,.215,steel)
        if not white:
            for i in range(41):
                y=start+1.5*i
                floor(9.6*s,y,13.65*s,y+.028,.132,'535d5e')
            for x in [10.3,11.84,13.33]:
                floor(s*x,start,s*(x+.024),start+61.5,.133,'4b545b')
        for y in [start+7,start+25.8,start+46]:
            lamp(s,y,y==start+25.8)
        if not white:
            for height in [5.36,5.63]:
                for a,b in [(7,25.8),(25.8,46),(46,68.5)]:
                    cable(s*10.04,start+a,start+b,height)
        for j,off in enumerate([3.48,25.6,38.7,54.25]):
            tree(s,start+off+(1.25 if s<0 else 2.32), (k+j+side)%2,6.12+((j*3+k+side)%5)*.47)
        for j,off in enumerate([4.76,15.24,23.92,43.2,58.9]):
            sandbag(s,s*(11.48+(.82 if j%2 else 0)),start+off,(j+k+side)%2)
        if k%2!=side:
            for off in [12,20.1,34.6]:
                barrier(s,10.92*s,start+off)
        if not white:
            begin('KerbDamage')
            for i in range(28):
                y=start+rng.uniform(.5,61)
                a=rng.uniform(.075,.22)
                x=s*rng.uniform(8.78,9.2)
                block(x,y,-.005,a,a*1.2,a*.44,rng.choice(['414b52','4c555a','666768']))
            for y in [start+9.3,start+38.3,start+51.5]:
                floor(8.71*s,y,9.34*s,y+1.17,.017,'232c35')
                for j in range(10):
                    floor(8.75*s,y+.09+j*.103,9.29*s,y+.118+j*.103,.022,'444d56')
            # Continuous painted edge darkening along the gutter.
            begin('GutterShader','Shade')
            floor(s*9.255,start,s*9.385,start+61.5,.021,'303c43')
batches={}
for o in parts:
    k=o['group'],o['name']
    b=batches.setdefault(k,dict(group=k[0],name=k[1],pos=[],color=[],uv=[],index=[]))
    n=len(b['pos'])//3
    b['index'].extend(n+i for i in o['index'])
    for attr in ['pos','color','uv']:b[attr].extend(o[attr])
name='white' if white else 'city'
data=dict(tiles=tiles,white=white,objects=parts,batches=list(batches.values()))
(root/f'Assets/{name}.json').write_text(json.dumps(data,separators=(',',':')))
(root/f'Review/{name}-supports.json').write_text(json.dumps(contacts,indent=1))
print(name,'objects',len(parts),'batches',len(batches),'triangles',sum(len(p['index']) for p in parts)//3,'supports',len(contacts))
