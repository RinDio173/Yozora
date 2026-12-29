"""Make an offline layout recipe, keeping the installed YOZORA05 byte format intact.

The game's own Japanese lines and the staged Chinese CTD supply the base glyphs.
Existing texture cells become integer sampling recipes, independent of system fonts.
"""
from pathlib import Path
from collections import Counter
import json,struct,math
import numpy as np

def sample_kernel(width):
    """A normalized, 22-bit fixed point, windowed sinc table for a 73px source."""
    def sinc(a):
        return 1.0 if a==0 else math.sin(math.pi*a)/(math.pi*a)
    ratio=73.0/width
    assert 1<=width<=73
    yield bytes([width])
    for j in range(width):
        center=(j+.5)*ratio
        a=max(0,int(center-3*ratio+.5))
        b=min(73,int(center+3*ratio+.5))
        coeffs=[]
        for i in range(a,b):
            x=(i-center+.5)*(1/ratio)
            coeffs.append(sinc(x)*sinc(x/3) if -3<=x<3 else 0.)
        s=sum(coeffs)
        values=[int((v/s)*(1<<22)+(.5 if v>=0 else -.5)) for v in coeffs]
        assert sum(abs(v) for v in values)*255+(1<<21)<2**31
        yield struct.pack('<BB'+'i'*len(values),a,b-a,*values)

def scripts(game_text,tc):
    from base import hfa
    result=[]
    for name,raw in hfa(game_text):
        if name!=('script_text_zt.ctd' if tc else 'script_text_zc.ctd'):continue
        # The translated CTD uses the fixed literal format produced by pack.py.
        assert raw[48:55]==bytes([6,7,7,14,7,2,128])
        plain=b''.join(raw[p+1:p+129] for p in range(567,len(raw),129))
        assert len(plain)==struct.unpack_from('<I',raw,32)[0]
        result=plain.decode('utf8').split('\n')
    return Path('og/script_text_ja.ctd').read_bytes().decode('utf8').split('\n'),result

def columns(data,width):
    return b''.join(data[i::width] for i in range(width))

def make_recipe(source,target):
    data=source.read_bytes()
    plan=json.loads(source.with_suffix('.tiles.json').read_text('ascii'))
    sig,length,nrows,ni,nh,ng,pbytes,tbytes,*_=struct.unpack_from('<8s12I',data)
    assert sig==b'YOZORA05' and len(data)==length and ng==len(plan)
    rows=data[56:56+nrows*28]
    pos=56+len(rows)
    items=bytearray(data[pos:pos+ni*12]);pos+=len(items)
    hits=data[pos:pos+nh*12];pos+=len(hits)
    atlas=data[pos:pos+ng*8];pos+=len(atlas)
    assert length==pos+pbytes+tbytes
    sheets=sorted({p[0] for p in plan})
    assert sheets[0]=='' and len(sheets)<=255
    sizes=sorted({i for p in plan for i in p[2:4]})
    kinds={};table=bytearray();subsets=bytearray();end=0
    codes=[];faces=[];coords=[]
    for row,(at,cw,ch) in zip(plan,struct.iter_unpack('<IHH',atlas)):
        name,cell,w,h,x,y,letter,code=row
        face=kinds.setdefault((letter,w,h),len(kinds))
        assert at==end and cw+x<=w and ch+y<=h
        end=at+cw*ch*2
        table.extend(struct.pack('<8BHH',sheets.index(name),cell,w,h,x,y,cw,ch,code,face))
        if not name:subsets.extend(data[pos+at:pos+end])
        codes.append(chr(code));faces.append(face);coords.append((x,y))
    assert end<=pbytes<end+4 and not any(data[pos+end:pos+pbytes])
    assert len(set(zip(codes,faces)))==ng
    # Reuse local script positions. Separate contexts are kept for Japanese and Chinese.
    source_lines=scripts(source.parent/'data00200.hfa',source.name=='Yozora-TC.bin')
    assert all(len(ls)==nrows//4+1 and max(ord(c) for row in ls for c in row)<=65535 for ls in source_lines)
    xy=np.ndarray((ni,2),dtype='<i2',buffer=items,strides=(12,2))
    gid=np.ndarray((ni,),dtype='<u4',buffer=items,offset=4,strides=(12,))
    xy-=np.array(coords,dtype='<i2')[gid]
    xy[1:]=xy[1:]-xy[:-1]
    match=Counter()
    pack=struct.Struct('<I').pack_into
    for i,(start,n,*_) in enumerate(struct.iter_unpack('<5I4H',rows)):
        if not n:continue
        k=i%(nrows//4)
        cursor=[0,0]
        for j in range(start,start+n):
            style=items[12*j+8]
            if style!=0 and style!=3:continue
            idx=int(gid[j]);lang=style//3
            line=source_lines[lang][k]
            at=line.find(codes[idx],cursor[lang])
            delta=0
            if at<0 or at-cursor[lang]>255:
                # A single screen event may join a few adjacent CTD entries.
                for rel in (1,2,3,-1,-2,-3):
                    if not 0<=k+rel<nrows//4:continue
                    at=source_lines[lang][k+rel].find(codes[idx])
                    if 0<=at<=255:
                        delta=rel
                        break
                if not delta:
                    # Japanese exceptions are quotation changes and gaiji only.
                    if lang==0:assert codes[idx] in '「」『』' or 0xe800<=ord(codes[idx])<=0xe806
                    match[lang,'explicit']+=1
                    continue
            slot=at if delta else at-cursor[lang]
            pack(items,12*j+4,0x80000000|((delta&127)<<24)|(slot<<16)|faces[idx])
            if not delta:cursor[lang]=at+1
            match[lang,'local']+=1
    print('Offline script positions',match,'tiles',ng,'literal tiles',sum(not p[0] for p in plan),'sizes',len(sizes),'shapes',len(kinds))
    assert match[0,'local']>match[0,'explicit']*30
    assert match[1,'local']>match[1,'explicit']*30
    # The remaining bytes are simple column-major arrays, small font supplements
    # and normalized filter taps. No font renderer or interpreter runs on the target.
    with target.open('wb') as out:
        out.write(b'YOF1'+data[:56])
        out.write(bytes([len(sheets)-1]))
        for name in sheets[1:]:
            encoded=name.encode('ascii')
            out.write(bytes([len(encoded)])+encoded)
        out.write(bytes([len(sizes)]))
        for width in sizes:out.writelines(sample_kernel(width))
        out.write(columns(table,12))
        out.write(columns(rows,28))
        out.write(columns(items,12))
        out.write(columns(hits,12))
        out.write(struct.pack('<I',len(subsets)))
        out.write(subsets)
        out.write(data[pos+pbytes:])
    print('Layout recipe',target.stat().st_size,'bytes; full local cache',length)
