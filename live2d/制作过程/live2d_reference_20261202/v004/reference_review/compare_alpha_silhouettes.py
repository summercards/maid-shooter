"""Compare projected image silhouettes, registered by planted feet."""
from pathlib import Path
from PIL import Image
import argparse
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"_pydeps"))
import numpy as np
from scipy import ndimage as ndi

SOURCE_BOXES = {
    "outer_skirt_left": (284, 112, 395, 189),
    "near_elbow": (541, 147, 613, 218),
    "head_crown": (475, 21, 597, 85),
}
SHOES_SRC=((240,437,319,479),(529,439,615,479))
SHOES_DST=((470,854,618,938),(1048,857,1190,938))
SOURCE_FRAMES=tuple(range(12,33))
REFERENCE_REST=(12,13,14,15,16,17)
REFERENCE_WINDOW=tuple(range(18,28))

def load_frame(path, source=False):
    arr=np.asarray(Image.open(path).convert("RGBA"))
    if not source:
        return arr[:,:,3] >= 179
    rgb=arr[:,:,:3].astype(np.int16)
    r,g,b=rgb.transpose(2,0,1)
    return g-np.maximum(r,b)<=38

def make_frames(directory, pattern, first, last, source=False):
    return {frame:load_frame(directory / (pattern % frame), source) for frame in range(first,last+1)}

def crop(mask, box, keep_min_area):
    x0,y0,x1,y1=box
    patch=mask[y0:y1,x0:x1]
    labels,count=ndi.label(patch)
    if count==0:
        raise ValueError(f"No silhouette in {box}.")
    sizes=np.bincount(labels.ravel())
    legal=sizes>=keep_min_area
    legal[0]=False
    yy,xx=np.nonzero(legal[labels])
    if not len(xx):
        raise ValueError(f"No sufficiently large silhouette in {box}.")
    return xx+x0,yy+y0

def shoe_stations(mask, boxes):
    return [tuple(float(x) for x in (np.median(xs),np.quantile(ys,.991))) for xs,ys in (crop(mask,box,25) for box in boxes)]

def register(src,dst):
    sl,sr=shoe_stations(src,SHOES_SRC)
    dl,dr=shoe_stations(dst,SHOES_DST)
    scale=(dr[0]-dl[0])/(sr[0]-sl[0])
    x_offset=dl[0]-sl[0]*scale
    y_offset=((dl[1]+dr[1])-scale*(sl[1]+sr[1]))/2
    return scale,x_offset,y_offset

def transform_box(box, reg):
    scale,x_offset,y_offset=reg
    x0,y0,x1,y1=box
    return tuple(round(a*scale+shift) for a,shift in ((x0,x_offset),(y0,y_offset),(x1,x_offset),(y1,y_offset)))

def stations(mask,boxes,area_cutoff):
    sx,sy=crop(mask,boxes["outer_skirt_left"],area_cutoff)
    ex,ey=crop(mask,boxes["near_elbow"],area_cutoff)
    hx,hy=crop(mask,boxes["head_crown"],area_cutoff)
    return {
        "outer_skirt_left": float(np.quantile(sx,.008)),
        "near_elbow": float(np.quantile(ey,.989)),
        "head_crown": float(np.quantile(hy,.008)),
    }

def envelope(tracks, rests, comparison):
    rest={key:float(np.median([tracks[i][key] for i in rests])) for key in SOURCE_BOXES}
    response={}
    for key, direction in (("outer_skirt_left",-1),("near_elbow",1),("head_crown",-1)):
        changes={i:(tracks[i][key]-rest[key])*direction for i in comparison}
        peak=max(changes,key=changes.get)
        trough=min(changes,key=changes.get)
        response[key]={"rest":round(rest[key],3),"peak_frame":peak,"excursion_px":round(changes[peak],3),
                       "opposite_peak_frame":trough,"opposite_excursion_px":round(changes[trough],3),
                       "full_span_px":round(changes[peak]-changes[trough],3)}
    return response

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('sequence',type=Path)
    cli.add_argument('--report',type=Path,required=True)
    args=cli.parse_args()
    src=make_frames(HERE/"frames","frame_%03d.png",12,32,True)
    dst=make_frames(args.sequence,"frame_%02d.png",1,13)
    registration=register(src[17],dst[1])
    scale,dx,dy=registration
    boxes={key:transform_box(box,registration) for key,box in SOURCE_BOXES.items()}
    raw_reference={i:stations(m,SOURCE_BOXES,18) for i,m in src.items()}
    raw_candidate={i:stations(m,boxes,60) for i,m in dst.items()}
    reference=envelope(raw_reference,REFERENCE_REST,REFERENCE_WINDOW)
    candidate=envelope(raw_candidate,(1,13),tuple(range(2,12)))
    comparison={}
    for key in SOURCE_BOXES:
        expected=reference[key]['excursion_px']*scale
        measured=candidate[key]['excursion_px']
        comparison[key]={"source_peak_frame":reference[key]['peak_frame'],
                         "candidate_peak_frame":candidate[key]['peak_frame'],
                         "converted_source_px":round(expected,3),
                         "candidate_px":measured,
                         "fraction_of_source":round(measured/expected,3) if expected>0 else None,
                         "source_full_span_converted_px":round(reference[key]['full_span_px']*scale,3),
                         "candidate_full_span_px":candidate[key]['full_span_px']}
    rep={"sequence":str(args.sequence),"source_reference_frames":list(REFERENCE_WINDOW),
         "registration":{"scale":round(scale,5),"x_offset":round(dx,3),"y_offset":round(dy,3)},
         "source_rois":SOURCE_BOXES,"candidate_rois":boxes,
         "comparison":comparison,"reference":reference,"candidate":candidate,
         "source_silhouette_tracks":raw_reference,"candidate_silhouette_tracks":raw_candidate}
    args.report.write_text(json.dumps(rep,indent=2),encoding='utf8')
    print(json.dumps({"registration":rep['registration'],"comparison":comparison},indent=2))

if __name__=="__main__":
    main()
