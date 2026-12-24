from source import *
im=np.array(Image.open(P/'Art/Candidates/Back_Design.png').convert('RGBA'))
mask=im[:,:,3];m=keep_main(mask>70)
im[cv2.dilate(m.astype('uint8'),np.ones((11,11),np.uint8))==0]=0
im[im[:,:,3]<12]=0
# The following authoring landmarks are in half-size design coordinates.
def place(x,y):
 k=max(0,min(1,(885-y)/464))
 return round(681+(x-178)*.919+29*k,3),round(902+(y-1086)*.860-.004*(x-178),3)
points={'Foot.L':(178,1086),'Foot.R':(807,1064),'Hips':(413,352),'Chest':(485,268),'Head':(495,166),'Shoulder':(556,264),'Palm.R':(502,292),'Palm.L':(463,295),'Knee.L':(337,662),'Knee.R':(628,663),'Crown':(493,89),'Hair.L':(400,163),'Hair.R':(578,170)}
knots=[(x,y) for y in [0,421,885,1168] for x in [0,305,585,875]]+list(points.values())
src=[[2*x,2*y] for x,y in knots];dst=[place(x,y) for x,y in knots]
a=remap(cv2.GaussianBlur(im,(3,3),.69),src,dst);a[a[:,:,3]<9]=0
Image.fromarray(a).save(S/'B.png');proof(a,'B')
info=json.loads((S/'side_points.json').read_text())
info['B']={'points':{k:place(*a) for k,a in points.items()},'source':{k:[2*x,2*y] for k,(x,y) in points.items()},'warp':[src,dst],'inferred':['Palm.R','Palm.L']}
(S/'anchors.json').write_text(json.dumps(info,indent=1,ensure_ascii=False))
print(info['B']['points'])
