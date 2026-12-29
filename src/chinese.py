"""Build standalone Chinese pages and review rows from the same corrected source."""
from layout import *

def generate():
 body={};history={};report=[];sizes=collections.Counter()
 for idx,pg in enumerate(pages()[0]):
  recs,size,height,ratio=page_records(pg,idx,report=report,chinese=True)
  sizes[size]+=1
  for e in pg:
   k=e.trigger
   if k<0 or k>=24121 or k in body:continue
   body[k]=recs[k]
   ev=Ev(e.keys,'nzreview','')
   compact,_,h,_=page_records([ev],0,True,chinese=True)
   history[k]=compact[k];history[k].stmt=h
   for r in (body[k],history[k]):
    assert r.items and all(t[6] in (3,4) for t in r.items) and not r.hits,(k,r)
    for L,c,x,y,w,ht,style,effect in r.items:
     assert 0<=x<x+w<=1535 and 0<=y<y+ht<=(940 if r is body[k] else 184),(k,c,x,y,w,ht,style)
  if idx%1000==0:print('Chinese pages',idx,flush=True)
 for folder,records in [('chinese',body),('chinese_small',history)]:
  for alt,k in ((4623,4622),(21344,21343)):
   rec=records[k]
   records[alt]=Record(alt,rec.page,rec.items,[],rec.cursor,rec.stmt,rec.bands,rec.bases)
  print(folder,len(records),sum(len(r.items)for r in records.values()),sizes,flush=True)
  pickle.dump(records,open(PREFIX+folder+'.pkl','wb'),protocol=5)
 Path(PREFIX+'chinese_edges.tsv').write_text('\n'.join('\t'.join(map(str,z))for z in report),'utf8')
if __name__=='__main__':generate()
