"""Steam Traditional Chinese text, typesetting rules and TC face for the same em as SC.

Never feed scenario strings, Japanese words or loanword spellings to OpenCC.
Only the Chinese UI and dictionary definitions need a script conversion.
"""
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageFont
import hashlib,re
from story import ccit,text
from serif import cell

@lru_cache(None)
def tc_font():
    path=Path('SourceHanSerifTC-Bold.otf')
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='5dfc336214dc81d9bfed14c668cdce99b55078bfee60833d50f5445b8fa944b3'
    return ImageFont.truetype(str(path),60)

@lru_cache(None)
def tc_sheet(page):
    # Match the Sumisora baseline, 73 px cell, outline and alpha ramp.
    table,_=ccit('og/Font030001.ccit')
    sheet=Image.new('L',(1024,1024),204)
    for c,i in table.items():
        if i//98!=page or c.isspace():continue
        for layer,offset in zip(cell(c,i,True),(0,511)):
            sheet.paste(layer,(i%14*73,(i%98//14)*73+offset))
    return sheet.tobytes()


def corner_rows(raw):
    """Normalize the displayed TC quote pairs across cues, leaving the CTD intact."""
    close={'「':'」','『':'』','“':'”'}
    out=[];stack=[]
    for k,s in enumerate(raw):
        # Alternative branches use the same board's second row. The unused
        # rhyme ending at 14959 also has a close already shown at 14956.
        if k==4623:
            assert s==raw[4622] and not stack
            out.append(out[4622])
            continue
        if k==14959:
            assert not stack and s.endswith('」') and raw[14956].endswith('」')
            out.append(s)
            continue
        # Compare the original Japanese dialogue boundaries. Two continuations
        # miss their final mark, and 9321 closes two cues too soon.
        if k in (9094,22363):
            assert stack==[('」',k-(2 if k==9094 else 1))] and s.endswith(('。','？'))
            s+='」'
        if k==9321:
            assert not stack and s.startswith('「') and s.endswith('。」') and raw[9323].endswith('。」')
            s=s[:-1]
        row=[]
        for c in s:
            if c in close:
                row.append('「『'[len(stack)%2])
                stack.append((close[c],k))
            elif c in '」』”':
                assert stack and stack[-1][0]==c and k-stack[-1][1]<=16,(k,c,stack)
                stack.pop()
                row.append('」』'[len(stack)%2])
            else:row.append(c)
        out.append(''.join(row))
    assert not stack
    return out

def steam_rows(jp,parse):
    raw=text('og/script_text_zt.ctd')
    assert len(jp)==len(raw)==24134
    display=corner_rows(raw)
    event=[]
    for i,(source,readings,sc,words) in enumerate(jp):
        zh,spans=parse(display[i])
        assert bool(zh.strip())==bool(sc[0].strip()),i
        assert all(zh[l:h].strip() and reading.strip() for l,h,reading in spans),i
        event.append((source,readings,(zh,spans),words))
    return raw,event

def tc_chant(k,rows,reprise):
    # The CTD separates the same Latin passage and its translation with ruby
    # controls. Keep the full Latin on the original tier, TC glosses beneath.
    if k in reprise:
        line=tc_chant(reprise[k],rows,reprise)
        # The abbreviated reprise ends one cue before the first rendition.
        end=rows[k][2][0][-1:]
        return line+(end if end in ('」','』') and not line.endswith(end) else '')
    text,spans=rows[k][2]
    assert spans and all(re.search('[一-鿿]',r) for l,h,r in spans),(k,text,spans)
    head=text[:spans[0][0]]
    assert not re.search('[a-zA-Z]',head)
    end=text[-1] if text.endswith(('」','』')) else ''
    return head+('　' if k==4217 else '').join(r for l,h,r in spans)+end

@lru_cache(None)
def converter():
    from opencc import OpenCC
    return OpenCC('s2tw')

@lru_cache(None)
def ui(s):
    if not s:return s
    return converter().convert(s)

NOTES=['F8    日中對照','F8    日文原文','F9    全部注音','F9    僅原作注音',
       'F9    隱藏注音','F10    懸停查詞　開','F10    懸停查詞　關','F8    僅中文']
