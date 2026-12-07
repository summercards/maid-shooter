from pathlib import Path
p=Path(__file__).with_name("measure_v039.py")
text=p.read_text("utf-8")
text=text.replace('    data.append(info)','''    thigh=p["thigh_right"]
    direction=(thigh.tail-thigh.head).normalized()
    end=p["cloth_red_near_05_hem"].tail
    info["right_hem_from_hip_along_thigh"]=(end-thigh.head).dot(direction)*100
    data.append(info)''')
text=text.replace('"right_hem_rise_px":local_rise("hem_right"),"poses":','''"right_hem_rise_px":local_rise("hem_right"),
       "right_hem_rise_along_thigh_px":left_min["right_hem_from_hip_along_thigh"]-left_max["right_hem_from_hip_along_thigh"],
       "poses":''')
p.write_text(text,"utf-8")
