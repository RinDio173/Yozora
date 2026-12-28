"""Cross-check readings against the locally available tokenizer; never guess from spelling alone."""
from readings import *
from janome.tokenizer import Tokenizer
import collections
def morph():
 res={};rr=pickle.load(open('reading.pkl','rb'));tk=Tokenizer()
 conflicts=collections.defaultdict(list)
 for k,(s,sp,z,d)in enumerate(rr):
  if not k%2000:print(k,flush=True)
  if not s.strip():continue
  p=0;tokens={}
  for tok in tk.tokenize(s):
   i=s.find(tok.surface,p)
   if i<0:break
   p=i+len(tok.surface)
   if tok.reading in ('','*') or not HAN.search(tok.surface):continue
   kana=hira(tok.reading)
   for a,b,rd in aligns(tok.surface,kana,i):
    tokens[a,b]=(rd,i,p,tok.surface,kana,tok.base_form,tok.part_of_speech.split(',')[0],tok.infl_type)
  for a,b,y,t in sp:
   if (a,b) not in tokens:continue
   rd,i,p,inflected,kana,base,pos,conj=tokens[a,b]
   if y!=rd and t:
    conflicts[(s[a:b],y,rd,inflected)].append((k,s[max(0,a-5):b+6]))
   if t==0 and y==rd and inflected!=s[a:b] and base!='*' and base.startswith(s[a:b]) and i==a and KANA.fullmatch(base[b-a:]):
    assert s[i:p]==inflected
    res[k,a,b]=(a,p,inflected,kana,base,rd+base[b-a:],pos,conj)
 pickle.dump(res,open('supplement.pkl','wb'))
 pickle.dump(conflicts,open('conflicts.pkl','wb'))
 with open('morph-compare.tsv','w',encoding='utf8')as fh:
  for u,v in sorted(conflicts.items(),key=lambda t:-len(t[1])):
   print(len(v),*u,' / '.join(str(k)+' '+s for k,s in v[:3]),sep='\t',file=fh)
 print('crosscheck',len(res),len(conflicts),sum(len(v)for v in conflicts.values()))
if __name__=='__main__':morph()
