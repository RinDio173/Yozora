"""Prepare the ZT trigger atlas. The original scenario is supplied by the player."""
from markers import *
from story import text
from extract import unmx
from traditional import tc_sheet

def tc_mark(key):
    # Sixth bit of the third cell distinguishes this language on all surfaces.
    # The bubble sheet has only five free cells. Its 800 cues fit in
    # three decimal digits, with all three sixth bits set (reserved 111).
    if 19667<=key<=20466:
        return ''.join(chr(0x3420+int(d)) for d in f'{key-19667:03}')
    m=mark(key)
    return m[:2]+chr(ord(m[2])+32)

def tc_script(tagged,sc):
    lines=text('og/script_text_zt.ctd')
    assert len(lines)==len(tagged)==len(sc)==24134
    flags=bytearray(len(lines))
    for k,(raw,line) in enumerate(zip(sc,tagged)):
        if line==raw:continue
        flags[k]=2 if line.startswith('@r') else 1
        cmd='@r' if flags[k]==2 else ''
        assert line==cmd+mark(k)+raw
        lines[k]=cmd+tc_mark(k)+lines[k]
    return lines,flags

def tc_fonts(fonts,flags,pgs,ripples):
    # Preserve the native glyph table and use the game's original JP Latin.
    fonts['Font030000.ccit']=fonts['Font000000.ccit']
    for name in list(fonts):
        if name.startswith('FONT_zt_H'):
            fonts[name]=fonts[name.replace('FONT_zt_H','FONT_ja_H')]
        if re.match(r'FONT_zt_\d{3}\.mzp',name):
            fonts[name]=mzp_font(fonts[name],tc_sheet(int(name[-7:-4])))
    native=text('og/script_text_zt.ctd')
    ids={'main':{k for k,v in enumerate(flags) if v},'italic':set(),'bubble':set()}
    bubble=set(''.join(native[19667:20467]))
    for page in pgs:
        for e in page:
            k=e.trigger
            if k<0 or not flags[k]:continue
            if '@i' in e.ref and k not in ripples:ids['italic'].add(k)
            if e.stem.startswith('nz') or k==20401:
                ids['bubble'].add(k)
                for i in e.keys:bubble.update(native[i])
    for kind,cod,pat,pages in [('main','001','FONT_zt_%03d.mzp',35),
                               ('italic','100','FONT_zt_italic_%02d.mzp',3),
                               ('bubble','200','FONT_zt_font3_%02d.mzp',13)]:
        table,coords=ccit('og/Font030'+cod+'.ccit')
        chars=sorted(table,key=table.get)
        assert [table[c] for c in chars]==list(range(len(chars)))
        if not coords:coords=[(i//98,i%14*73,i%98//14*73,73,73) for i in range(len(chars))]
        codes=sorted(set(''.join(tc_mark(k) for k in ids[kind])))
        assert not set(codes).intersection(chars)
        sheets={}
        def sheet(page):
            name=pat%page
            if name not in sheets:sheets[name]=Image.frombytes('L',(1024,1024),unmx(fonts[name]))
            return sheets[name]
        if kind!='main':
            # Original untagged lines (including 3023 and 3026) still
            # request curved quotes. Preserve each native face's brackets,
            # including the proportional bearing and width in italics.
            for old,corner in zip('“”','「」'):
                i,j=table[old],table[corner]
                x,y=i%14*73,i%98//14*73
                sx,sy=j%14*73,j%98//14*73
                page,left,top,w,h=coords[j]
                assert page==j//98 and top==sy and h==73
                coords[i]=(i//98,x+left-sx,y,w,h)
                for dy in (0,511):
                    tile=sheet(page).crop((sx,sy+dy,sx+73,sy+dy+73))
                    sheet(i//98).paste(tile,(x,y+dy))
        if kind=='italic':
            d,boxes=ccit('og/Font000100.ccit')
            raw=Image.frombytes('L',(1024,1024),Path('glyphs/FONT_ja_italic_00.bin').read_bytes())
            for c,i in table.items():
                if c.isascii() and c in d:
                    assert i==d[c]<98
                    x=i%14*73;y=i%98//14*73
                    for dy in (0,511):sheet(0).paste(raw.crop((x,y+dy,x+73,y+dy+73)),(x,y+dy))
                    coords[i]=boxes[i]
        # The physical grid follows the character index. Keep a separate
        # cell for each tag, centered just like its Simplified counterpart.
        free=list(range(len(chars),pages*98))
        reserved=[]
        if kind=='bubble':
            # Reuse only the five full-width digits absent from this entire
            # dialogue bank. Keep every used slot and its original pitch.
            assert len(codes)==10 and len(free)==5
            assert set('０２５６７').isdisjoint(bubble)
            reserved=[table[c] for c in '０２５６７']
        assert len(reserved)+len(free)>=len(codes),(kind,len(free),len(codes))
        for c,idx in zip(codes,reserved+free):
            page,x,y=idx//98,idx%14*73,idx%98//14*73
            dr=ImageDraw.Draw(sheet(page))
            left=x+28
            for top in (y,y+511):
                dr.rectangle((x,top,x+72,top+72),fill=204)
                for j,b in enumerate([1]+[(ord(c)>>k)&1 for k in range(6)]+[1]):
                    if b:dr.rectangle((left+4,top+3+j*9,left+12,top+8+j*9),fill=208)
            if idx<len(chars):
                chars[idx]=c
                coords[idx]=(page,left,y,17,73)
            else:
                assert idx==len(chars)
                chars.append(c)
                coords.append((page,left,y,17,73))
        assert len(chars)<=pages*98
        assert len(set(chars))==len(chars)==len(coords)
        for name,s in sheets.items():fonts[name]=mzp_font(fonts[name],s.tobytes())
        fonts['Font030'+cod+'.ccit']=pack(mkcc(chars,coords))
        print('Traditional',kind,len(codes),len(sheets),len(chars))
