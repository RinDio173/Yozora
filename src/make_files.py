from markers import *
from layout import pages,Record,TRANS,RHYME,RIPPLE,REAL,isroman
from extract import unmx
from serif import chinese_sheet
import pickle
def mkfonts(f,extra,bar=208):
 # Keep the original Japanese proportional widths together with both half-width pages.
 f['Font020000.ccit']=f['Font000000.ccit']
 for name,v in list(f.items()):
  i=fontid(name)
  if name.startswith('FONT_zc_H'):f[name]=f[name.replace('FONT_zc_H','FONT_ja_H')]
  elif i:f[name]=mzp_font(v,chinese_sheet(i))
 for cod,mode,pat in [('020001','main','FONT_zc_%03d.mzp'),('020100','ital','FONT_zc_italic_%02d.mzp'),('020200','nz','FONT_zc_font3_%02d.mzp')]:
  d,coords=ccit('og/Font'+cod+'.ccit')
  chars=sorted(d,key=d.get)
  assert [d[c]for c in chars]==list(range(len(d)))
  if not coords:coords=[(i//98,i%14*73,i%98//14*73,73,73) for i in range(len(chars))]
  codes=extra[mode]
  if not codes:continue
  if mode=='nz':
   used=set(''.join(TRANS[19667:20467]))
   free=[i for i in range(len(chars)-1,0,-1) if chars[i] not in used and not chars[i].isascii()]
  else:free=list(range(len(chars),len(chars)+len(codes)))
  sheets={}
  def copy_cell(num,raw,src):
   name=pat%(num//98)
   if name not in sheets:sheets[name]=Image.frombytes('L',(1024,1024),unmx(f[name]))
   sx=src%14*73;sy=src%98//14*73;tx=num%14*73;ty=num%98//14*73
   for dy in (0,511):sheets[name].paste(raw.crop((sx,sy+dy,sx+73,sy+73+dy)),(tx,ty+dy))
  if mode=='ital':
   italic,boxes=ccit('og/Font000100.ccit')
   raw=Image.frombytes('L',(1024,1024),Path('glyphs/FONT_ja_italic_00.bin').read_bytes())
   for cc,num in d.items():
    if cc.isascii() and cc in italic:
     assert num==italic[cc]<98
     copy_cell(num,raw,num)
     coords[num]=boxes[num]
  assert len(free)>=len(codes)
  for c,ident in zip(sorted(codes),free):
   j=ord(c)-0x3400
   x=ident%14*73;y=ident%98//14*73
   coord=(ident//98,x+28,y,17,73)
   if ident<len(chars):
    chars[ident]=c;coords[ident]=coord
   else:
    assert ident==len(chars)
    chars.append(c);coords.append(coord)
   name=pat%(ident//98)
   if name not in sheets:sheets[name]=Image.frombytes('L',(1024,1024),unmx(f[name]))
   dr=ImageDraw.Draw(sheets[name])
   for v in (y,y+511):
    dr.rectangle((x,v,x+72,v+72),fill=204)
    for k,b in enumerate([1]+[(j>>i)&1 for i in range(6)]+[1]):
     if b:dr.rectangle((x+32,v+3+k*9,x+40,v+8+k*9),fill=bar)
  if mode=='ital':
   # The two remapped Sumisora quotation marks must have their own occupied cells.
   normal,_=ccit('og/Font020001.ccit')
   for new in ('谑','軟','倔','匐'):
    if new not in chars:
     num=len(chars);src=normal[new];assert num<294
     raw=Image.frombytes('L',(1024,1024),(a/'fonts'/f'font_replace-{src//98+3}.bin').read_bytes())
     copy_cell(num,raw,src)
     chars.append(new);coords.append((num//98,num%14*73,num%98//14*73,73,73))
  assert len(set(chars))==len(chars)
  print(mode,len(codes),list(sheets),len(chars))
  for name,sheet in sheets.items():f[name]=mzp_font(f[name],sheet.tobytes())
  f['Font'+cod+'.ccit']=pack(mkcc(chars,coords))
 return f
def lines_for_patch(options=False,nz=True):
 pgs,dupes=pages()
 t=list(TRANS);special={'main':set(),'ital':set(),'nz':set()}
 keys=set()
 for pg in pgs:
  for e in pg:
   k=e.trigger
   if k<0 or k>=24121 or (not options and k>=24015):continue
   if e.stem.startswith('nz') and not nz:continue
   # These lyrics contain the same English in both tables. Keep the original music cue and italic typography.
   if k in RHYME:continue
   seq=('@r' if k in RIPPLE else '')+mark(k)
   if '@i' in e.ref and k not in RIPPLE:special['ital'].update(seq)
   if e.stem.startswith('nz') or k==20401:special['nz'].update(seq)
   special['main'].update(mark(k))
   if k not in keys:t[k]=seq+TRANS[k];keys.add(k)
 for alt in (4623,21344):
  t[alt]=mark(alt)+TRANS[alt];special['main'].update(mark(alt));keys.add(alt)
 print('tagged',len(keys),sorted(keys)[-10:])
 return t,special
def build(out='build',bar=208,nz=True,options=True):
 t,special=lines_for_patch(options,nz)
 assert all(v==u or v==('@r' if i in RIPPLE else '')+mark(i)+u for i,(v,u) in enumerate(zip(t,TRANS)))
 f=mkfonts(dict(hfa(g/'data00100.hfa')),special,bar)
 from tc_archive import tc_fonts,tc_script
 assert not TC
 zt,flags=tc_script(t,TRANS)
 tc_fonts(f,flags,pages()[0],RIPPLE)
 writehfa(Path(out)/'data00100.hfa',f)
 scripts=dict(hfa(g/'data00200.hfa'))
 for code,lines in [('zc',t),('zt',zt)]:
  scripts['script_text_'+code+'.ctd']=pack('\r\n'.join(lines)+'\r\n')
 writehfa(Path(out)/'data00200.hfa',scripts)
 (Path(out)/'tc.flags').write_bytes(flags)
 print('done',out)
if __name__=='__main__':build()
