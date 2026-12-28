"""Use game source spans. Attach only to actual base characters. Never infer a base from a reading."""
from story import *
import errata_ja
import pickle,json,unicodedata as ud
RX=re.compile(r'<([^<>|]*)\|([^<>|]*)>')
HAN=re.compile('[一-龯々〆ヶ〇]')
KANA=re.compile('[ぁ-ゖァ-ヶー]+')
CONV=str.maketrans({chr(i):chr(i-96) for i in range(0x30a1,0x30f7)})
def hira(s):return s.translate(CONV)
def parse(s):
 s=s.replace('@o','').replace('^','')
 out='';parts=[];prev=0
 for m in RX.finditer(s):
  out+=s[prev:m.start()]
  word,read=m.groups()
  parts.append((len(out),len(out)+len(word),re.sub(r'@p[+-]?\d+/','',read)))
  out+=word;prev=m.end()
 out+=s[prev:];return out,parts
def aligns(word,yomi,start):
 """Require one unambiguous reading of every uninterrupted kanji run."""
 yomi=hira(yomi)
 if not HAN.search(word) or not KANA.fullmatch(yomi):return []
 segs=list(re.finditer('[一-龯々〆ヶ〇]+|[^一-龯々〆ヶ〇]+',word))
 if any(not (KANA.fullmatch(v.group()) or HAN.match(v.group())) for v in segs):return []
 results=[]
 def find(i,off,spans):
  if len(results)>1:return
  if i==len(segs):
   if off==len(yomi):results.append(spans)
   return
  x=segs[i];token=hira(x.group())
  if not HAN.match(token):
   if yomi.startswith(token,off):find(i+1,off+len(token),spans)
  else:
   if i+1==len(segs):ends=[len(yomi)]
   else:
    nextk=hira(segs[i+1].group());ends=[e for e in range(off+1,len(yomi)) if yomi.startswith(nextk,e)]
   for e in ends:
    if e>off:find(i+1,e,spans+[(start+x.start(),start+x.end(),yomi[off:e])])
 find(0,0,[])
 return results[0] if len(results)==1 else []
fixed_names={'久遠寺':'くおんじ','草十郎':'そうじゅうろう','静希':'しずき','蒼崎':'あおざき','青子':'あおこ','有珠':'ありす','橙子':'とうこ','鳶丸':'とびまる','木乃美':'きのみ','金鹿':'こじか','芳助':'ほうすけ','槻司':'つきじ','三咲':'みさき'}
def guessed(base,start,stop,read):
 if base[start:stop] in fixed_names:return fixed_names[base[start:stop]]
 w=base[start:stop]
 if w=='私':return 'わたし'
 if w=='貴女':return 'あなた'
 if w=='学園' and base[stop:].startswith('七脅威'):return 'がくえん'
 if w=='四' and base[stop:stop+2]=='時限':return 'よ'
 if w=='七' and base[stop:].startswith('不思議'):return 'なな'
 if w=='君':
  if base[:start].endswith(('静希','木乃美','草十郎','有里','槻司','鳶丸','芳助','久万梨')):return 'くん'
  if base[:start].endswith('母'):return 'ぎみ'
 if w=='邸' and base[:start].endswith('久遠寺'):return 'てい'
 if w=='中腹':return 'ちゅうふく'
 if w=='待' and base[stop:stop+1] in ('つ','ち','た','て','っ','ッ'):return 'ま'
 return read
# Certain original glosses are centered on the middle glyphs of a long expression.
# Keep the author's text, grouping the underlying word so a secondary reading cannot collide.
attach={'気のおも':'空気のおもり','かりは先':'ひかりは先立つ','問も不安も鞄':'疑問も不安も鞄','崎青':'蒼崎青子','後承':'事後承諾','生動':'野生動物','型無線':'小型無線機','己主義':'利己主義者','空要':'架空要素','値変換':'数値変換式','のふる':'胸のふるえ','胸のふる':'胸のふるえ'}
tail={'高':'だか','的':'てき','強':'づよ','付':'づ','分':'ぶん','指':'さ','示':'しめ','声':'ごえ','好':'す','嫌':'きら','目':'め','所':'しょ','惜':'お','地':'ち','色':'いろ','焼':'や','時':'どき','化':'か','思':'おも','至':'いた','鍋':'なべ','万':'まん','飼':'か','犬':'いぬ','金':'かね','類':'るい','落':'お','隠':'かく','場所':'ばしょ','商売':'しょうばい','駅':'えき','南':'みなみ','人形':'にんぎょう','子供':'こども','年':'ねん','心':'ごころ','深':'ぶか','上':'あ','前':'まえ','状':'じょう','恐':'おそ','出':'だ','渋':'しぶ','性':'せい','潰':'つぶ','折':'お'}
def build():
 from quotes import SHOW_CN as TRANS
 from context_ja import checked
 from proofread_ja import corrections
 rows=list(story());orig=text('og/script_text_ja.ctd');chs=TRANS
 assert len(rows)==len(orig)==len(chs)==24134
 cnt=collections.Counter();fail=collections.Counter();miss=collections.Counter();clash=collections.Counter()
 missing=[];allrows=[]
 for k,((ref,z,cards),j,zh) in enumerate(zip(rows,orig,chs)):
  assert ref==j
  src,game=parse(j)
  tags=[];used=set();defs=[]
  def put(start,end,rd,kind):
   if start<0 or end>len(src) or start>=end or not rd.strip() or not src[start:end].strip():return
   if kind!=0:
    if not HAN.search(src[start:end]) or not KANA.fullmatch(rd):return
   if not used.isdisjoint(range(start,end)):return
   cnt[kind]+=1
   used.update(range(start,end));tags.append((start,end,rd,kind))
  for l,h,y in game:
   w=src[l:h];a2=attach.get(w)
   if k==15704 and y=='ぼうず':a2='草十郎'
   if k==17171 and y=='five':a2='秩序'
   if k==5985 and y=='ディレクト':a2='直流数紋'
   if a2:
    off=src.rfind(a2,0,h+len(a2)-1)
    if 0<=off<=l and off+len(a2)>=h and not any(i!=l and off<=i<off+len(a2) for i,_,_ in game):l,h=off,off+len(a2)
   put(l,h,y,0)
  if k==4621:
   l=src.index('２人');put(l,l+2,'ふたり',4)
  if k==10251:
   l=src.index('１日');put(l,l+2,'ついたち',4)
  if 'ヶ所' in src:
   for m in re.finditer('ヶ所',src):put(*m.span(),'かしょ',4)
  reviewed=set()
  for l,h,w,y,part,meaning in corrections(k,src):
   if not used.isdisjoint(range(l,h)) or not reviewed.isdisjoint(range(l,h)):continue
   portions=aligns(w,y,l)
   assert portions and w==src[l:h],(k,w,y)
   for a1,b1,rd in portions:put(a1,b1,rd,5)
   reviewed.update(range(l,h));defs.append((l,h,w,y,part,meaning,'补注',''))
  for l,h,w,y,part,meaning in checked(k,src):
   if used.isdisjoint(range(l,h)):
    assert src[l:h]==w and KANA.fullmatch(y)
    put(l,h,y,5)
    reviewed.update(range(l,h));defs.append((l,h,w,y,part,meaning,'补注',''))
  for l,h,w,y,part,definition,level,tone in sorted(cards,key=lambda v:(v[6]!='原作',v[0],v[1])):
   if w!=src[l:h]:
    matches=[m.start() for m in re.finditer(re.escape(w),src) if abs(m.start()-l)<=5]
    if len(matches)!=1:fail['card']+=1;continue
    l=matches[0];h=l+len(w)
   if level!='原作' and (definition or y) and w and h>l and reviewed.isdisjoint(range(l,h)):
    defs.append((l,h,w,y,part,definition,level,tone))
   if not HAN.search(w) or not y or level=='原作':continue
   for m,n,reading in aligns(w,y,l):put(m,n,guessed(src,m,n,reading),1)
  for n,rd in fixed_names.items():
   for match in re.finditer(n,src):put(match.start(),match.end(),rd,2)
  # Standalone readings next to digits. These suffixes were cross-checked
  # against the reference patch, but require no external script at build time.
  for m in re.finditer(r'(?<=[0-9０-９])(世紀|年|時|月|人|度|羽|日)|(?<=万)羽',src):
   unit=m.group()
   if unit=='日' and k!=16021:continue
   if unit=='人' and k!=4628:continue
   if unit=='月' and k not in (1649,2122,2124,10251):continue
   if unit=='時' and k not in (10251,23278,23279,23280,23281,24067,24068,24069,24070,24071):continue
   put(*m.span(),{'世紀':'せいき','年':'ねん','時':'じ','月':'がつ','人':'にん','度':'ど','羽':'わ','日':'か'}[unit],3)
  remaining=''.join(c if i not in used else ' ' for i,c in enumerate(src))
  for m in re.finditer('[一-龯々〆〇]+',remaining):
   w=m.group();rd=tail.get(w)
   if w=='分' and k==12479:rd='わ'
   if rd:put(*m.span(),rd,4)
  for m in re.finditer('[一-龯々〆〇]+',src):
   if any(i not in used for i in range(m.start(),m.end())):
    miss[m.group()]+=1;missing.append((k,m.start(),m.end(),m.group(),src))
  assert sum(item[3]==0 for item in tags)==len(game)
  allrows.append((src,errata_ja.apply(k,src,sorted(tags)),parse(zh),defs))
 print('sources',cnt,'anomalies',fail,'residual',len(miss),sum(miss.values()),miss.most_common(45),flush=True)
 Path('missing.tsv').write_text('\n'.join('\t'.join(map(str,d)) for d in missing),'utf8')
 Path('different.tsv').write_text('\n'.join('\t'.join([*d,str(n)]) for d,n in clash.most_common()),'utf8')
 pickle.dump(allrows,open('reading.pkl','wb'),protocol=5)
if __name__=='__main__':build()
