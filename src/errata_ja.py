"""Apply version-checked reading deltas. Offsets are in decoded source characters."""
import hashlib,json,re
from pathlib import Path
NUMBER=re.compile(r'[０-９0-9]+(?:．[０-９]+)?(?:年|年代|人|件|世紀|万羽|万|羽|時半|時|番|秒|度|分|月|円|日)?')
HAN=re.compile('[一-龯々〆ヶ〇]+')
def signature(s,tags):
 return hashlib.sha256(json.dumps([s,tags],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:24]

def load():
 result={}
 for line in Path(__file__).with_suffix('.tsv').read_text('utf8').splitlines()[1:]:
  k,ver,pairs=line.split('\t')
  assert int(k) not in result and 0<=int(k)<24134
  result[int(k)]=(ver,json.loads(pairs))
 return result
CHANGES=load()
def apply(k,s,tags):
 if k not in CHANGES:return tags
 ver,edits=CHANGES[k]
 assert signature(s,tags)==ver,('Unexpected Japanese source or base spans',k)
 seen=set();out=[]
 for l,h,r in edits:
  assert 0<=l<h<=len(s) and seen.isdisjoint(range(l,h)) and s[l:h].strip(),k
  seen.update(range(l,h))
  if r=='*':
   old=[y for a,b,y,t in tags if t==0 and l<=a<b<=h]
   assert len(old)==1,k
   out.append((l,h,old[0],0))
  else:
   assert (HAN.fullmatch(s[l:h]) or NUMBER.fullmatch(s[l:h])) and re.fullmatch('[ぁ-ゖァ-ヶー]+',r),k
   out.append((l,h,r,6))
 for l,h,r,t in tags:
  if seen.isdisjoint(range(l,h)):out.append((l,h,r,t))
  else:assert seen.issuperset(range(l,h)),k
 out.sort()
 assert [y for a,b,y,t in tags if not t]==[y for a,b,y,t in out if not t],k
 assert all(a[1]<=b[0] for a,b in zip(out,out[1:])),k
 return out
def display(k,spans):
 # Adjacent source tags form a single refrain. Retain both in the database.
 if k==1330:
  x,y=spans[2:4]
  assert x[1]==y[0] and x[2]+y[2]=='いそげやいそげ' and x[3]==y[3]==0
  spans=spans[:2]+[(x[0],y[1],x[2]+y[2],0)]+spans[4:]
 if k in (6308,6309,13882,15504,17171,20311):
  spans=[(a,b,re.sub(r'\s+','',y) if k in (15504,20311) else y.strip(),t) for a,b,y,t in spans]
 return spans
