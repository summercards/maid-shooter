from pathlib import Path
from PIL import Image, ImageChops

def row(index):
    return Image.open(root/f'frame_{index:02}.png').convert('RGBA')
def counts(left,right):
    d=ImageChops.difference(left,right)
    bands=d.split()
    ext=d.getextrema()
    return sum(any(values) for values in zip(*(b.getdata() for b in bands))),ext
root=Path(__file__).parents[1]/'sequence'
neutral=row(1)
print('frame 1 vs 13, changed RGBA pixels and extrema',counts(neutral,row(13)))
for label,box in [('left_ankle',(480,810,604,904)),('right_ankle',(1065,817,1165,908)),('left_sole',(480,858,604,904)),('right_sole',(1065,858,1165,908))]:
    print(label, {i: counts(neutral.crop(box),row(i).crop(box))[0] for i in (2,3,5,6,8,12,13)})

