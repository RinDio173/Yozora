from cards_context import build_compounds,extend_stems
from readings import *
import loanwords
from pages import scanned
from extract import alpha
from serif import chinese_sheet
from PIL import Image,ImageFilter
from dataclasses import dataclass,field
from math import floor,ceil
from functools import lru_cache
import time,array
D=Path("build");D.mkdir(exist_ok=True)
ROWS=pickle.load(open('reading.pkl','rb'))
N=len(ROWS)
from quotes import SHOW_CN as TRANS,REAL,SHOW_JA,jp_view,printed
if TC:
 import traditional
 TRANS,ROWS=traditional.steam_rows(ROWS,parse)
 REAL={}
 def printed(s):return s
J_ORIG=text('og/script_text_ja.ctd')
# The original engine expands bracket tokens through the shared GAIJI sheet.
EXTERNAL={f'[{s}]':chr(0xe800+i) for i,s in enumerate(('heart','ageage','ansz','ingz','eywz','swel','onpu'))}
GID={v:i for i,v in enumerate(EXTERNAL.values())}
FONTINFO={}
for L,ver in [('J','000'),('Z','030' if TC else '020')]:
 c,_=ccit('og/Font'+ver+'001.ccit')
 d,coord=ccit('og/Font'+ver+'000.ccit')
 for ch,num in c.items():FONTINFO[L,ch]=[False,num,73]
 for ch,num in d.items():
  if (L,ch) not in FONTINFO:FONTINFO[L,ch]=[True,num,coord[num][3]]
for L,ver in [('I','000100'),('B','000200')]:
 d,coords=ccit('og/Font'+ver+'.ccit')
 for ch,num in d.items():FONTINFO[L,ch]=[True,num,coords[num][3]]
ITALICS={k for f,i,c,r,keys,gap in scanned() if b'@i' in r and f!='test_script' for k in keys}
RHYME={1369,1378,1393,1502,1539,1572,1610,1616,3023,3024}
RIPPLE={17079,17080,17088,17089,17104,17105}
RED={6201,17079,17080,17088,17089,17104,17105,17112,17113,17115,17116,18437,18439,18442,18446,21829,23101,*range(23637,23647),*range(23932,23942)}
# The Japanese bubble and italic fonts have small inventories. Use the same regular
# Japanese ruby face for a whole reading tier to avoid mixed styles within a word.
# Only identical Latin lines, including those with original Japanese pronunciation.
SINGLE={k for k,(src,spans,zh,_) in enumerate(ROWS) if k<24015 and re.search('[A-Za-z]{3}',src) and not zh[1] and jp_view(k,parse(SHOW_JA[k])[0]).strip('“”「」『』　 ')==printed(zh[0]).strip('“”「」『』　 ')}
CHANTS={4165,4166,4205,4206,4217,4901,4902,4908,4909,4910,4923,4924,4925,4926,5046,5047,5048,5266,5267,5268,5285,5286}
LATIN_LINES=CHANTS|{5150,5151,5210,5211}
# Four repeated Latin lines only carry phonetic readings on their second
# appearance. Reuse the exact same source translation at the second cue.
REPRISE={5150:4165,5151:4166,5210:4908,5211:4909}
for k0,k1 in REPRISE.items():
 assert ROWS[k0][0].strip('“”「」『』　 ')==ROWS[k1][0].strip('“”「」『』　 ')
SINGLE-=REPRISE.keys()
# Opening mark of the shared English nursery rhyme on the next line.
if TC:
 # English refrains use different punctuation, spacing and quote styles in ZT.
 # Compare words before keeping the original single printed line.
 for k,(source,_,(zh,spans),_) in enumerate(ROWS[:24015]):
  words=re.findall('[A-Za-z]+',source)
  if words and not spans and words==re.findall('[A-Za-z]+',zh) and not HAN.search(source+zh) and not re.search('[ぁ-ヶ]',source+zh):
   if k not in REPRISE:SINGLE.add(k)
assert ROWS[3023][0]=='“' and 3024 in SINGLE
SINGLE.add(3023)
import errata_ja
def chant_translation(k):
 if TC:return traditional.tc_chant(k,ROWS,REPRISE)
 if k in REPRISE:
  line=chant_translation(REPRISE[k])
  if k==5211:line+='軟'
  return line
 src,spans,(zh,zs),_=ROWS[k]
 assert zs and spans and src.strip('“”「」『』　 ')==printed(zh).strip('「」『』　 ')
 line=zh[:zs[0][0]]+('　' if k==4217 else '').join(y for l,h,y in zs)
 if printed(zh).endswith('」'):line+='軟'
 assert not re.search('[a-zA-Z]',printed(line)) and HAN.search(printed(line))
 return line
def isroman(c):
 return c.isascii() or c in 'àäèéêïó' or 'Ａ'<=c<='Ｚ' or 'ａ'<=c<='ｚ' or '０'<=c<='９'
@lru_cache(None)
def typeface(L,c,variant):
 if c in GID:return 'J',c
 true=actual(L,c)
 if L=='J' or isroman(true) or (TC and true=='×'):
  if variant and (variant,true) in FONTINFO:return variant,true
  if ('J',true) in FONTINFO:return 'J',true
 return L,c
@lru_cache(None)
def sheet(L,half,p):
 if L in ('I','B'):f=Path('glyphs')/('FONT_ja_%s_%02d.bin'%('italic' if L=='I' else 'font3',p))
 elif L=='J':f=Path('glyphs')/('FONT_ja_H%02d.bin'%p if half else 'FONT_ja_%03d.bin'%p)
 elif TC:
  assert not half
  return alpha(traditional.tc_sheet(p))
 else:return alpha(chinese_sheet(p+(1 if half else 3)))
 return alpha(f.read_bytes())
@lru_cache(None)
def glyph(L,ch):
 if ch in GID:
  sheet0=Image.frombytes('L',(1024,1024),Path('glyphs/gaiji.bin').read_bytes())
  x=GID[ch]*73
  return sheet0.crop((x,0,x+73,73)),sheet0.crop((x,511,x+73,584))
 half,num,wd=FONTINFO[L,ch];idx=num%98
 im=sheet(L,half,num//98)
 x=idx%14*73;y=idx//14*73
 return im.crop((x,y,x+73,y+73)),im.crop((x,y+511,x+73,y+584))
def actual(L,c):return REAL.get(c,c) if L=='Z' else c
def width(L,c,s):
 if c=='^':return 0
 if c in GID:return round(s*.922)
 if (L,c) not in FONTINFO:raise ValueError([L,c])
 half,idx,wd=FONTINFO[L,c]
 return max(2,round(s*(max(wd-4,19)/73 if half else 0.922)))
@dataclass
class Unit:
 owner:int
 key:int
 lang:str
 a:int
 b:int
 t:str
 rd:str=''
 style:int=0
 @property
 def variant(self):
  if self.key in ITALICS:return 'I'
  if 19667<=self.key<=20466:return 'B'
  return ''
 def face(self,c,ruby=False):
  # Added readings follow the base face if the glyph is in the original italic/bubble atlas.
  return typeface(self.lang,c,'' if ruby and not isroman(actual(self.lang,c)) else self.variant)
 def first(self):return actual(self.lang,self.t[0])
 def last(self):return actual(self.lang,self.t[-1])
def list_units(k,lang,owner):
 src,js,(zh,zs),cards=ROWS[k]
 if k in LATIN_LINES and lang=='Z':
  zh=chant_translation(k);zs=[]
 if lang=='J':
  src=parse(SHOW_JA[k])[0]
  assert len(src)==len(ROWS[k][0])
  js=errata_ja.display(k,js)
  if k in (5210,5211):
   # The game positions these readings on the first few letters, with
   # extra manual offsets. Center each pronunciation over the complete word.
   wider=[]
   for start,end,rd,typ in js:
    word=re.match('[A-Za-z]+',src[start:])
    assert word
    end=max(end,start+word.end())
    assert not wider or wider[-1][1]<=start
    wider.append((start,end,rd,typ))
   js=wider
 txt,spans=(src,js) if lang=='J' else (zh,[(*z,0) for z in zs])
 M={c[0]:c[1:] for c in spans}
 us=[];p=0
 while p<len(txt):
  q,rd,typ=M.get(p,(p+1,'',0))
  if rd.startswith('@_'):rd=rd[2:]
  if txt[p]=='[' and q==p+1:
   for tag in EXTERNAL:
    if txt.startswith(tag,p):q=p+len(tag);break
  line=EXTERNAL.get(txt[p:q],txt[p:q])
  us.append(Unit(owner,k,lang,p,q,line,rd,typ))
  p=q
 if lang=='J':
  if k==8068:us.insert(0,Unit(owner,k,lang,-1,0,'「'))
  if k==11501:
   assert us[-1].t in '」』' and not us[-1].rd
   us.pop()
 return us
PRIGHT=set('。．、，,.:?!）］」』〉》】〕）”’!?！？」：；～〜ー…‥ぁぃぅぇぉゃゅょっァィゥェォッャュョヮ・％')
PLEFT=set('“‘「『（【《〈〔［(')
def allow(a,b):
 x,y=a.last(),b.first()
 if x in PLEFT or y in PRIGHT:return False
 if x.isascii() and y.isascii() and x.isalnum() and y.isalnum():return False
 if x==y and x in '―…─':return False
 if 'ァ'<=x<='ヿ' and 'ァ'<=y<='ヿ' and x!='・' and y!='・':return False
 return True
def dim(u,S):
 L=u.lang
 wid=sum(width(*u.face(c),S) for c in u.t)
 if not u.rd:return (wid,wid,0,0)
 rs=max(15,round(S*.495))
 rw=sum(width(*u.face(c,True),rs) for c in u.rd)
 # Give long furigana its own horizontal room. Limit extra distance around a short stem.
 ww=max(wid,min(rw,max(round(rw*.83),min(round(rw*.93),wid+round(S*.23)))))
 return (ww,wid,rw,rs)
from linebreaks import sections,BREAKS
def wrap(units,S,W,review=False):
 regular=flow(units,S,W)
 if review or not any(u.key in BREAKS for u in units):return regular
 pieces=sections(units,len(regular)>1)
 if len(pieces)<2:return regular
 result=[]
 for part in pieces:
  line=[(u,dim(u,S))for u in part]
  if sum(v[0]for u,v in line)<=W*1.055:result.append(line)
  else:result.extend(flow(part,S,W))
 return result
def flow(units,S,W):
 out=[]
 line=[];w=0
 # Keep long glossed Latin lines, including final letters and punctuation, together.
 if (units[0].key in LATIN_LINES and units[0].lang=='J') or any(len(u.t)>=14 and u.rd and re.search('[A-Za-z]{3}',u.t) for u in units):
  candidate=[(u,dim(u,S)) for u in units]
  if sum(d[0] for u,d in candidate)<=W*1.65:return [candidate]
 for u in units:
  met=dim(u,S)
  ww=met[0]
  if w+ww>W and line:
   i=len(line)
   while i>0 and not allow(line[i-1][0],line[i][0] if i<len(line) else u):i-=1
   if u.owner==11484 and i:
    # Leave a complete second clause with the heart rather than a short dangling tail.
    options=[j for j in range(1,i+1) if line[j-1][0].last()=='！']
    if options:i=options[-1]
   if u.key==5255 and i:
    # Several independent glosses in this incantation span a single phrase.
    # Keep them together by breaking at sentence boundaries.
    possible=[ix for ix in range(1,i+1) if line[ix-1][0].last() in '。，、' and sum(t[1][0] for t in line[ix:])+ww<=W]
    if possible:i=possible[-1]
   if i<=0 or sum(t[1][0] for t in line[i:])+ww>W:i=len(line)
   out.append(line[:i]);line=line[i:];w=sum(t[1][0] for t in line)
  line.append((u,met));w+=ww
 if line:out.append(line)
 # Avoid one or two stray characters or a lone closing bracket on a new line.
 # If the line is only just too wide, squeeze the entire row by <= 5 percent.
 # Otherwise prefer an earlier sentence boundary for the last break.
 if len(out)>=2 and sum(d[0] for u,d in out[-1])<S*5.2:
  both=out[-2]+out[-1]
  if sum(d[0] for u,d in both)<=W*1.052:
   out[-2:]=[both]
  else:
   pick=[]
   for cut in range(len(out[-2])-1,0,-1):
    tail=sum(d[0] for u,d in both[cut:])
    if tail>W*.75:break
    if tail<5*S or not allow(both[cut-1][0],both[cut][0]):continue
    sep=both[cut-1][0].last()
    if sep in '。？！，、；,.!?」』':pick.append((abs(tail-W*.46),cut))
    elif sep in 'てでとはにがもを　 ' or both[cut][0].first() in '「『':pick.append((W+abs(tail-W*.40),cut))
   if pick:
    cut=min(pick)[1];out[-2:]=[both[:cut],both[cut:]]
 return out
@dataclass
class Ev:
 keys:list
 stem:str=''
 ref:str=''
 mode:int=2
 gap:int=0
 trigger:int=-1
 def __post_init__(self):
  self.trigger=next((k for k in self.keys if TRANS[k].strip() or J_ORIG[k].strip()),-1)
def pages():
 result=[];last=None;seen=set();repeated=[]
 for f,i,c,r,keys,gap in scanned():
  if f.startswith('teatime') or f=='test_script':continue
  if not keys:
   if c[5]==2:last=None
   continue
  balloon= re.findall(rb'\x00\x00\x00\x00(.{4})\x03\x00\x00\x00.{4}\x00\x00\x00\x00([\x51-\x55])\x04\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xe9\x00\x00\x00',gap,re.S) if f.startswith('nz') else []
  if keys==[4623] and 4622 in seen:
   seen.update(keys)
   continue
  if f!=last or page[-1].mode==2 or balloon:
   page=[];result.append(page)
  last=f
  # Count explicit native line spacing commands only, never debug line numbers.
  blanks=len(re.findall(rb'\x7f\x00\x00\x00.{8}\x42\x01\x00\x00',gap,re.S))
  ev=Ev(keys,('memory' if keys[0]==20401 else f),r.decode(),c[5],min(3,blanks))
  if balloon:
   flags={k[0]:int.from_bytes(v,'little') for v,k in balloon}
   ev.nline=flags.get(84,3)
   ev.bubble=flags.get(81,0)
  if ev.trigger==21344 and page and page[-1].trigger==21343:
   # The scenario tests mutually exclusive language slots. Both alternatives use
   # identical text. Allocate a single position and clone it for the other trigger.
   seen.update(keys)
   continue
  if page and page[-1].trigger>=0 and page[-1].trigger==ev.trigger:
   repeated.extend(keys);continue
  page.append(ev)
  if set(keys)&seen:repeated.extend(set(keys)&seen)
  seen.update(keys)
 for k in range(N):
  if k not in seen:result.append([Ev([k],'extra')])
 return result,sorted(set(repeated))
def groups(pg):
 gs=[];prev=None
 for e in pg:
  if e.trigger<0:continue
  cont=bool(prev and (prev.mode==0 or prev.ref.endswith('@n')) and not e.ref.startswith('\n') and not prev.ref.endswith('\n@n') and e.trigger not in RIPPLE)
  if not cont or e.trigger==5464:gs.append([])
  gs[-1].append(e);prev=e
 # Long passages with several independent voiced events read more naturally
 # in pairs. Preserve short continuations and all letter-by-letter reveals.
 res=[]
 for block in gs:
  if not block[0].stem.startswith('nz') and sum(len(ROWS[k][0]) for e in block for k in e.keys)>68 and not any(e.trigger in RHYME for e in block):
   work=[]
   for e in block:
    if work and work[-1].mode==0 and len(ROWS[e.trigger][0])>=19 and sum(len(ROWS[k][0]) for prev in work for k in prev.keys)>10:
     res.append(work);work=[]
    work.append(e)
   if work:res.append(work)
  else:res.append(block)
 return res
# Break only at a verified pair of clause boundaries. All characters, line
# triggers and voice timing remain untouched. This also bounds hover avoidance.
SPLIT_PAIR={
 11793:('みたいだし。','自由使用。'),
 22856:('とか言って。','就行了。'),
 11482:('会計してたの？','结账？'),
 7061:('ホントに困った本で、','让人看得头疼。'),
 12385:('ないんだよー。','没有藏钱的地方啊。'),
 22547:('ってーの！','随便就能赚啦！'),
 22588:('拘束されてる？','你已经被抓住啦？'),
 22541:('ないの！？','进水啦！？'),
 779:('なんだとよ。','商店街的明天啊。'),
 2815:('無駄だった。','都没有用。'),
}
from pauses12 import CUTS
from paired_breaks import MORE_CUTS
if TC:
 from tc_pairs import PAIRS
 SPLIT_PAIR={}
for key,(j,z) in (PAIRS if TC else CUTS|MORE_CUTS).items():
 if key==12582 and not TC:j+=1;z+=1
 js=ROWS[key][0];zs=printed(ROWS[key][2][0])
 assert js[j-1] in '、？！。…!?」』' and zs[z-1] in '，、？！。…!?」』─',(key,j,z)
 SPLIT_PAIR[key]=(js[:j],zs[:z])
def paired_clauses(lines,key):
 sides=[]
 for (L,units),target in zip(lines,SPLIT_PAIR[key]):
  cum=''
  for j,u in enumerate(units):
   if u.key!=key:continue
   cum+=u.t if L=='J' else printed(u.t)
   if cum.translate(str.maketrans('「」『』','“”“”')).endswith(target.translate(str.maketrans('「」『』','“”“”'))):break
  else:raise ValueError((key,L,target,cum))
  assert j+1<len(units),(key,L,target,cum)
  sides.append([(L,units[:j+1]),(L,units[j+1:])])
 return [elem for pair in zip(*sides)for elem in pair]
def group_units(gr,chinese=False):
 lines=[]
 for L in (['Z'] if chinese else ['J','Z']):
  acc=[]
  for ev in gr:
   for idx,k in enumerate(ev.keys):
    if L=='Z' and k in SINGLE and not chinese:continue
    if idx and '\n' in ev.ref and ev.trigger!=5464 and (not ev.stem.startswith('nz') or (ev.trigger in (20165,20309,20323,20325) and ev.stem!='nzreview')) and acc and any(it.t.strip() for it in acc):
     lines.append((L,acc));acc=[]
    if idx and k in (11485,11545,20723,20892):
     acc.append(Unit(ev.trigger,k,L,-1,0,EXTERNAL['[ageage]' if k==11545 else '[heart]']))
    us=list_units(k,L,ev.trigger)
    if chinese and k==3023 and not TC:
     # The next shared English line begins with the ellipsis.
     us=us[:1]
    if k==5465 and acc and not us[0].t.strip():us.pop(0)
    if ev.stem.startswith('nz') or ev.trigger in RIPPLE:
     while us and not us[0].t.strip():us.pop(0)
     while us and not us[-1].t.strip():us.pop()
    acc.extend(us)
  if acc:lines.append((L,acc))
 # A single text event can contain several matched lines, even in the middle
 # of a sentence. Preserve the events and alternate the corresponding lines.
 if len(lines)>=4 and len(lines)%2==0 and not gr[0].stem.startswith('nz'):
  n=len(lines)//2
  before,after=lines[:n],lines[n:]
  if all(a[0]=='J' and b[0]=='Z' and {u.key for u in a[1]}=={u.key for u in b[1]} for a,b in zip(before,after)):
   if gr[0].trigger==4923 and not TC:
    # The Chinese clauses are distributed differently between the four Latin
    # lines. Change the soft breaks only, matching the original Japanese glosses.
    chars=[u for L,us in after for u in us if u.t.strip()]
    cut=[];idx=0
    for target in ('我们全都罪孽深重，','我们都是罪人。','赠予你污泥般的死亡。'):
     visible=''.join(printed(u.t)for u in chars)
     idx=visible.index(target,idx)+len(target);cut.append(idx)
    assert len(visible)==len(chars)
    after=[('Z',chars[a:b])for a,b in zip([0]+cut,cut+[len(chars)])]
   lines=[side for pair in zip(before,after) for side in pair]
 if not gr[0].stem.startswith('nz') and len(lines)%2==0:
  # Process the pairs inside an authored multi-line speech independently.
  # Voice cues stay attached to the same owner throughout the operation.
  new=[]
  for jj in range(0,len(lines),2):
   a1,b1=lines[jj:jj+2]
   candidates={u.key for u in a1[1]} & {u.key for u in b1[1]} & SPLIT_PAIR.keys()
   if candidates and a1[0]=='J' and b1[0]=='Z':
    assert len(candidates)==1,candidates
    key=next(iter(candidates))
    clauses=paired_clauses((a1,b1),key)
    if key==5255:
     # The last two glosses form the fifth clause of this chant.
     for lang,units in clauses[-2:]:
      pos=49 if lang=='J' else ROWS[key][2][0].index('痛苦') if TC else 37
      cut=next(i for i,u in enumerate(units) if u.a==pos)
      assert units[cut].first()==('苦' if lang=='J' else '痛')
      new.append((lang,units[cut:]))
      del units[cut:]
     new[-2:]=clauses+new[-2:]
    else:new.extend(clauses)
   else:new.extend((a1,b1))
  lines=new
 if gr[0].trigger in CENTERED and not gr[0].stem.startswith('nz'):
  for L,us in lines:
   while us and not us[0].t.strip():us.pop(0)
   while us and not us[-1].t.strip():us.pop()
 return [(L,u) for L,u in lines if any(t.t.strip() for t in u)]
# Single lines set as titles, refrains, invocations or isolated voices in the script.
# Intentional stage left / right replies and stepped indentation are left intact.
CENTERED=LATIN_LINES|RIPPLE|{41,72,1407,1408,1409,1434,1435,1468,1469,3924,4296,4927,5274,6201,8565,13788,14946,14947,14948,14949,14956,17112,17115,18514,19630,19631,22099,23637,23932}
def prepare(lines,S,W,small=False,bubble=False,narrow=False,density=0,chinese=False):

 jp=S;zh=S if chinese else round(S*.865)
 # The two fonts have different ink heights. Set leading separately for
 # continuation, translation and the start of a new paired clause.
 body=not (small or bubble or narrow)
 continuation=round(zh*(.225,.155,.11)[density]) if body else 0
 if chinese:continuation=round(S*(.33,.27,.2)[density]) if body else round(S*.1)
 paired=max(7,round(S*(.27,.23,.19)[density]))
 laid=[];h=0;line_index=dict(J=0,Z=0)
 for L,units in lines:
  s=jp if L=='J' else zh
  if L=='J' and laid and laid[-1][0]=='Z' and not units[0].key==23949:h+=round(S*((.36,.31,.26)[density] if body else .21))
  if L=='J' and laid and laid[-1][0]=='J' and not (small or bubble or narrow):h+=8
  # Keep a real lane for the underline, even if the next line has a reading.
  # Use the full lane in normal pages and respect the original smaller UI viewports.
  if L=='Z' and laid and laid[-1][0]=='J':
   h+=(0 if small else 5) if narrow else (1 if small else 3 if bubble else (max(12,paired) if units[0].owner in RIPPLE else paired))
  if L=='Z' and laid and laid[-1][0]=='Z':h+=continuation
  line_index[L]+=1
  center=units[0].owner in CENTERED and not small and not bubble
  column=1378 if center else W-10 if bubble and not small else (W-20 if small and narrow else W)
  # Long date reading overhangs the first glyph. Reserve the same left
  # margin for the history translation, including its half-width numbers.
  if small and units[0].owner==20123:column-=32
  for j,row in enumerate(wrap(units,s,column,small)):
   if j and L=='Z':h+=continuation
   if j and L=='J' and not (small or bubble or narrow):h+=5 if S<=38 else 8

   leading=max((d[3] for u,d in row),default=0)
   if L=='J' and not leading:leading=round(S*.13)
   extra=2 if L=='Z' else 1
   laid.append((L,s,row,leading,h+leading+extra,line_index[L],j,column))
   h+=s+leading+extra+1
 return h,laid
def dot(v):return '・'==v
def measure_page(pg,small=False,chinese=False):
 gs=groups(pg);parts=[group_units(g,chinese) for g in gs]
 blank=[gr[0].gap for gr in gs]
 if not gs:return [],0,0
 W=1440;H=888
 sizes=[52,50,48,46,44,42,40,38,36,34,32,30,28,26,24]
 bubble=pg[0].stem.startswith('nz')
 if small:
  W=1500;H=184
  sizes=[44,40,38,36,32,30,28,26,24,22,20,18,16,14,12]
  if 24015<=pg[0].trigger<24121:H=77;sizes=[40,38,36,34,32,30,28] if chinese else [30,29,28]
 elif pg[0].stem=='wik_select_z':
  H=206;sizes=[40,38,37,36,35,34]
 elif pg[0].stem in ('wik_select_i','wik_select_j'):
  H=86;sizes=[32]
 elif bubble:
  nline=getattr(pg[0],'nline',min(3,sum(len(e.keys)for e in pg)))
  W=1110 if getattr(pg[0],'bubble',0) in {16,17,18,19,20,21,22,23,24,25,26,27,28,29} else 777
  H=[96,96,174,247][min(nline,3)]
  sizes=[42,40,38,36,34,32,30,28,26,24,22,20,18,16,14,12]
 if small or bubble:blank=[0]*len(gs)
 for size in sizes:
  narrow=(small and 24015<=pg[0].trigger<24121) or (not small and pg[0].stem.startswith('wik_select_'))
  # Reclaim spare vertical leading on a dense page before shrinking its
  # type. Never reduce the clearance reserved for the lookup underline.
  for density in range(1 if small or bubble or narrow else 3):
   trials=[prepare(part,size,W,small,bubble,narrow,density,chinese) for part in parts]
   ht=sum(t[0] for t in trials)
   minspace=2 if bubble or small else (10 if size>=40 else 4)
   if not (small or bubble or narrow):minspace=max(minspace,round(size*(.32,.26,.22)[density]))
   free=H-ht-(len(parts)-1)*minspace
   if free>=0:break
  if free>=0:break
 if free<0:raise RuntimeError(('unfit',size,free,pg))
 y=(0 if small else (max(0,(H-ht)//2) if bubble else 7))
 if chinese and not (small or bubble or narrow):
  # Leave room for a natural first baseline after removing the Japanese tier.
  head=min(free,30)
  free-=head;y+=head
 gap=min(free/max(len(parts)-1,1),10 if chinese else 17)
 free-=gap*(len(parts)-1)
 extras=min(55,free/max(1,sum(blank)))
 y+=min(165,extras*blank[0])
 if pg[0].keys[0]==0 and not small:y=183
 if pg[0].stem in ('wik_select_i','wik_select_j') and not small:y=0
 if not small and any(e.trigger in RIPPLE for e in pg):y=216
 result=[]
 for i,((height,rows),g0) in enumerate(zip(trials,gs)):
  if i:y+=gap+min(extras*blank[i],65)+minspace
  for L,s,row,leading,dy,num,j,column in rows:
   total=sum(d[0] for u,d in row)
   fx=min(1.,column/max(1,total))
   result.append((L,s,row,round(y+dy),fx,(i,num),j))
  y+=height
 return result,size,round(y)
@dataclass
class Record:
 owner:int
 page:int
 items:list=field(default_factory=list)
 hits:list=field(default_factory=list)
 cursor:tuple=(0,0)
 stmt:int=0
 bands:dict=field(default_factory=dict)
 bases:dict=field(default_factory=dict)
def closing_kern(before,after,s):
 # Both fonts give the full stop and the closing corner bracket an entire ideograph
 # of advance. Tighten only the empty bearing between consecutive closing marks.
 # Do not scale the glyphs themselves or move glosses to another base.
 if not before or before.rd or after.rd or before.lang!=after.lang:return 0
 if before.last() in '「『“【' and after.first() in '「『“【':return round(s*.345)
 if after.first() not in '」』”】':return 0
 x=before.last()
 if x in '。、，」』”】':return round(s*.365)
 if before.lang=='Z' and x in '！？':return round(s*.29)
 if x=='！':return round(s*.21)
 return 0
@lru_cache(None)
def ink(face,c,w,h):
 # The solid mask drives optical alignment. Ignore the outline and Lanczos halo.
 img=glyph(face,c)[0].resize((w,h),Image.Resampling.LANCZOS)
 return img.point([0]*40+[255]*216).getbbox() or img.getbbox()

BOARD={4621,4622,4623,4628,4629}
def line_row(L,s,row,y,fx,board=False):
 # Compose everything on a local baseline first. Move base, ruby, lookup areas
 # and the cursor together, including rows continued across script commands.
 x0=0.;bodies=[];placements=[];marks=[];cursors=[];minratio=1
 for i,(u,d) in enumerate(row):
  if i:x0-=closing_kern(row[i-1][0],u,s)*fx
  if board:
   # Shared columns for the two successive signboards. Match the numeral
   # positions even when a row intentionally leaves the number blank.
   em=52
   if u.first() in '『【' or (TC and u.first()=='「'):x0=em-s
   if u.first()=='今':x0=em
   if u.first()=='：':x0=em*8.5+(11 if L=='Z' else 0)
   if u.first() in '１２３':x0=em*11.5+(em-s)*.5
   if u.first() in '人件' and u.a>=17:x0=em*11.5+48+(em-s)*.5
  ww,bw,rw,rs=d;x1=x0+ww*fx
  for raw,real,size0,style,ypos in [(u.t,bw,s,(0 if L=='J' else 3),y),(u.rd,rw,rs,((1 if u.style==0 else 2) if L=='J' else 4),y-rs)]:
   if not raw:continue
   scale=min(fx,(ww*fx)/max(real,1))
   minratio=min(minratio,scale)
   pos=x0+((ww*fx)-real*scale)*.5
   for c in raw:
    face,letter=u.face(c,style in (1,2,4))
    w=width(face,letter,size0)*scale
    xx=round(pos+(w-size0*scale)/2)
    pos+=w
    if c.isspace():continue
    neww=max(2,round(size0*scale))
    item=(face,letter,xx,ypos,neww,size0,style)
    placements.append((u,item))
    if style in (0,3):bodies.append(item)
  if L=='J':marks.append((u,x0,x1))
  if u.t.strip():cursors.append((u.owner,round(x1+15),round(y+s/2)))
  x0=x1
 if not bodies:return None
 def bounds(cell):
  f,c,x,py,w,h,style=cell
  l,t,r,b=ink(f,c,w,h)
  return x+l,x+r
 # Half-width italic letters and closing punctuation can overhang a cell.
 left=min(bounds(v)[0]for v in bodies[:3]);right=max(bounds(v)[1]for v in bodies[-3:])
 first=min(min(v[2]for u,v in placements),min((round(x) for u,x,r in marks if u.t.strip()),default=9999))
 last=max(max(v[2]+v[4]for u,v in placements),max((round(r)for u,x,r in marks if u.t.strip()),default=0))
 return (left,right,first,last,placements,marks,cursors,minratio)

from studied import refine
def lookups(k):
 src,spans,zh,cards=ROWS[k]
 lookup={}
 for l,h,w,rd,part,df,level,tone in cards:
  if (l,h) not in lookup or df:lookup[l,h]=(w,rd,part,df,level,tone)
 for l,h,rd,kind in spans:
  if (l,h) in lookup:
   w,y,part,df,level,tone=lookup[l,h]
   if rd=='・':continue
   if y!=rd:
    if not kind and y and '（原作）' in y:continue
    lookup[l,h]=(w,rd,part,df,'原作' if not kind else level,'')
  elif (not kind or not any(a0<=l and h<=a1 for a0,a1 in lookup)) and rd!='・':lookup[l,h]=(src[l:h],rd,'','','原作' if kind==0 else '补注','')
 extend_stems(k,src,spans,lookup)
 build_compounds(src,spans,lookup)
 loanwords.enrich(k,src,lookup)
 loanwords.phrase_cards.add(k,src,errata_ja.display(k,spans),lookup,ROWS)
 refine(k,src,lookup)
 return lookup
def page_records(pg,idx,small=False,report=None,chinese=False):
 layout,size,height=measure_page(pg,small,chinese)
 recs={ev.trigger:Record(ev.trigger,idx,stmt=int(ev.stem.startswith('nz'))) for ev in pg if ev.trigger>=0}
 bubble=not small and pg[0].stem.startswith('nz')
 choice=small and 24015<=pg[0].trigger<24121
 limit= (1130 if getattr(pg[0],'bubble',0) in set(range(16,30)) else 797) if bubble else (1519 if choice else 1534)
 loc={};minratio=1;staged=[];anchors={};bands={}
 for L,s,row,y,fx,pair,wrap_index in layout:
  board=not small and row[0][0].owner in BOARD
  info=line_row(L,s,row,y,fx,board)
  if not info:continue
  left,right,first,last,placements,marks,cursors,ratio=info
  minratio=min(minratio,ratio)
  owner=row[0][0].owner
  axis=750 if choice else limit*.5 if bubble else 709 if not small and owner in CENTERED else None
  # A translated first line shares the Japanese indent, even when the glyphs
  # are narrower or the two scripts placed different numbers of spaces there.
  # A common feasible interval also handles long overhanging furigana.
  if axis is None:
   anchor=(pair,wrap_index)
   if anchor not in anchors:
    # Normalize optical edges within a page as well as between languages.
    # Keep authored hanging openers and larger theatrical indents.
    blank_units=0
    for unit,dim0 in row:
     if unit.t.strip():break
     blank_units+=1
    base=30+round(size*.922)*blank_units
    if unit.first() in PLEFT:base+=round(size*.54)
    if blank_units>=2:base=25+left
    anchors[anchor]=[0 if small else base,left-first,limit-last+left]
   a=anchors[anchor]
   a[1]=max(a[1],left-first);a[2]=min(a[2],limit-last+left)
  bands.setdefault(pair,len(bands)+1)
  staged.append((info,pair,wrap_index,axis,L,s,y,owner))
 for info,pair,j,axis,L,s,y,owner in staged:
  left,right,first,last,placements,marks,cursors,ratio=info
  if axis is None:
   pref,lo,hi=anchors[pair,j]
   if lo>hi:raise RuntimeError(('no common margin',owner,lo,hi))
   move=min(hi,max(pref,lo))-left
  else:move=round(axis-(left+right)/2)
  if not small and owner in BOARD:move=345
  if move+first<0 or move+last>limit:
   if move+first < -6 or move+last>limit+6:raise RuntimeError(('bad margin',owner,L,move,first,last,limit,axis))
   move=max(-first,min(limit-last,move))
  if report is not None:
   report.append([idx,pair[0],pair[1],j,L,owner,axis,left+move,right+move,y,s,bands[pair]])
  previous=None
  for u,item in placements:
   if u is not previous:previous=u;parents=[]
   face,letter,x,top,w,h,sty=item
   fx=0 if small else int(u.key in RED) | (2 if u.key in RIPPLE else 0)
   r=recs[u.owner];r.bands[top]=bands[pair]
   if not small:
    if sty in (0,3):parents.append((2*x+w,len(r.items)))
    else:
     # A wide reading can overhang the next word. Link an annotation only
     # to a printed base within its own source unit, before glyph cropping.
     assert parents,(u,letter)
     r.bases[len(r.items)]=min(parents,key=lambda p:abs(p[0]-(2*x+w)))[1]
   r.items.append((face,letter,x+move,top,w,h,sty,fx))
  for u,x0,x1 in marks:
   # A ruby cell may contain several independent words. Locate each base
   # letter using its original advance. The outer edges keep the ruby margin.
   if u.b-u.a==len(u.t) and len(u.t)>1 and not small:
    space=x1-x0;ww,bw,_,_=dim(u,s)
    scale=space/max(ww,bw,1);p=x0+(space-bw*scale)/2
    for j,c in enumerate(u.t):
     q=p+width(*u.face(c),s)*scale
     lo=x0 if not j else p;hi=x1 if j+1==len(u.t) else q
     loc[u.key,u.a+j]=(lo+move,hi+move,y,s,u)
     p=q
   else:
    for off in range(u.a,u.b):loc[u.key,off]=(x0+move,x1+move,y,s,u)
  for o,x,cy in cursors:recs[o].cursor=(x+move,cy)
 if small:return recs,size,height,minratio
 if pg[0].stem.startswith('nz'):
  for r in recs.values():r.stmt=1130 if getattr(pg[0],'bubble',0) in set(range(16,30)) else 797
 if chinese:return recs,size,height,minratio
 for e in pg:
  if e.trigger<0:continue
  r=recs[e.trigger]
  for k in e.keys:
   lookup=lookups(k)
   for (l,h),info in lookup.items():
    w,rd,part,df,level,tone=info
    if not rd and not df:continue
    if part=='原作注音':part=''
    areas={}
    for t in range(l,h):
     if (k,t) not in loc:continue
     x,x1,y,s,u=loc[k,t]
     if y not in areas:areas[y]=[round(x),round(x1),s]
     areas[y][1]=round(x1)
    for y,(x,x1,s) in areas.items():
     r.hits.append((x,y,x1,y+s,(w,rd,part,df,level,tone)))
 return recs,size,height,minratio
def run():
 pgs,rep=pages();print('pages',len(pgs),'repeats',rep,flush=True)
 allr={};trig={};sizes=collections.Counter();stats=[];empties=[];outside=[];poor=[]
 report=[];start=time.time()
 for idx,pg in enumerate(pgs):
  recs,size,height,ratio=page_records(pg,idx,report=report)
  for k,record in recs.items():
   if k not in allr:allr[k]=record
   if not record.items:empties.append(k)
   for L,c,x,y,w,h,typ,effect in record.items:
    if not (0<=x and x+w<=1535 and y>=0 and y+h<940):outside.append((k,c,x,y,w,h))
  for e in pg:
   if e.trigger>=0:
    for k in e.keys:trig.setdefault(k,e.trigger)
  sizes[size]+=1
  stats.append((pg[0].keys[0],size,height,len(pg),round(ratio,3),pg[0].stem))
  if ratio<.68:poor.append(stats[-1])
  if idx%1000==0:print(idx,round(time.time()-start,1),flush=True)
 for alt,src in ((4623,4622),(21344,21343)):
  assert ROWS[alt][:3]==ROWS[src][:3]
  rec=allr[src];trig[alt]=alt
  allr[alt]=Record(alt,rec.page,rec.items,rec.hits,rec.cursor,rec.stmt,rec.bands,rec.bases)
 print('sizes',sizes,'owner',len(allr),'keys',len(trig),'height',max(s[2] for s in stats),'outside',outside[:5],len(outside),'empty',empties[:10],'poor',len(poor),poor[:10])
 assert not outside
 print('total glyphs',sum(len(r.items) for r in allr.values()),'hits',sum(len(r.hits) for r in allr.values()))
 Path(PREFIX+'line_edges.tsv').write_text('\n'.join('\t'.join(map(str,z))for z in report),'utf8')
 Path(PREFIX+'layoutstats.tsv').write_text('\n'.join('\t'.join(map(str,s)) for s in stats),'utf8')
 pickle.dump((allr,trig,stats),open(PREFIX+'layout.pkl','wb'),protocol=5)
if __name__=='__main__':run()
