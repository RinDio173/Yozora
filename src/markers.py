from pack import *
from PIL import Image,ImageDraw
import struct
def mzp_font(orig,raw):
 assert len(raw)==1<<20
 i=orig.index(b'MZX0')
 buf=bytearray(orig[:i])
 payload=b'MZX0'+struct.pack('<I',len(raw))+b''.join(b'\xff'+raw[t:t+128] for t in range(0,len(raw),128))
 struct.pack_into('<HH',buf,20,(len(payload)+2047)//2048,len(payload)&0xffff)
 return bytes(buf)+payload
def fontid(name):
 if name.startswith('FONT_zc_H'):return int(name[-6:-4])+1
 if name.startswith('FONT_zc_font3_'):return int(name[-6:-4])+41
 if re.match('FONT_zc_[0-9]',name):return int(name[-7:-4])+3
def mark(key):
 return ''.join(chr(0x3400+x) for x in [32+key//1024,(key//32)%32,key%32])
