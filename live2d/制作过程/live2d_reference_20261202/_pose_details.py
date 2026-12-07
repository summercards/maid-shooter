from PIL import Image
from pathlib import Path
p=Path(__file__).parent
out=Image.new('RGBA',(1300,680),(36,36,40,255))
for i,name in enumerate(['blender_rest','blender_joint_pose']):
 img=Image.open(p/(name+'.png')).convert('RGBA')
 out.alpha_composite(img.crop((615,135,965,415)).resize((680,544)),dest=(650*i,123))
 out.alpha_composite(img.crop((905,145,1119,234)).resize((428,178)),dest=(650*i,0))
out.save(p/'_pose_details.png')
