from base import *
from io import BytesIO
def story():
 fh=BytesIO((r/'story.dat').read_bytes())
 def u():return struct.unpack('<I',fh.read(4))[0]
 def s():return fh.read(u()*2).decode('utf16')
 assert fh.read(8)==b'MHJL0002'
 for i in range(u()):
  assert u()==i
  ja,zh=s(),s()
  cards=[(u(),u(),s(),s(),s(),s(),s(),s()) for _ in range(u())]
  yield ja,zh,cards
 assert not fh.read()
def text(path):return Path(path).read_text('utf8').split('\n')[:-1]
def ccit(file):
 v=Path(file).read_bytes();n=struct.unpack_from('<I',v)[0]
 codes={x.to_bytes(4,'big').lstrip(b'\0').decode('utf8'):y for x,y in struct.iter_unpack('<II',v[8:8+n*8])}
 return codes,list(struct.iter_unpack('<IIIII',v[16+n*8:]))
