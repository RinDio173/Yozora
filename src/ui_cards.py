"""Offline typesetting of a compact in-game dictionary. The frame and prompt strip
come from this local game's dialog and help resources. No external UI process."""
from layout import *
from PIL import ImageDraw,ImageFont
import zipfile
RZ={v:k for k,v in REAL.items() if ('Z',k) in FONTINFO}
if TC:RZ={c:c for L,c in FONTINFO if L=='Z'}
else:RZ.update({'「':'谑','」':'軟','『':'倔','』':'匐'})
names={
 '青子':'青子','草十郎':'草十郎','有珠':'有珠','蒼崎':'苍崎','橙子':'橙子','鳶丸':'鸢丸','静希':'静希','久遠寺':'久远寺',
 '木乃美':'木乃美','槻司':'槻司','律架':'律架','久万梨':'久万梨','詠梨':'咏梨','唯架':'唯架','土桔':'土桔','芳助':'芳助','金鹿':'金鹿','由里彦':'由里彦','周瀬':'周濑','文柄':'文柄','三咲':'三咲'}
additional={}
with zipfile.ZipFile(r/'mahoyo-ja-zh-optional.zip') as z:
 for row in z.read('dictionary.tsv').decode('utf8').splitlines()[1:]:
  w,rd,sense=row.split('\t')
  additional.setdefault((w,rd),[]).append(sense)
from glosses import GLOSS
from cards_context import NOTES_EXACT,COMPOUND,quantity
from functools import lru_cache
import loanwords,unicodedata
POS_LABELS={
 '名':'名词','副':'副词','ナ形':'形容动词','イ形':'形容词','補形':'补助形容词','補動':'补助动词','感':'感叹词',
 '代':'代词','接':'接续词','接頭':'接头词','接尾':'接尾词','連語':'词组','連体':'连体词','名词 · 人名':'人名',
}
def pos_label(raw):
 raw=raw.replace('名名・','名・')
 def conv(m):
  t=m[0]
  if '動' in t and t[-1] in '123':
   return t[:-2]+'动词'+t[-1]
  return POS_LABELS.get(t,t)
 return '／'.join(dict.fromkeys(re.sub(r'[^①-⑳⓪]+',conv,t) for t in raw.split('・')))
@lru_cache(None)
def expand(vals):
 w,y,part,df,lvl,tone=vals
 y=y.removeprefix('@_').strip();w=w.strip()
 lemma='';normal=''
 if df.startswith('辞書形：'):
  lemma,_,df=df[4:].partition('\n')
 if '（原作） / ' in y:
  y,normal=y.split('（原作） / ',1);normal=normal.removesuffix('（辞書）')
 if w=='待' and y=='ま' and lemma in ('待る（まてる）',''):
  lemma='待つ（まつ）';df='等，等候。';part='动词';tone=''
 if (w,df) in loanwords.SOURCE or part=='语境':pass
 elif (w,y) in NOTES_EXACT:
  part,df=NOTES_EXACT[w,y]
 elif (w,y) in COMPOUND and not df:
  norm,part,df=COMPOUND[w,y]
  if not normal:normal=norm
 elif w in names and (y==fixed_names.get(w,y) or not df):
  part='人名' if w!='三咲' else '地名'
  df=names[w];lvl='原作' if lvl=='原作' else ''
 elif part=='数量' and not df:
  df=quantity(w)
 special=loanwords.borrowed(vals)
 if special and (not df or df.startswith('原作注音：')):df=special[2]
 only_note=''
 if df.startswith('原作注音：') and '\n' not in df:
  only_note=df;df=''
 if not df:
  base=re.fullmatch('([^（）]+)（([^（）]+)）',lemma)
  head=base.groups() if base else (w,normal or y)
  if head in NOTES_EXACT:df=NOTES_EXACT[head][1]
  elif head in GLOSS or (w,y) in GLOSS:
   # Do not change a supplied sense or a special reading. Gloss only an empty entry.
   added,df=GLOSS.get(head) or GLOSS[w,y]
   if not part or part=='原作注音':part=added
  else:
   options=list(dict.fromkeys(additional.get(head,[]) or additional.get((w,y),[])))
   lines=[]
   for s in options[:3]:
    if lines and sum(len(d)for d in lines)+len(s)>48:break
    if lines and set(s.split('；'))<=set('；'.join(lines).split('；')):continue
    lines.append(s)
   df='／'.join(lines)
 if only_note:
  if df:df+='\n'+only_note
  else:df=only_note
 if part=='语境':part=''
 if lvl=='补注':lvl=''
 if lvl=='原作':lvl='原作读音'
 if normal:
  if '原作' not in lvl:lvl=('原作读音  '+lvl).strip()
  if not lemma:lemma='读音　'+normal
 if y=='・':y=''
 w=EXTERNAL.get(w,w)
 tr=str.maketrans('“”‘’','「」『』')
 return w.translate(tr),y.translate(tr),pos_label(part),df.translate(tr),lvl,tone,lemma.translate(tr)

NOTES=['F8    日中对照','F8    日文原文','F9    全部注音','F9    仅原作注音','F9    隐藏注音','F10    悬停查词　开','F10    悬停查词　关','F8    仅中文']
if TC:NOTES=traditional.NOTES
@lru_cache(None)
def font_backup():
 f=ImageFont.truetype(__import__('os').environ['YZ_FONT'],60)
 f.set_variation_by_axes([700])
 return f
fallback=set()
@lru_cache(None)
def backup(ch):
 if '\u3400'<=ch<='\u9fff':
  # Keep Chinese definitions on the same SC baseline as the story.
  from serif import cell,face
  serif_face=traditional.tc_font() if TC else face()
  if bytes(serif_face.getmask(ch))!=bytes(serif_face.getmask('\uffff')):
   fallback.add(ch)
   return tuple(im.point(lambda v:max(v-204,0)*5)for im in cell(ch,0,TC))
 f=font_backup()
 assert bytes(f.getmask(ch))!=bytes(f.getmask('\uffff')),repr(ch)
 im=Image.new('L',(73,73))
 # The Cyrillic у and р have deeper descenders than the CJK glyphs.
 # Align the entire Russian spelling on a common baseline with space for the edge.
 cyrillic='\u0400'<=ch<='\u04ff'
 ImageDraw.Draw(im).text((36,54 if cyrillic else 58),ch,fill=255,font=f,anchor='ms')
 if cyrillic:assert im.getbbox() and im.getbbox()[3]<=71,ch
 fallback.add(ch)
 assert im.getbbox(),repr(ch)
 return im,im.filter(ImageFilter.MaxFilter(5))
# Keep the original Japanese proportional face, advance and baseline when the
# script uses a Latin character that the game only ships without its accent.
@lru_cache(None)
def composed(ch):
 from PIL import ImageChops
 base,accent=unicodedata.normalize('NFD',ch)
 source,shift={'\u0301':('é',0),'\u0302':('ê',0),'\u0303':('~',0),'\u0304':('-',-26)}[accent]
 out=[]
 for bottom,top in zip(glyph('J',base),glyph('J',source)):
  body=bottom.copy()
  if base=='i':body.paste(0,(0,0,73,24))
  if source in 'éê':top=top.crop((0,0,73,24))
  mark=Image.new('L',(73,73))
  mark.paste(top,(0,shift))
  out.append(ImageChops.lighter(body,mark))
 assert out[0].getbbox()[1]<23
 return tuple(out)

@lru_cache(None)
def uicell(L,c,s):
 code=c
 if ord(c)>127 and ('J',c) not in FONTINFO:
  parts=unicodedata.normalize('NFD',c)
  if len(parts)==2 and parts[0].isascii() and parts[1] in '\u0301\u0302\u0303\u0304':
   return 'A',c,width('J',parts[0],s)
  if '\u0400'<=c<='\u04ff':return 'S',c,round(s*font_backup().getlength(c)/73)
 if c in GID or isroman(c) or '\u3041'<=c<='\u30ff':L='J'
 if L=='Z':
  if c in RZ:code=RZ[c]
  elif ('Z',c) not in FONTINFO or REAL.get(c,c)!=c:L='S'
 if L=='J' and c not in GID and ('J',c) not in FONTINFO:
  if c in RZ:code=RZ[c];L='Z'
  else:L='S'
 if TC and L=='Z' and FONTINFO[L,code][0]:
  L='J' if ('J',c) in FONTINFO else 'S'
  code=c
 if L=='S':wide=round(.922*s)
 else:wide=width(L,code,s)
 return L,code,wide
def size(L,text,s):
 return sum(uicell(L,c,s)[2] for c in text)
def split(L,t,s,lim,phrase=False):
 result=[]
 for line in t.splitlines():
  while line:
   ln=0
   for i,c in enumerate(line):
    ln+=uicell(L,c,s)[2]
    if ln>lim:break
   else:
    result.append(line);break
   while i>1 and (line[i] in PRIGHT.union(set('。，；！？／）』”')) or line[i-1]in PLEFT or (line[i-1].isascii() and line[i-1].isalnum()and line[i].isascii() and line[i].isalnum())):i-=1
   if L=='J' and i>=6 and '・' in line:
    # For a chanted foreign phrase, prefer the printed word dividers.
    jp_breaks=[j for j in range(3,i+1) if line[j-1]=='・' and size(L,line[j:],s)<=lim]
    if jp_breaks:i=min(jp_breaks,key=lambda j:abs(size(L,line[:j],s)-size(L,line[j:],s)))
   if L=='Z' and i>8:
    # A clause break after a parenthesis must not strand the closing quote.
    breaks=[j for j in range(max(4,i-6),i+1) if line[j-1]in '。；／、，）'
            and (not TC or not line[j:].lstrip().startswith(('」','』')))]
    if breaks:i=breaks[-1]
   if phrase and i>=6 and size(L,line[i:].lstrip(),s)<=lim:
    # Prefer an intact English phrase, or a balanced pair of lines split
    # after a Chinese clause. Retain the ordinary break if neither fits.
    choices=[]
    for j in range(3,i+1):
     first,second=line[:j].rstrip(),line[j:].lstrip()
     if not second or second[0] in PRIGHT.union(set('。，；！？／）』”')):continue
     if first[-1] in PLEFT:continue
     if first[-1] not in '。；／、，）' and not (first[-1].isascii()!=second[0].isascii() and line[j-1:j+1].strip()):continue
     left,right=size(L,first,s),size(L,second,s)
     if left>lim or right>lim or min(left,right)<3*s:continue
     penalty=0 if first[-1] in '。；／、，）' else s*3
     choices.append((abs(left-right)+penalty,j))
    if choices:i=min(choices)[1]
   if i<2:i=max(1,len(line)//2)
   result.append(line[:i].rstrip());line=line[i:].lstrip()
 return result
def label(out,L,t,s,px,py,style):
 for c in t:
  f,g,advance=uicell(L,c,s)
  if not c.isspace():out.append((f,g,round(px+(advance-s)/2),py,s,s,style))
  px+=advance
 return px
def note(txt):
 out=[]
 w=max(366,size('Z',txt,34)+112)
 label(out,'Z',txt,34,(w-size('Z',txt,34))//2,11,0)
 return w,56,0,0,out
def typeset(vals):
 head,rd,part,df,level,pitch,lemma=expand(vals)
 source=loanwords.origin(vals)
 if source:
  source_key,original=source
  source_face='J' if source_key in (loanwords.NATIVE-{'汉字写法'}) or source_key=='构词' else 'Z'
  if source_key=='和制英语':source_key='英语词素'
  elif source_key.endswith('语') and source_key not in ('和制英语',) and len(source_key)<=4:source_key+='原词'
  if source_key in loanwords.NATIVE and original==rd:rd=''
  if source_key in ('日语拟声','日语拟态'):source_key='常见写法'
 # A long loan already spells out every mora. Hide only its repeated
 # hiragana transliteration. Keep every original ruby and dictionary form.
 if source and not loanwords.borrowed(vals) and head.translate(loanwords.HIRAGANA)==rd and size('J',head,46)+size('J',rd,33)>560:rd=''
 if head==rd:rd=''
 if pitch.startswith('辞书重音 ') and lemma.startswith('读音　'):
  lemma+='　'+pitch[len('辞书重音 '):];pitch=''
 elif pitch.startswith('辞书重音 '):pitch=pitch.replace('辞书重音 ','辞书重音　')
 if '原作读音' in level and lemma.startswith('读音　'):
  level=level.replace('原作读音','').strip()
  rd+='　原作'
 meta='　'.join(a for a in [part,pitch,level] if a)
 if TC:
  meta=traditional.ui(meta)
  df=traditional.ui(df)
  if source:source_key=traditional.ui(source_key)
 preferred=(46,33,28,32,30)
 for h,rs,ms,bs,ls in (preferred,(42,30,26,30,28),(38,28,25,28,26)):
  maxinner=712
  tw=size('J',head,h);rw=size('J',rd,rs);mw=size('Z',meta,ms)
  pair=tw+(21+rw if rd else 0)
  together=pair<maxinner-8
  sider=together and pair+mw+45<=maxinner and (pair+mw+45<=545 or (df and len(df)>12))
  outer=pair if together else max(tw,rw)
  if sider and mw:outer+=mw+48
  inner=min(maxinner,max(outer,mw,308 if df else 280,min(654,size('Z',df.replace('\n',''),bs)+8),
                         size('J',lemma,ls)+113 if lemma else 0))
  if source:
   value_size=bs+4
   keywidth=size('Z',source_key,ms)
   origin_pad=keywidth+21
   source_width=size(source_face,original,value_size)
   # Keep complete words together. Give the original spelling priority over
   # the smaller metadata; wrap phrases at a space before reducing text size.
   while source_width+origin_pad>maxinner and value_size>bs-1:
    value_size-=1;source_width=size(source_face,original,value_size)
   inner=min(maxinner,max(inner,origin_pad+source_width+6))
  px=56;out=[];y=30
  if together:
   label(out,'J',head,h,px,y,0)
   if rd:label(out,'J',rd,rs,px+tw+21,y+h-rs-3,1)
   if meta and sider:label(out,'Z',meta,ms,px+inner-mw,y+h-ms-3,2)
   y+=h
  else:
   for line in split('J',head,h,inner):
    label(out,'J',line,h,px,y,0);y+=h+3
   for line in split('J',rd,rs,inner):
    label(out,'J',line,rs,px,y,1);y+=rs+3
  if meta and not sider:
   y+=4
   for line in split('Z',meta,ms,inner):
    label(out,'Z',line,ms,px,y,2);y+=ms+2
  bar=0
  if lemma or df:
   y+=11;bar=y;y+=12
  if source:
   for oi,chunk in enumerate(split(source_face,original,value_size,inner-origin_pad)):
    if not oi:label(out,'Z',source_key,ms,px,y+(value_size-ms)//2+1,2)
    label(out,source_face,chunk,value_size,px+origin_pad,y,1)
    y+=value_size+4
   y+=4
  if lemma:
   if lemma.startswith('读音　'):key='辞书读音';lemma2=lemma[3:]
   else:key='辞书形';lemma2=lemma
   if TC:key=traditional.ui(key)
   prefix=size('Z',key,ls)+20
   for i,line in enumerate(split('J',lemma2,ls,inner-prefix)):
    if not i:label(out,'Z',key,ls,px,y,2)
    label(out,'J',line,ls,px+prefix,y,1)
    y+=ls+4
   y+=2
  if df:
   for line in split('Z',df,bs,inner,phrase=bool(source)):
    label(out,'Z',line,bs,px,y,0);y+=bs+5
   y-=4
  hh=y+32
  if hh<=432:break
 priority=(900 if source else 0)+(2000 if df else 0)+(160 if '原作' in level else 0)+(600 if rd else 0)
 ww=inner+2*px
 assert hh<=460 and ww<=824 and out, (vals,ww,hh)
 for L,c,x,y,w,h,style in out:
  assert x>=8 and y>=0 and x+w<ww and y+h<hh,(L,c,x,y,w,h,ww,hh,vals)
 return ww,hh,bar,priority,out
def frame_images():
 d=Image.open('ui/dialog_win.png').convert('RGBA').crop((16,4,912,315)).resize((640,222),Image.Resampling.LANCZOS)
 t=Image.open('ui/mode_help.png').convert('RGBA').resize((512,56),Image.Resampling.LANCZOS)
 return d,t
def compile_ui(values,make_glyph,itempack,items):
 tab=bytearray();total=0
 for i,rec in enumerate([note(t) for t in NOTES]+[typeset(v) for v in values]):
  w,h,bar,pr,its=rec
  tab.extend(struct.pack('<I6H',len(items)//itempack.size,len(its),w,h,bar,pr,0))
  for L,c,x,y,gw,gh,style in its:
   index,dx,dy=make_glyph(L,c,gw,gh)
   items.extend(itempack.pack(x+dx,y+dy,index,style,0))
  total+=len(its)
 d,t=frame_images()
 tab.extend(d.tobytes('raw','BGRA'));tab.extend(t.tobytes('raw','BGRA'))
 print('card glyphs',total,'frame',d.size,'bar',t.size,'missing filled',len(fallback))
 return tab,(len(values)+len(NOTES),d.width,d.height,t.width,t.height)
