from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image

source=root.parent/"v012/source"
m=json.loads((source/"layers.json").read_text("utf8"))
settings={
 "skirt_front":"The front dark wine-red pleated layer of an asymmetric short skirt. Crisp rounded accordion folds, slight satin highlights, dark ruby shadows toward folds and fine clean brown thread bindings. The broad arched crown follows the reference. A longer fitted wing falls along the image-right edge. The same silhouette is mandatory, including the concave ruffled hem and separate curvature of each original pleat.",
 "skirt_back":"The low-lit rear dark wine-red pleated garment layer from the back of an asymmetric short skirt. Cohesive heavier fabric, repeated folded ribs, continuous turn-under edge and refined subtle satin highlights. Keep the reference's broad top continuous silhouette, dropped left scallops and longer central hanging folds. This is a single garment panel.",
 "skirt_lace":"The warm ivory forward-facing lining panel of an asymmetric short skirt. Hold the reference's concave open arched outline, crisp softly rolled scallops, longer narrow right return and small left flap. Fine opaque fabric, subtle lavender folds, a thin continuous tidy hem, no missing pieces and no extra decorative motifs.",
 "skirt_lace_back":"The dull pale ivory and muted lavender reverse side of the garment lining. Maintain the reference's broad crown and softly rounded row of scallops. Deep subtler occlusion folds appropriate to an inner lining with clean contours and fabric grain limited to polished digital painting. No separate fragments."
}
notes={}
for k,description in settings.items():
    entry=next(a for a in m["layers"] if a["id"]==k)
    im=Image.open(source/entry["file"]).convert("RGBA")
    im.thumbnail((242,242))
    original=Image.open(source/entry["file"]).convert("RGBA")
    fit=min(785/original.width,785/original.height)
    scaled=original.resize((round(original.width*fit),round(original.height*fit)),Image.Resampling.LANCZOS)
    plate=Image.new("RGBA",(1024,1024),(4,219,231,255))
    at=((1024-scaled.width)//2,(1024-scaled.height)//2)
    plate.alpha_composite(scaled,at)
    plate.convert("RGB").save(root/"image2"/f"{k}_guide.png")
    prompt=("Polish and repaint only this isolated 2D game fabric sprite, as anime digital costume art. "+description+
            " Keep the lighting, camera, placement, proportions, palette and contour aligned with the provided guide. "+
            "Return that single fabric panel on the same flat bright cyan matte (4,219,231), with generous padding. "+
            "No body, skin, human, weapon, character, skirt assembly, background scene, bows, adornments, or text. "+
            "Keep all edges inside the image.")
    (root/"image2"/f"{k}_prompt.txt").write_text(prompt,encoding="utf8")
    notes[k]={"guide_offset":at,"guide_dimensions":scaled.size,"original_bbox":entry["bbox"]}
(root/"image2/guide_meta.json").write_text(json.dumps(notes,indent=2),encoding="utf8")
