from story import *
import itertools
pattern=re.compile(rb'\$\d{6}')
def entries(f):
 s=Path(f).read_bytes()[48:]
 op=struct.pack('<II',0x7b,0x12345678)
 for m in re.finditer(re.escape(op),s):
  i=m.start()
  cmd=struct.unpack_from('<16I',s,i)
  refs=s[cmd[3]:].split(b'\0',1)[0]
  keys=[int(x[1:]) for x in pattern.findall(refs)]
  yield i,cmd,refs,keys
def scanned():
 for f in sorted(Path('chs').glob('*.chs')):
  s=f.read_bytes()[48:]
  prev=0
  for i,cmd,refs,keys in entries(f):
   yield f.stem,i,cmd,refs,keys,s[prev:i]
   prev=i+60
