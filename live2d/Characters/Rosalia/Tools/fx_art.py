"""Extract the sprite flash and casing from the supplied art onto a fixed 256×128 RGBA FX page."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
import cv2
P=Path(__file__).resolve().parents[1];raw=Image.open(P/'References/01_Left.jpg').convert('RGB')
# Direct the collocated, near-white core with a narrow shape matte. Soft orange pen strokes retain their source RGB.
box=(1523,216,1647,318);q=np.asarray(raw.crop(box));f=q.astype(float);sat=f.max(2)-f.min(2)
alpha=np.uint8(255*np.clip((sat-8)/75,0,1))
keep=np.zeros(alpha.shape,'uint8')
cv2.fillPoly(keep,[np.int32([(0,40),(20,17),(19,36),(40,11),(29,34),(68,4),(49,33),(76,29),(61,41),(123,47),(66,52),(81,61),(47,55),(62,82),(35,61),(43,83),(24,64),(20,88),(12,65),(0,68)])],255)
alpha=cv2.bitwise_and(alpha,cv2.dilate(keep,np.ones((5,5),np.uint8)))
core=np.zeros_like(alpha);cv2.fillPoly(core,[np.int32([(0,47),(15,37),(15,43),(34,29),(25,44),(52,28),(39,44),(84,47),(43,51),(53,58),(29,53),(37,65),(21,57),(19,67),(13,56),(0,59)])],255)
alpha=np.maximum(alpha,cv2.GaussianBlur(core,(3,3),.65));alpha[:36,:5]=0;alpha[64:,:5]=0
flash=Image.fromarray(np.dstack((q,alpha)));out=Image.new('RGBA',(256,128));out.alpha_composite(flash,(2,6))
e=np.asarray(raw.crop((1510,328,1540,361)));ef=e.astype(float);strength=np.maximum((ef.max(2)-ef.min(2)-10)/45,(220-ef.min(2))/65);ea=np.uint8(np.clip(strength,0,1)*255)
case=Image.fromarray(np.dstack((e,ea)));out.alpha_composite(case,(155,30))
out.save(P/'Textures/Rosalia_FX.png')
