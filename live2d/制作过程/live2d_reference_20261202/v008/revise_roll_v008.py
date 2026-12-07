from pathlib import Path
root=Path(__file__).resolve().parent
p=root/"build_v008.py"
s=p.read_text("utf-8-sig")
s=s.replace('"skirt_lace": (38.0,1.0,662,732,222,290)','"skirt_lace": (58.0,8.0,652,768,222,290)')
s=s.replace('"skirt_lace_back": (8.0,-31.0,669,767,220,301)','"skirt_lace_back": (-6.0,-35.0,667,765,220,301)')
s=s.replace('        scene["Image 2 内搭模型"]', '''        nt=parts["pelvis"].active_material.node_tree
        result=next(c for c in nt.animation_data.drivers if "提摆渐显" in c.data_path)
        result.driver.expression="min(1.0,max(0.0,(lift-0.025)/0.15))"
        scene["Image 2 内搭模型"]''')
p.write_text(s,encoding="utf8")
