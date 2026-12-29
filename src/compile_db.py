"""Convert records from the line planner to a memory-mappable glyph cache."""
from layout import *
from PIL import ImageChops
from ui_cards import NOTES,backup,compile_ui,composed
import io
sig=b'YOZORA05'
F_HEADER=struct.Struct('<8s12I')
F_ROW=struct.Struct('<5I4H')
F_ITEM=struct.Struct('<hhIBB2x')
F_TAGGED=struct.Struct('<hhIBBBB')
F_HIT=struct.Struct('<4hI')
F_GLYPH=struct.Struct('<IHH')
def phases(r,play):
 # Store an 8-bit normalized time in the formerly unused byte of Item.
 # A paired clause gets one shared start and end, including wrapped lines.
 times=[0]*len(r.items)
 if not play:return 0,times
 bands={}
 for i,(_,_,_,y,_,_,style,_) in enumerate(r.items):
  if style in (0,3):
   bands.setdefault(r.bands[y],([],[]))[int(style==3)].append(i)
 total=0
 for sides in bands.values():
  length=max(map(len,sides))
  for side in sides:
   for j,i in enumerate(side):times[i]=total+round(j*(length-1)/max(1,len(side)-1))
  total+=length
 assert 0<total<65536
 for i,b in r.bases.items():
  assert r.items[b][6] in (0,3) and r.items[i][6] not in (0,3)
  times[i]=times[b]
 return total,[round(t*255/max(1,total-1)) for t in times]

def compile_db(to):
 records,triggers,pagestats=pickle.load(open(PREFIX+'layout.pkl','rb'))
 chars={};plan=[];letters=bytearray();pixels=bytearray()
 lex={}
 def word(vals):
  if vals not in lex:
   lex[vals]=len(lex)+len(NOTES)
  return lex[vals]
 def char(L,c,w,h):
  key=(L,c,w,h)
  if key not in chars:
   original=backup(c) if L=='S' else composed(c) if L=='A' else glyph(L,c)
   mask,edge=[layer.resize((w,h),Image.Resampling.LANCZOS) for layer in original]
   # Drop the one-pixel ringing far outside of the stroke.
   mask=mask.point([0,0,0]+list(range(3,256)))
   edge=edge.point([0,0,0]+list(range(3,256)))
   assert mask.getbbox(),(key,REAL.get(c))
   box=ImageChops.lighter(mask,edge).getbbox()
   x,y,r,b=box;mask=mask.crop(box);edge=edge.crop(box)
   chars[key]=(len(chars),x,y)
   # Record the source tile (where available), size and crop for offline restoration.
   sheet,cell='',0
   if L in 'JZIB' and c not in GID:
    half,num,_=FONTINFO[L,c]
    page,cell=divmod(num,98)
    if L=='J':sheet=('FONT_ja_H%02d' if half else 'FONT_ja_%03d')%page
    if L=='Z' and not half:sheet=('FONT_zt_%03d' if TC else 'FONT_zc_%03d')%page
    if L=='B':sheet='FONT_ja_font3_%02d'%page
    if L=='I':sheet='FONT_ja_italic_%02d'%page
    if sheet:sheet+='.mzp'
   plan.append((sheet,cell,w,h,x,y,L,ord(c)))
   letters.extend(F_GLYPH.pack(len(pixels),r-x,b-y))
   pixels.extend(Image.merge('LA',(mask,edge)).tobytes())
  return chars[key]
 rows=bytearray();items=bytearray();hits=bytearray()
 compact=pickle.load(open(PREFIX+'compact.pkl','rb'))
 for number in range(N*4):
  if number==N:records=compact
  if number==N*2:
   del records,compact
   records=pickle.load(open(PREFIX+'chinese.pkl','rb'))
  if number==N*3:records=pickle.load(open(PREFIX+'chinese_small.pkl','rb'))
  k=number%N
  if k not in records or k>=24121:
   rows.extend(bytes(F_ROW.size));continue
  r=records[k]
  ix=len(items)//F_ITEM.size;hx=len(hits)//F_HIT.size
  steps,ticks=phases(r,number//N in (0,2) and k<24015)
  for tick,(L,c,x,y,w,h,sty,effect) in zip(ticks,r.items):
   gid,dx,dy=char(L,c,w,h)
   items.extend(F_TAGGED.pack(x+dx,y+dy,gid,sty,effect,r.bands.get(y,0),tick))
  for x,y,xe,ye,info in r.hits:
   hits.extend(F_HIT.pack(x,y,xe,ye,word(info)))
  rows.extend(F_ROW.pack(ix,len(r.items),hx,len(r.hits),r.page,*r.cursor,r.stmt,steps))
  if k%3000==0:print('compiled',k,len(chars),len(lex))
 texts,meta=compile_ui(lex,char,F_ITEM,items)
 while len(pixels)%4:pixels.append(0)
 db=rows+items+hits+letters+pixels+texts
 head=F_HEADER.pack(sig,F_HEADER.size+len(db),N*4,len(items)//F_ITEM.size,len(hits)//F_HIT.size,len(chars),len(pixels),len(texts),*meta)
 print(F_HEADER.unpack(head),len(lex))
 to.parent.mkdir(parents=True,exist_ok=True)
 to.write_bytes(head+db)
 import json
 to.with_suffix('.tiles.json').write_text(json.dumps(plan,separators=(',',':')),encoding='ascii')
if __name__=='__main__':compile_db(Path('build')/CACHE)
