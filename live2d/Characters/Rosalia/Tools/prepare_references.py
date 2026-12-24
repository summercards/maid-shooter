"""Extract the two original silhouettes, keeping their native canvas coordinates."""
from pathlib import Path
import json
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[1]
POSES = ROOT / "Art/Poses"
CAND = ROOT / "Art/Candidates"


def extract(view, filename):
    rgb = np.array(Image.open(ROOT / "References" / filename).convert("RGB"))
    h, w = rgb.shape[:2]
    sample = rgb.astype(np.float32)
    sat = sample.max(2) - sample.min(2)
    if view == 'L':
        # The portrait, muzzle light and three flying cases are outside the idle silhouette.
        roi = np.zeros((h, w), np.uint8)
        clip = [[723,938],[721,814],[755,723],[790,711],[812,590],[801,482],
                [833,344],[846,139],[1060,50],[1340,42],[1440,157],
                [1446,219],[1532,244],[1532,288],[1460,304],[1452,380],
                [1434,433],[1304,519],[1321,666],[1470,847],[1455,938]]
        cv2.fillPoly(roi,[np.array(clip,np.int32)],1)
        tip=np.zeros_like(roi)
        cv2.fillPoly(tip,[np.array([[1498,260],[1506,262],[1513,262],[1517,263],[1521,262],[1525,264],[1527,266],[1527,272],[1524,275],[1521,277],[1518,276],[1510,277],[1498,278]],np.int32)],1)
        roi[:,1502:] &= tip[:,1502:]
        # The two values of the printed checker are almost neutral and brighter than the ink.
        seed = ((sat > 26) | (sample.min(2) < 202)) & roi.astype(bool)
        soft = np.maximum(np.clip((sat - 8)/21,0,1),np.clip((230-sample.min(2))/28,0,1))
    else:
        roi = np.ones((h,w),np.uint8)
        bright = sample.max(2)
        seed = (bright > 18)
        soft = np.clip((bright - 5)/18,0,1)
    closed = cv2.morphologyEx(seed.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3,3),np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(closed)
    solid = labels == (1 + np.argmax(stats[1:,cv2.CC_STAT_AREA]))
    # Tag actual negative spaces in the reference. White specular highlights and
    # almost-black fabric folds stay opaque even when their RGB matches the matte.
    open_points = {
        'L': [(1324,315),(1104,266),(1297,255),(950,248),(1242,216),(1010,224),
              (1233,226),(940,209),(1115,173),(999,160),(1116,160),(986,151),
              (1167,147),(1037,147),(1094,133),(1116,113),(1188,118),(1183,100)],
        'R': [(421,408),(300,399),(932,373),(298,368),(318,365),(309,305),
              (404,289),(376,267),(898,265),(860,241),(369,235),(653,215),
              (797,190),(739,191),(391,177),(462,112),(668,337),(625,339),
              (788,341),(846,322),(835,291),(664,182)]
    }[view]
    filled = nd.binary_fill_holes(solid)
    gaps = filled & ~solid
    lab, count = nd.label(gaps)
    keep = {lab[y,x] for x,y in open_points} - {0}
    solid = filled & ~np.isin(lab,list(keep))
    inner = cv2.erode(solid.astype(np.uint8),np.ones((3,3),np.uint8))
    edge = cv2.dilate(solid.astype(np.uint8),np.ones((3,3),np.uint8))
    alpha = np.maximum(inner, soft*edge)*roi
    if view=='L':
        # Remove white-gray JPEG matte where the transparent edge mixes with the checker.
        bg = np.array([247,246,249],np.float32)
    else:
        bg = np.zeros(3,np.float32)
    denom = np.maximum(alpha[:,:,None],0.04)
    straight = np.clip((sample - (1-alpha[:,:,None])*bg)/denom,0,255).astype(np.uint8)
    result=Image.fromarray(np.dstack((straight,np.uint8(np.rint(alpha*255)))))
    result.save(POSES / f'{view}_source.png')
    result.getchannel('A').save(POSES / f'{view}_alpha.png')
    return result


if __name__ == "__main__":
    for view, filename in [('L','01_Left.jpg'),('R','02_Right.jpg')]:
        full = extract(view,filename)
        box = full.getchannel('A').getbbox()
        tile=full.crop(box)
        tile.thumbnail((940,940),Image.Resampling.LANCZOS)
        square=Image.new('RGBA',(1024,1024))
        offset=((1024-tile.width)//2,(1024-tile.height)//2)
        square.alpha_composite(tile,offset)
        square.save(CAND/f'{view}_clean.png')
        if not (CAND/f'{view}_input.png').exists():
            square.save(CAND/f'{view}_input.png')
        rec=dict(source_box=box,input_box=[*offset,tile.width,tile.height],canvas=[1024,1024])
        (CAND/f'{view}_clean.json').write_text(json.dumps(rec,indent=2))
        print(view,rec)
