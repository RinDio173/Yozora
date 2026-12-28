from base import *
from mt.lenzu import lenzu_decompress
from io import BytesIO
def dec(data):
 return lenzu_decompress(BytesIO(data),len(data)).read()
def unpack(d,src,mask):
 d=Path(d);d.mkdir(exist_ok=True)
 for name,data in hfa(src):
  if not re.match(mask,name) or (d/name).exists():continue
  if data.startswith(b'LenZu'):data=dec(data)
  (d/name).write_bytes(data)
