import sys,pathlib,struct,re,collections,hashlib,os
from pathlib import Path
g=Path(os.environ['YZ_GAME'])
a=Path(os.environ['YZ_CHS'])
r=Path('reader')
TC='--tc' in sys.argv[1:]
PREFIX='tc-' if TC else ''
CACHE='Yozora-TC.bin' if TC else 'Yozora.bin'
def hfa(file):
 with file.open('rb') as f:
  magic,n=struct.unpack('<12sI',f.read(16))
  assert magic==b'HUNEXGGEFA10' and n<=100000
  data=f.read(n*128)
  for name,off,size in struct.iter_unpack('<96sII24x',data):
   f.seek(off+16+128*n)
   item=name.split(b'\0')[0].decode()
   assert item and item==Path(item).name and item not in ('.','..')
   yield item,f.read(size)
