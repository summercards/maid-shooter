"""Generate the inferred rear artwork and the recorded decomposition guides using the local skill."""
import argparse
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Art/Candidates'
CLI=Path.home()/'.codex/skills/sofunny-image/scripts/sofunny-image.js'
MODEL='gemini-nano-banana-3'
BACK=('Character turnaround asset for a hand-painted 2D fantasy video game. Use both supplied side references of the same adult gothic stage performer. '
      'Create one full-body orthographic EXACT CENTERED REAR VIEW. Camera directly behind at waist level, head looks straight away, only the back of the head is visible. '
      'Both shoulders nearly level, knees slightly bent, wide planted stance and slight forward lean. Both elbows drawn in at sides, hands holding her stage prop in front of her torso, hidden by her body. '
      'Maintain identical ink and cel shading, lavender curled ponytail, black lace hair bow with magenta rose at its base, black bodice with narrow straps, black waist bow, raspberry pleated short skirt with dark flounced lining, golden waist chain and cross, plum floral tights and pink platform Mary Janes. '
      'Let the skirt drape down naturally at the back. Full composition, show both entire shoes and hair, well separated silhouette with clear empty margin. '
      'No portrait inset, lettering, ground shadow, glow, flashes, extra items or model sheet. One single cutout with true transparent background.')
SPLIT=('Create registered animation sprite layers of this exact character from the provided local locked pose. Keep scale, canvas placement, outlines and colors. '
       'Return four separate PNG layers on identical transparent canvases. Bottom to top: legs with shoes; skirt, waist bow and torso; head with hair and hair ornaments; arms, draped sleeves, hands and visible held prop. '
       'Preserve negative spaces. Fill only small areas naturally occluded by the immediately upper layer. No shadows, captions, checker texture, new pose or contact sheet.')
p=argparse.ArgumentParser()
p.add_argument('job',choices=['Back','BackLean','L','R','B','R_detail','L_detail','B_detail','L_masks','B_masks','R_masks'])
a=p.parse_args().job
if a=='Back':
    sources=['L_input.png','R_input.png'];prompt=BACK;output='Back_design.png'
    opts=['--thinking-level','high']
elif a=='BackLean':
    sources=['Back_pose_guide.png','L_input.png','R_input.png','Back_design.png']
    prompt=('Draw the center rear sprite of the adult lavender-haired performer for a three-angle game rig. Follow the first input as the approximate body silhouette, stance and center of gravity; it is only a gray pose guide. The second and third images give the canonical outfit, perspective and bent-forward gesture on either side. The fourth gives the inferred rear design. From directly behind, give a wide grounded athletic stance, left shoe slightly lower on screen than the right, torso angled well forward away from camera so the visible distance from shoulders to skirt waist is very short. Head faces fully away over center-right, elbows tucked in, prop concealed in front. Keep the long curled lavender hair lifted to one side by the same wind, with the black lace bow and magenta rose at the root. Keep the black rear bow, magenta pleats, dark under-ruffle, black fitted safety shorts, chain with cross, heels and floral stocking patterns. Crisp faithful anime ink, flat orthographic clean full-body cutout. One character, entire shoes and hair inside frame, transparent background, no text, shadow, flame or diagram.')
    output='Back_lean.png'
    opts=['--thinking-level','high']
elif a in ('R_detail','L_detail','B_detail'):
    sources=[a[0]+('_input.png' if a[0]=='B' else '_clean.png')];prompt='Return a single registered transparent cutout of only the character’s flowing lavender hair and its rose-and-black bow, copied from the input sprite. Keep the original canvas, scale and placement. All other body parts, clothing and the background should be fully transparent. Game animation layer, RGBA PNG.'
    output=a[0]+'_hair.png';opts=['--thinking-level','high']
elif a.endswith('_masks'):
    sources=[a[0]+('_input.png' if a[0]=='B' else '_clean.png')]
    prompt=('Create a registered FLAT COLOR PART-ID image for the given 2D sprite. Copy the existing silhouette, pixel positions and canvas exactly. Replace all visible surface pixels by a single flat identification color per material/part: all lavender hair = bright cyan, rose and black hair bow = green, face and neck = yellow, sleeved arms and both hands = orange, bodice and shoulder/back = red, raspberry skirt and waist bow = magenta, legs and stockings = blue, shoes = white, the held accessory = bright lime. Use pure black for background, including the holes. No outlines, shading, gradients or text. This is an animation segmentation guide.')
    output=a[0]+'_regions.png';opts=['--thinking-level','high']
else:
    sources=[a+'_input.png'];prompt=SPLIT;output=a+'_split.png'
    opts=['--layer-decomposition','true','--layer-max-images','4','--thinking-level','high']
cmd=['node',str(CLI),'--model',MODEL,'--prompt',prompt,'--aspect-ratio','1:1','--image-size','1K','--background','transparent']
for source in sources:
    cmd.extend(['--input',str(OUT/source)])
cmd.extend(opts+['--output',str(OUT/output)])
(OUT/(a+'_request.json')).write_text(json.dumps({'model':MODEL,'prompt':prompt,'inputs':sources,'additional':opts,'target':output},ensure_ascii=False,indent=2))
proc=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
(OUT/(a+'_result.log')).write_text(proc.stdout)
print(a,proc.returncode,proc.stdout[-1400:])
raise SystemExit(proc.returncode)
