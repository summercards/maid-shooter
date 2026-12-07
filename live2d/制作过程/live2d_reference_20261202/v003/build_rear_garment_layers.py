"""Clean rear-view garment extraction, reusing the V2 source matte."""
from pathlib import Path
import sys

here=Path(__file__).parent
input_path=here.parent/"v002"/"build_clean_layers.py"
prior=input_path.read_text(encoding="utf-8")
before,after=prior.split("# Pixel-perfect internal layer matte",1)
exec(before,globals())

# Precisely trace the original rear view. These are source-canvas coordinates.
# Both paths share a longitudinal seam. No drive-side pose changes are baked in.
crest=[(623,296),(629,282),(642,269),(651,253),(650,246),(659,234),
       (678,218),(698,205),(724,195),(754,185),(782,183),(807,187),(832,192),
       (855,194),(877,202),(890,212),(903,229),(915,248),(928,267),(942,288),
       (950,313),(955,339),(961,363),(970,386),(972,402),(963,417),(957,421),
       (947,416),(943,396),(939,378)]
# Top edge of the white/purple fabric. Fold curves turn around each hollow.
fold_top=[(655,344),(653,336),(648,329),(647,320),(654,307),(658,299),(656,290),
          (657,282),(665,273),(678,258),(688,249),(702,235),(716,222),(727,219),
          (740,226),(746,234),(742,242),(744,249),(754,254),(765,258),(771,256),
          (777,250),(779,244),(784,245),(794,252),(803,258),(808,256),(813,245),
          (820,239),(828,244),(832,251),(832,260),(840,266),(846,263),(852,256),
          (860,257),(867,262),(872,273),(875,286),(882,291),(890,286),(900,291),
          (907,301),(911,312),(913,322),(918,329),(925,332),(929,340),(929,350),
          (934,357),(940,363),(941,374),(944,382)]
# Scallop tips of the cream petticoat, measured against the rear reference.
fold_bottom=[(660,347),(656,343),(656,335),(660,330),(653,327),(650,321),(653,315),
             (660,312),(667,310),(671,302),(672,293),(677,284),(685,278),(693,279),
             (700,274),(701,268),(703,258),(708,250),(712,252),(715,258),(720,260),
             (725,259),(730,254),(734,251),(738,252),(741,256),(745,260),(750,264),
             (748,269),(750,272),(755,275),(760,274),(765,277),(771,277),(776,274),
             (777,268),(777,264),(781,264),(786,268),(787,273),(792,277),(800,280),
             (806,278),(808,273),(809,268),(814,267),(819,269),(823,276),(824,282),
             (830,287),(835,286),(839,280),(845,278),(851,282),(855,286),(857,292),
             (856,298),(861,304),(869,307),(875,309),(880,307),(883,302),(888,303),
             (894,308),(896,316),(896,322),(901,327),(909,328),(913,325),(918,324),
             (922,327),(926,333),(930,336),(934,340),(936,347),(935,352),(937,358),
             (939,362),(944,367),(947,376),(946,383),(939,379)]
# Reconcile the end of the petticoat's profile to the steep rolled edge by
# tracing the lower-right scallops at their original positions.
# The primary central/right tracing in exact source coordinates, based on
# x=823 / y=240 enlargement. The front dark and cream interiors meet here.
right_correct=[(838,280),(844,279),(849,281),(854,286),(856,292),(855,298),
   (858,302),(864,305),(870,308),(876,309),(880,306),(884,302),(889,303),
   (894,307),(897,311),(896,317),(897,322),(902,327),(908,328),(913,324),
   (919,325),(924,329),(926,334),(925,341),(927,345),(932,347),(938,347),
   (941,351),(942,356),(940,358),(943,363),(944,369),(949,376),(948,381),(942,380)]
# Raster guides use the independent trace at the fabric edge and a local
# same-material color cost to snap the finest source fold boundary.
fold_bottom=[p for p in fold_bottom if p[0]<838]+right_correct
border_profile=[(873,205),(885,207),(894,217),(903,228),(907,242),(914,253),
                (922,269),(928,285),(936,300),(942,317),(949,331),(955,347),
                (961,359),(965,368),(966,378),(960,379),(953,369),(947,358),
                (942,346),(936,338),(929,327),(926,315),(918,305),(915,293),
                (908,281),(902,273),(898,261),(892,254),(885,241),(883,229),
                (877,217),(870,209)]
rear_profile=[(619,297),(633,274),(658,268),(671,278),(664,306),(659,333),
              (659,356),(654,376),(636,380),(622,353),(619,333),(622,313)]
rear_middle=[(754,402),(763,376),(775,349),(778,328),(787,321),(796,331),
             (803,345),(813,366),(827,387),(836,407),(824,416),(790,418),(766,413)]
bow_profile=[(727,188),(731,176),(737,168),(748,165),(766,162),(790,163),
             (802,154),(812,149),(823,153),(834,160),(839,169),(841,179),
             (835,172),(828,155),(832,144),(842,140),(857,142),(871,148),
             (881,158),(889,171),(896,182),(901,188),(912,191),(922,198),
             (927,204),(930,219),(927,230),(922,236),(914,235),(904,229),
             (893,220),(881,211),(868,205),(856,201),(844,196),(833,196),
             (819,194),(802,189),(786,184),(765,182),(747,184),(735,188)]

# Preserve original layer IDs and relative order. The cut assignment is based
# on material-boundary tracing, rather than a green-screen ownership guess.
cloth_names=("skirt_back","skirt_lace","skirt_front","skirt_edge","skirt_bow")
cloth_i={ix[x] for x in cloth_names}
old_owner=owner.copy()
front_shell=rounded_shape(crest+list(reversed(fold_top)))
lace_shell=rounded_shape(fold_top+list(reversed(fold_bottom)))
right_shell=rounded_shape(border_profile)
rear_shell=rounded_shape(rear_profile)|rounded_shape(rear_middle)
bow_shell=rounded_shape(bow_profile)
region=(xx>610)&(xx<980)&(yy>136)&(yy<432)
wine=(r-g>13)&(r-b>2)&((g<145)|(r-g>46))
ivory=(r>109)&(g>76)&(b>67)&(r-b<58)&(b>=g-20)
peach=(r>137)&(r-b>35)&(r-g>18)&(g<199)&(b<186)
# A narrow edge relaxes control points where a shadow has moved the traced
# seam by a few pixels. Interior ownership does not depend on saturation.
to_lace=ndi.distance_transform_edt(~lace_shell)
in_lace=ndi.distance_transform_edt(lace_shell)
near_lace=to_lace <= 6
lace_core=in_lace >= 3
front_edge=ndi.distance_transform_edt(~front_shell)<=3
rear_correction=((xx<661)&(yy>281)|(xx>757)&(xx<837)&(yy>325)) & (r<128)
owns_lace=(lace_shell&(ivory|lace_core)) | (near_lace&ivory&~peach)
# True skin can sit in the tracing tolerance at the scallop tips; preserve it.
owns_lace&=~(peach & (in_lace<4) & (r-b>44))
owns_lace&=(r>117)&(b>=g-14)&((r-b)<51)
owns_front=front_shell | (front_edge&wine&~rear_correction)
owns_rear=rear_shell & (r<130) & (wine | (r<108))
owns_roll=right_shell & (ivory|wine)
# The dark supporting fabric behind the white right seam follows the same
# moving field, limited to the colored diagonal strip rather than body skin.
owns_roll&=~(peach & (ndi.distance_transform_edt(right_shell)<2) & (g>117))
owns_bow=bow_shell & ((r-g>20)|(r<93))
owns_bow&=~(peach&(g>140))
old_cloth=np.isin(owner,list(cloth_i))
new_cloth=np.zeros(owner.shape,np.int16)-1
for name,mask in (
    ("skirt_back",owns_rear),("skirt_front",owns_front),
    ("skirt_lace",owns_lace),("skirt_edge",owns_roll),("skirt_bow",owns_bow)):
    new_cloth[mask] = ix[name]
# Eliminate the skin-colored floor between scallops, which protruded during
# V2 animation. Low-chroma interior fold shadows stay with the cloth.
to_front=ndi.distance_transform_edt(front_shell)
peach_noise=(new_cloth==ix["skirt_front"])&peach&(to_front<=4)&(yy>241)
new_cloth[peach_noise]=-1
inside_figure=region&active
old_other_in_run=(owner>=0)&~old_cloth&inside_figure
protected_torso=(owner==ix["torso"])&(xx>936)&(yy>211)&(
    ((r>165)&(r-b>40))|((xx>956)&(yy<342)))
# Use the new traced components. Avoid stealing isolated old torso highlights.
assign=(new_cloth>=0)&inside_figure&~protected_torso
assign&=old_cloth | (yy>220) | (xx<906)
owner[assign]=new_cloth[assign]
lost=old_cloth&inside_figure&~assign&(yy>221)&(xx>=654)&(xx<951)
# A clean hierarchy routes reference pixels revealed by the corrected cut.
tight_dist=nearest((old_other_in_run)&~assign)
other_values=old_owner[tuple(p[lost] for p in tight_dist)]
owner[lost]=other_values
back_fall=lost&(xx<670)&(yy>270)&(r<120)
owner[back_fall]=ix["skirt_back"]
front_fall=lost&(xx>894)&(yy>365)&(r<149)&(r-g>9)
owner[front_fall]=ix["skirt_front"]
reassign_hips=lost&polygon([(724,252),(749,267),(769,275),(785,268),
    (807,268),(813,285),(799,308),(791,326),(782,337),(763,330),(754,317),(742,296)])
owner[reassign_hips]=ix["pelvis"]
skin_lost=lost & (r>149)&(r-b>22)&(yy>240)&(yy<409)&~reassign_hips
skin_lost&=((xx>=658)&(xx<782))|((xx>=790)&(xx<=946))
owner[skin_lost&(xx<=784)]=ix["leg_left"]
owner[skin_lost&(xx>784)]=ix["leg_right"]
# Retain golden rim highlights on the source waist/bow instead of copying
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
# Reduce boundary chatter without summing foreground colors from two materials.
votes=np.zeros(owner.shape,np.uint8)
best=owner.copy()
for item in np.unique(owner[inside_figure]):
    vote=ndi.convolve((owner==item).astype(np.uint8),np.ones((3,3),np.uint8),mode="constant")
    new=vote>votes
    best[new]=item
    votes[new]=vote[new]
regular=inside_figure&(votes>=7)&(matte>=236)&(yy>218)
changed=regular&(best!=owner)
owner[changed]=best[changed]
# Any unsupported tiny island at a cloth seam is a neighboring surface.
for name in ("skirt_front","skirt_lace","skirt_edge","skirt_back"):
    i=ix[name]
    labels,num=ndi.label((owner==i)&active,structure=np.ones((3,3),np.uint8))
    sizes=np.bincount(labels.ravel())
    small=(labels>0)&(sizes[labels]<13)
    if small.any():
        others=nearest((owner!=i)&(owner>=0)&active)
        owner[small]=owner[tuple(x[small] for x in others)]
# Deliberate hidden silhouettes shaped for the free edge's 8-17 px travel.
underpaint["skirt_lace"]=[
    (641,330),(646,286),(674,245),(703,214),(738,197),(779,187),(816,191),
    (851,195),(885,213),(913,239),(935,275),(950,320),(952,360),(946,381),
    (930,382),(913,370),(894,354),(863,333),(840,310),(816,299),(790,286),
    (759,275),(728,255),(696,274),(675,299),(661,338)]
underpaint["skirt_front"]=[
    (623,294),(631,279),(650,251),(665,228),(703,197),(734,182),(777,175),
    (811,174),(849,178),(882,190),(910,211),(933,240),(945,276),(950,316),
    (961,356),(968,388),(970,406),(962,420),(947,410),(932,383),(915,346),
    (883,321),(854,294),(824,276),(786,257),(749,239),(715,243),(686,275),
    (650,324),(640,347)]
underpaint["skirt_back"]=[
    (623,282),(651,243),(683,216),(721,201),(765,193),(806,192),(849,201),
    (888,222),(917,249),(937,289),(954,341),(949,389),(927,410),(892,409),
    (852,402),(829,410),(796,415),(770,411),(744,392),(703,372),(669,365),
    (642,363),(627,336)]
underpaint["skirt_edge"]=[
    (866,196),(879,192),(896,206),(914,232),(924,256),(935,282),(947,309),
    (956,338),(966,362),(966,378),(955,380),(943,363),(933,344),(923,326),
    (911,308),(903,289),(893,266),(884,245),(874,223),(867,206)]
underpaint["leg_left"]=[
    (654,376),(655,323),(668,275),(683,246),(711,225),(742,224),(766,241),
    (780,266),(783,307),(773,353),(761,400),(726,447),(689,464),(655,431)]
underpaint["leg_right"]=[
    (779,347),(781,300),(799,265),(825,250),(855,256),(884,274),(912,298),
    (935,337),(950,380),(947,418),(920,432),(882,418),(853,392),(811,379)]
underpaint["pelvis"]=[
    (687,265),(704,237),(740,215),(781,208),(824,212),(853,233),(875,267),
    (854,296),(830,322),(811,347),(790,355),(775,347),(759,331),(736,311),(704,292)]
under_radius.update({"skirt_back":12,"skirt_front":15,"skirt_lace":22,"skirt_edge":9,
                     "leg_left":22,"leg_right":22,"pelvis":17})
# The pale donor ribbon in image-2.6 panel 02 is sampled along the upper hem.
# Its pose differs slightly from the source, so only hidden support uses it.
guide_pins["skirt_lace"]=("skirt",
    [(651,324),(665,274),(695,235),(741,226),(771,237),(800,243),(837,252),
     (872,268),(902,291),(918,320),(944,364)],
    [(808,350),(837,275),(889,209),(976,191),(1030,212),(1116,241),(1191,249),
     (1260,271),(1335,322),(1393,349),(1469,396)])
raw_guide=donor_at
def donor_at(part,xy,shape):
    value,legal=raw_guide(part,xy,shape)
    if part=="skirt_lace":
        y,x=np.indices(shape)
        R,G,B=value.transpose(2,0,1)
        legal=(R>131)&(G>99)&(B>87)&(R-G>9)&(R-B>13)&(R-B<81)
        # Cooler violet shadows match the supplied illustration.
        value=value*np.array([.94,.89,.94])+np.array([4.,3.,8.])
    return value,legal
volume_v2=painted_volume
def painted_volume(part,xy,shape):
    y,x=np.indices(shape,dtype=np.float32)
    x+=xy[1]; y+=xy[0]
    theta=np.arctan2((x-805)*.99,np.maximum(y-171,13))
    wave=np.cos(theta*28+.46*np.sin(theta*8))+.38*np.sin(theta*46)
    drape=.56+.36*np.cos(theta*10+.3)
    if part=="skirt_lace":
        # Wide matching petticoat strip with directional soft folds.
        shade=wave*(9.8+6.7*drape)
        pool=14*np.exp(-((y-(237+.0033*(x-752)**2))/31)**2)
        return np.dstack((204+shade+pool,171+.9*shade+pool,177+shade+pool))
    if part=="skirt_front":
        shade=wave*18+drape*11
        return np.dstack((104+shade,46+shade*.68,58+shade*.63))
    if part=="skirt_edge":
        center=886+(y-213)*.46
        glint=np.exp(-((x-center)/5.8)**2)
        return np.dstack((118+90*glint,49+120*glint,65+116*glint))
    return volume_v2(part,xy,shape)
# Preserve V2 proof alongside the exact V3 composite and isolate the five
# affected components for reviewing all exposed underlap.
after=after.replace('if part in {"arm_near","gun","hair_back","skirt_back","skirt_lace","skirt_front"}:',
    'if part in {"arm_near","gun","hair_back","skirt_back","skirt_lace","skirt_front","skirt_edge"}:')
after=after.replace('elif part in {"skirt_back","skirt_lace","neck","hair_back","gun","face","pelvis"}:',
    'elif part in {"skirt_back","skirt_lace","skirt_front","skirt_edge","neck","hair_back","gun","face","pelvis"}:')
after=after.replace('''        elif part=="skirt_back":
            use=np.maximum(use,.30)''',
    '''        elif part in {"skirt_back","skirt_lace","skirt_front","skirt_edge"}:
            use=np.maximum(use,.42)''')
after=after.replace('opacity_ok=ndi.binary_erosion(opaquergn,iterations=1)',
   'opacity_ok=ndi.binary_erosion(opaquergn,iterations=1) | ((matte==255)&region&(owner>=0))')
after=after.replace('    hidden &= should_cover',
    '''    if part=="skirt_lace":
        hidden &= (yy<313)|(xx>=653)
    if part=="leg_right":
        inner_contact = rounded_shape([(783,332),(789,310),(803,304),(824,311),
                       (839,333),(846,363),(860,390),(855,418),(842,424),
                       (822,389),(807,363),(792,348)])
        hidden |= inner_contact & should_cover
    hidden &= should_cover''')
after=after.replace('''    "layers":len(out_manifest),''','''    "version":"v003",
    "raster_coordinates":"1672 x 941 rear view",
    "changed_only_at_garment_seams":True,
    "rear_reference_time":[0.0,1.67],"rear_reference_only":True,
    "cloth_layers":{row["id"]:{"overlap_px":row["hidden_fill_px"],"image26_px":row["guide_hidden_px"],
        "visible_px":row["visible_px"]} for row in out_manifest if row["id"] in cloth_names},
    "layers":len(out_manifest),''')
after=after.replace('"v2_composite_to_v2_matte_mae_0_255"','"v3_composite_to_v3_matte_mae_0_255"')
after=after.replace('"v1_to_v2_opacity_iou"','"v1_to_v3_opacity_iou"')
exec("# Pixel-perfect internal layer matte"+after,globals())



