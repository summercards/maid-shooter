from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).parent
source = Image.open(r'C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-dcc84f93-5e9b-4827-82cc-af3f641db8e8.png').convert('RGB')
region = [
    (620,130),(936,130),(936,192),(925,208),(911,218),(920,237),(931,266),
    (943,297),(949,327),(955,347),(960,371),(968,394),(968,405),(959,413),
    (951,390),(946,373),(939,348),(927,330),(922,317),(913,308),(903,295),
    (890,294),(876,275),(863,267),(852,263),(840,245),(828,246),(814,251),
    (799,243),(787,243),(776,245),(762,240),(748,235),(736,224),(720,220),
    (704,225),(690,234),(679,248),(665,266),(657,287),(650,312),(645,339),
    (644,358),(638,362),(619,362),
]
box = (598, 118, 991, 442)
crop = source.crop(box)
mask = Image.new('L', crop.size, 0)
ox, oy = box[:2]
ImageDraw.Draw(mask).polygon([(x - ox, y - oy) for x, y in region], fill=255)
result = Image.new('RGB', crop.size, '#e7e7eb')
result.paste(crop, (0, 0), mask)
result.resize((786, 648), Image.Resampling.LANCZOS).save(root / 'garment_reference.png')
