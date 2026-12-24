"""Create a small localized font. Run with fonttools and brotli, passing
the extracted @fontsource/noto-sans-sc@5.3.2 package folder as argument."""
import sys, shutil
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

base = Path(sys.argv[1])
dest = Path('public/fonts')
chars = {ord(c) for p in Path('src').glob('*.ts') for c in p.read_text()
         if 0x4e00 <= ord(c) <= 0x9fff}
dest.mkdir(exist_ok=True,parents=True)
shutil.copyfile(base/'LICENSE',dest/'OFL.txt')
glyphs = {'.notdef':TTGlyphPen(None).glyph()}
metrics = {'.notdef':(1000,0)}
mapping = {}
for sheet in sorted((base/'files').glob('*-900-normal.woff2')):
    with TTFont(sheet) as font:
        cmap = font.getBestCmap()
        subset = (chars-mapping.keys()) & cmap.keys()
        if not subset: continue
        gs = font.getGlyphSet()
        for cp in subset:
            key = 'uni%04X' % cp
            name = cmap[cp]
            glyphs[key] = font['glyf'][name]
            assert not glyphs[key].isComposite()
            metrics[key] = font['hmtx'][name]
            mapping[cp] = key
        h = font['hhea']
        asc,desc = h.ascent,h.descent
        units = font['head'].unitsPerEm
font = FontBuilder(units,isTTF=True)
font.setupGlyphOrder(list(glyphs))
font.setupCharacterMap(mapping)
font.setupGlyf(glyphs)
font.setupHorizontalMetrics(metrics)
font.setupHorizontalHeader(ascent=asc,descent=desc)
font.setupNameTable({'familyName':'Road SC','styleName':'Black'})
font.setupOS2(sTypoAscender=asc,sTypoDescender=desc,usWinAscent=asc,usWinDescent=abs(desc),usWeightClass=900)
font.setupPost()
font.font.flavor = 'woff2'
font.save(dest/'road.woff2')
print('Characters:',len(mapping),'Missing:', ''.join(map(chr,chars-mapping.keys())))
