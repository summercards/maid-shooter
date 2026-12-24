"""Finish the center rear design, registering the pendant on the same side of the waist bow as reference 02."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

P=Path(__file__).resolve().parents[1]
out=P/'Art/Poses'
cand=P/'Art/Candidates'
a=np.array(Image.open(cand/'Back_lean.png').convert('RGBA'))
alpha=a[:,:,3].copy()
lab,n=ndimage.label(alpha>12)
sizes=np.bincount(lab.ravel());sizes[0]=0
main=lab==np.argmax(sizes)
alpha[~ndimage.binary_dilation(main,iterations=2)] = 0
rgb=a[:,:,:3].copy()
hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)
gold=(hsv[:,:,0]<35)&(hsv[:,:,1]>45)&(rgb[:,:,0]>100)&(rgb[:,:,1]>65)&(rgb[:,:,1].astype(int)-rgb[:,:,2]>3)
region=np.zeros(alpha.shape,np.uint8)
cv2.fillPoly(region,[np.array([[534,288],[545,289],[550,301],[557,300],[560,307],[552,311],[562,327],[553,330],[543,311],[534,317],[530,310],[538,305]],np.int32)],1)
mask=cv2.dilate((gold & (region>0)).astype('uint8'),np.ones((3,3),np.uint8),iterations=2)*255
if np.count_nonzero(mask):
    base=cv2.inpaint(rgb,mask,4,cv2.INPAINT_TELEA)
    # Mirror the pendant alone under the chain on the screen-left hip.
    M=np.array([[-1.,0.,892.],[0.,1.,-21.]])
    pendant=cv2.warpAffine(rgb,M,(1024,1024))
    coverage=cv2.warpAffine(mask,M,(1024,1024)).astype(float)[:,:,None]/255
    rgb=np.uint8(np.rint(base*(1-coverage)+pendant*coverage))
    Image.fromarray(mask).save(cand/'B_pendant_edit_mask.png')
outim=Image.fromarray(np.dstack((rgb,alpha)))
outim.save(out/'B_source.png');Image.fromarray(alpha).save(out/'B_alpha.png')
outim.save(cand/'B_input.png')
