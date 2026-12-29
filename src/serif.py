"""SC supplements for the translated text, drawn at build time only.
The stock atlas stays authoritative for every character already in the script.
"""
from story import ccit,a
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from bisect import bisect_right
import hashlib

# These cells are present in the Steam Chinese table but unused by WoH_CHS 2.0.0.
# Leave both quote cells alone. Prefer existing ideographs when they are available.
SPARE='删镐跻肮甸鰤锵開隧骁鸯鸳镀虞棚馨嫁隘骆鸫阐黠恬霸墩阖镌齑骋骇翱阎馋鼎鲭隅鞠霰喋飓阂骜'
REUSE='棚骇隧镐鸫霸'
ADD='俏俚倏僭刷劈奄婴届慵抒挫殷沁滋瞅碧艇苔菲Ｕ'
CELL={}
def extend(remap):
    normal,_=ccit('og/Font020001.ccit')
    assert len(normal)==3351 and set(SPARE)<=normal.keys()
    assert len(set(ADD))==len(ADD) and set(REUSE)<=set(SPARE)
    assert set(SPARE).isdisjoint(remap) and set(REUSE+ADD).isdisjoint(remap.values())
    free=[x for x in SPARE if x not in REUSE]
    assert len(free)>=len(ADD) and not set(ADD)&set(SPARE)
    for c in REUSE:remap[c]=c
    for slot,c in zip(free,ADD):
        remap[slot]=c
        CELL[normal[slot]]=c
    assert len(set(remap.values()))==len(remap)

# Index thresholds of the 52-step white alpha ramp used on the original SC sheets.
RAMP=(3,8,14,19,24,30,35,40,46,51,56,60,63,67,72,76,79,83,88,92,95,99,105,
      111,115,121,127,132,138,144,148,154,160,164,170,176,180,186,192,195,
      201,208,211,217,224,227,233,240,243,249,255)
LUT=[204+bisect_right(RAMP,v) for v in range(256)]

@lru_cache(None)
def face():
    p=Path('SourceHanSerifSC-Bold.otf')
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='706b8c0de2deff6cbc0c87e2cdedfd33a78b7ffd76cebb4549012f197ba611fe'
    return ImageFont.truetype(str(p),60)

@lru_cache(None)
def cell(c,i=0,traditional=False):
    """Build the 73px fill and outline, with distinct baselines on the two tiers."""
    if traditional and c in '“”':
        # Keep native rendering in sync with the corner quotes in the cache.
        tc,_=ccit('og/Font030001.ccit')
        corner='「' if c=='“' else '」'
        return cell(corner,tc[corner],True)
    x,y=i%14,i%98//14
    if traditional:
        from traditional import tc_font
        f=tc_font()
    else:f=face()
    assert bytes(f.getmask(c))!=bytes(f.getmask('\uffff')),repr(c)
    result=[]
    for stroke in (0,3):
        # Fractional part of a 1024/14 grid after packing into 73px cells.
        origin=(36+x/7,58+(y+1)/7+bool(stroke))
        im=Image.new('RGBA',(73,73))
        ImageDraw.Draw(im).text(origin,c,font=f,anchor='ms',fill='white',
                                stroke_width=stroke,stroke_fill='white')
        ink=im.getchannel('A')
        assert ink.getbbox(),repr(c)
        result.append(ink.point(LUT))
    return result

@lru_cache(None)
def chinese_sheet(index):
    raw=(a/'fonts'/f'font_replace-{index}.bin').read_bytes()
    p=index-3
    extra=[(k,c) for k,c in CELL.items() if k//98==p]
    if not extra:return raw
    atlas=Image.frombytes('L',(1024,1024),raw)
    for k,c in extra:
        x,y=k%14*73,k%98//14*73
        for layer,dy in zip(cell(c,k),(0,511)):
            atlas.paste(layer,(x,y+dy))
    return atlas.tobytes()
