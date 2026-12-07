from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text(encoding="utf-8-sig")
point='# Reduce boundary chatter without summing foreground colors from two materials.'
s=s.replace(point,'''
upper_fold=polygon([(674,273),(680,244),(710,215),(736,217),(748,239),
    (777,241),(805,240),(826,235),(849,248),(883,265),(906,287),(891,309),
    (858,301),(831,283),(804,264),(761,261),(727,251),(698,271)])
fold_shadow=upper_fold & ((r<84)|((r<148)&(r-g>45)&(g<80)))
for item in ("skirt_back","pelvis","leg_left","leg_right"):
    move(item,"skirt_front",fold_shadow)
# The visible strip left of the right hip belongs to the right leg, and
# must follow it rather than pull away with the left leg at a flutter peak.
move("leg_left","leg_right",polygon([(786,311),(804,310),(815,334),(810,351),
    (795,365),(786,360),(783,337)]) & (r>150)&(r-b>24))
move("leg_left","pelvis",polygon([(784,305),(798,316),(800,327),(797,339),(782,337),(775,326)])
     &(r-b<33))
move("skirt_edge","skirt_front",(yy>385)&(xx>944))
''' +point)
s=s.replace('''after=after.replace('    hidden &= should_cover',''',
'''after=after.replace('    hidden &= should_cover',''')
# Use a deeper covered foundation exactly along the right inner thigh's
# attached top contour. This exists only behind the front layers.
s=s.replace('''    if part=="skirt_lace":
        hidden &= (yy<313)|(xx>=653)
    hidden &= should_cover''',
'''    if part=="skirt_lace":
        hidden &= (yy<313)|(xx>=653)
    if part=="leg_right":
        inner_contact = rounded_shape([(783,332),(789,310),(803,304),(824,311),
                       (839,333),(846,363),(860,390),(855,418),(842,424),
                       (822,389),(807,363),(792,348)])
        hidden |= inner_contact & should_cover
    hidden &= should_cover''')
s=s.replace('    "raster_coordinates":"1672 x 941 rear view",',
    '    "raster_coordinates":"1672 x 941 rear view",\n    "changed_only_at_garment_seams":True,')
p.write_text(s,encoding="utf-8")

