from pathlib import Path
p=Path(__file__).with_name("prepare_v034.py")
s=p.read_text("utf-8")
start=s.index("    ((1174.3,331.4)")
end=s.index("\n]",start)
replacement="""    ((1175.8,330.2),(1169.9,342.9),(1163.0,351.2)),
    ((1159.2,358.2),(1155.5,358.3),(1148.8,356.2)),
    ((1136.8,354.3),(1125.3,343.3),(1116.8,336.4)),
    ((1105.1,326.2),(1094.3,315.4),(1084.8,306.0)),
    ((1074.4,294.8),(1063.2,279.9),(1053.1,268.9)),
    ((1046.0,273.2),(1042.5,280.2),(1033.6,288.5)),
    ((1030.8,291.1),(1027.5,291.6),(1023.6,292.8)),
    ((1023.6,281.5),(1022.0,269.8),(1019.2,262.2)),
    ((1015.3,254.0),(1010.5,251.0),(1008.1,244.2)),
    ((1006.1,239.4),(1004.9,235.5),(1005.2,229.4))"""
s=s[:start]+replacement+s[end:]
s=s.replace("arm_edge=[(1004.3,230.1)","arm_edge=[(1005.2,229.4)")
s=s.replace("trusted=old[...,3]>=.84","trusted=(old[...,3]>=.93)&(old[...,0]>.75)&(old[...,1]>.43)")
s=s.replace("strength=np.clip((.92-old[...,3])/.35,0,1)*no_rgb","""strength=np.clip((.94-old[...,3])/.30,0,1)*no_rgb
    # Neutralize retained green/brown source fringes within a fraction of a pixel.
    edge=cv2.erode(mask,np.ones((5,5),np.uint8))
    off_skin=(old_rgb[...,0]<.71)|(old_rgb[...,1]<.36)
    strength=np.maximum(strength,(mask-edge)*off_skin)""")
p.write_text(s,"utf-8")
