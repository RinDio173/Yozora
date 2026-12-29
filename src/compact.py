from layout import *
def compact():
 r={};sizes=collections.Counter();out=[];n=0
 for pg in pages()[0]:
  for e in pg:
   if e.trigger<0 or e.trigger>=24121 or e.trigger in r:continue
   # The game's review boxes have space for one speech event, independent of page length.
   ev=Ev(e.keys,'nzreview','')
   o,size,h,ratio=page_records([ev],0,True)
   item=o[e.trigger];item.stmt=h
   for L,c,x,y,w,ht,style,effect in item.items:
    if not (0<=x<=x+w<1535 and 0<=y<=y+ht<=184):out.append((e.trigger,L,c,x,y,w,ht))
   r[e.trigger]=item;sizes[size]+=1
   n+=1
   if n%5000==0:print(n)
 for alt,src in ((4623,4622),(21344,21343)):
  rec=r[src];r[alt]=Record(alt,rec.page,rec.items,rec.hits,rec.cursor,rec.stmt)
 print('history',len(r),sizes,len(out),out[:4])
 assert not out
 pickle.dump(r,open(PREFIX+'compact.pkl','wb'),protocol=5)
if __name__=='__main__':compact()
