from story import *
from PIL import Image
def unmx(v):
 h=v.index(b'MZX0');n=struct.unpack_from('<I',v,h+4)[0]
 p=h+8;a=bytearray();r=bytearray(128);idx=0;left=0
 while len(a)<n:
  if left<=0:left=4096
  k=v[p];p+=1;t=k&3;k=(k>>2)+1
  if t==0:a+=((a[-2:]) if left!=4096 else b'\0\0')*k
  elif t==1:
   d=2*(v[p]+1);p+=1
   if d>=k*2:a+=a[len(a)-d:len(a)-d+2*k]
   else:a+=(a[-d:]*(k*2//d+1))[:k*2]
  elif t==2:
   a+=r[2*k-2:2*k];k=1
  else:
   chunk=v[p:p+2*k];p+=2*k
   a+=chunk;s=min(128-idx,k*2);r[idx:idx+s]=chunk[:s];r[:k*2-s]=chunk[s:];idx=(idx+k*2)%128
  left-=k
 assert len(a)==n==1048576
 return bytes(a)
def extract():
 dst=Path('glyphs');dst.mkdir(exist_ok=True)
 for name,v in hfa(g/'data00100.hfa'):
  if not name.startswith('FONT_ja_'):continue
  f=dst/name.replace('.mzp','.bin')
  if not f.exists():f.write_bytes(unmx(v))
def alpha(v):
 assert min(v)>=204,min(v)
 return Image.frombytes('L',(1024,1024),v).point(lambda x:max(x-204,0)*5)
