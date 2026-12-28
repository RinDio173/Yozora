from base import *
from story import text,ccit
def pack(raw):
 if isinstance(raw,str):raw=raw.encode('utf8')
 # Fixed-size, byte aligned literal blocks with 128 equal weights
 crc=0;factors=(233,277,311,433)
 for i,x in enumerate(raw):crc=((crc+x)*factors[i&3])&0xffffffffffffffff
 head=b"LenZuCompressor\0"+b"1\0\0\0"+b"0\0\0\0"+bytes(8)
 blocks=bytearray()
 for i in range(0,len(raw),128):
  v=raw[i:i+128]
  blocks.append(128-len(v));blocks.extend(v)
 return head+struct.pack('<IIII',len(raw),crc>>32,crc&0xffffffff,len(raw))+bytes([6,7,7,14,7,2,128])+struct.pack('<128I',*([1]*128))+blocks
def writehfa(f,data):
 off=0
 with open(f,'wb') as fp:
  fp.write(struct.pack('<12sI',b'HUNEXGGEFA10',len(data)))
  for name,v in data.items():
   fp.write(struct.pack('<96sII24x',name.encode(),off,len(v)))
   off+=len(v)
  for v in data.values():fp.write(v)
def mkcc(codes,coords=None):
 body=struct.pack('<II',len(codes),8)+b''.join(struct.pack('<II',int.from_bytes(c.encode('utf8'),'big'),i) for i,c in enumerate(codes))
 if coords:
  assert len(coords)==len(codes)
  body+=struct.pack('<II',len(coords),20)+b''.join(struct.pack('<IIIII',*r) for r in coords)
 else:body+=bytes(4)
 return body
def make_text(lines,target,lang='zc'):
 data=dict(hfa(g/'data00200.hfa'))
 data[f'script_text_{lang}.ctd']=pack('\r\n'.join(lines)+'\r\n')
 writehfa(Path(target)/'data00200.hfa',data)
