from pathlib import Path
import sys
path=Path(sys.argv[1])
s=path.read_text(encoding="utf-8-sig")
# Remove incomplete drafts of the flattened right-side trace.
start=s.index('fold_bottom=fold_bottom[:87]')
end=s.index('# The primary central/right')
s=s[:start]+s[end:]
s=s.replace('owns_lace&=~(peach & (in_lace<4) & (r-b>44))',
    'owns_lace&=~(peach & (in_lace<4) & (r-b>44))\nowns_lace&=(r>117)&(b>=g-14)&((r-b)<51)')
s=s.replace('owns_rear=rear_shell & (wine | (r<117))','owns_rear=rear_shell & (r<130) & (wine | (r<108))')
s=s.replace('assign=(new_cloth>=0)&inside_figure&~protected_torso','assign=(new_cloth>=0)&inside_figure&~protected_torso\nassign&=old_cloth | (yy>220) | (xx<906)')
s=s.replace('lost=old_cloth&inside_figure&~assign',
    'lost=old_cloth&inside_figure&~assign&(yy>221)&(xx>=654)&(xx<951)')
s=s.replace('skin_lost=lost & (r>144)&(r-b>22)&(yy>240)&(yy<409)&~reassign_hips',
    'skin_lost=lost & (r>149)&(r-b>22)&(yy>240)&(yy<409)&~reassign_hips\nskin_lost&=((xx>=658)&(xx<782))|((xx>=790)&(xx<=946))')
s=s.replace('# Reduce boundary chatter without summing foreground colors from two materials.',
'''# Retain golden rim highlights on the source waist/bow instead of copying
# them to an unrelated base surface. The cut revision below the waistband
# only affects genuine garment contacts.
waist=(yy<=220)&inside_figure
owner[waist&~old_cloth&~assign]=old_owner[waist&~old_cloth&~assign]
rear_part=owner==ix["skirt_back"]
rear_warm=rear_part&(xx>748)&(xx<845)&(yy>=310)&(r>128)&(r-b>22)
owner[rear_warm&(xx<790)]=ix["leg_left"]
owner[rear_warm&(xx>=790)]=ix["leg_right"]
rear_warm=rear_part&(xx>=843)&(yy>=238)&(r>130)
leg_color=(r-b>35)&(g>106)
owner[rear_warm&leg_color]=ix["leg_right"]
owner[rear_warm&~leg_color]=ix["skirt_front"]
# Cream folds own the white-on-wine tip transition. A cutout beneath them
# uses pure rear/outer cloth, which prevents mixed material strips.
lace_foreign=(owner==ix["skirt_lace"])&((r<108)|((r-g>47)&(r-b>44)))
owner[lace_foreign & (xx<665)&(yy>294)]=ix["skirt_back"]
owner[lace_foreign & ~((xx<665)&(yy>294))]=ix["skirt_front"]
skin_edge=polygon([(682,277),(714,253),(728,253),(741,261),(792,282),(818,274),
   (859,290),(891,316),(921,341),(940,361),(938,384),(899,355),(838,322),
   (796,304),(745,297),(688,289)]) & (r>149)&(r-b>47)&(r-g>43)
move("skirt_front","leg_left",skin_edge & (xx<783))
move("skirt_front","leg_right",skin_edge & (xx>=783))
# Reduce boundary chatter without summing foreground colors from two materials.''')
s=s.replace('regular=inside_figure&(votes>=7)&(matte>=236)',
   'regular=inside_figure&(votes>=7)&(matte>=236)&(yy>218)')
s=s.replace('''after=after.replace('''+chr(39)*3+'''    "layers":len(out_manifest),''',
'''after=after.replace('opacity_ok=ndi.binary_erosion(opaquergn,iterations=1)',
   'opacity_ok=ndi.binary_erosion(opaquergn,iterations=1) | ((matte==255)&region&(owner>=0))')
after=after.replace('    hidden &= should_cover',
    '    if part=="skirt_lace":\n        hidden &= (yy<313)|(xx>=653)\n    hidden &= should_cover')
after=after.replace('''+chr(39)*3+'''    "layers":len(out_manifest),''')
s=s.replace('''    "version":"v003",
    "rear_reference_time"''','''    "version":"v003",
    "raster_coordinates":"1672 x 941 rear view",
    "rear_reference_time"''')
s=s.replace('exec("# Pixel-perfect internal layer matte"+after,globals())',
'''after=after.replace('"v2_composite_to_v2_matte_mae_0_255"','"v3_composite_to_v3_matte_mae_0_255"')
after=after.replace('"v1_to_v2_opacity_iou"','"v1_to_v3_opacity_iou"')
exec("# Pixel-perfect internal layer matte"+after,globals())''')
path.write_text(s,encoding="utf-8")

