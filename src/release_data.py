"""Generate byte-copy deltas. Unchanged Steam resources stay on the target computer."""
from base import *
import json,zipfile,shutil,os
D=Path('build')
R=Path('release');R.mkdir(exist_ok=True)
ARCHIVES=['data00100.hfa','data00200.hfa','data02000.hfa']
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest().upper()
def idx(path):
 with path.open('rb') as f:
  magic,n=struct.unpack('<12sI',f.read(16));assert magic==b'HUNEXGGEFA10'
  base=16+n*128;at=0;out={}
  for i in range(n):
   raw=f.read(128)
   nm,off,sz,res=struct.unpack('<96sII24s',raw)
   assert not any(res) and off>=at
   at=off+sz
   name=nm.split(b'\0')[0].decode()
   assert name not in out
   out[name]=(off+base,sz)
  assert at+base==path.stat().st_size
  return out
def one(path,pos):
 with path.open('rb') as f:f.seek(pos[0]);return f.read(pos[1])
def mz(v):
 assert v[:6]==b'mrgd00'
 n=struct.unpack_from('<H',v,6)[0]
 assert n in (81,101)
 base=8+8*n
 offsets=[]
 assert struct.unpack_from('<8H',v,base)==(2048,64*(n-1),512,256,4,(n-1)//4,12,273)
 for i in range(n):
  a1,b1,c1,d1=struct.unpack_from('<4H',v,8+8*i)
  off=base+a1*2048+b1
  assert b1<2048 and off+d1<=len(v) and 1<=c1<=32
  if i:assert v[off:off+4]==b'MZX0'
  else:assert off==base and d1==16+n-1
  offsets.append(off)
 return base,offsets+[len(v)]
def chapter(old,new,pos):
 a0,ox=mz(old);b0,nx=mz(new)
 data=bytearray(old[:ox[1]]);body=[]
 data[a0+16+40:a0+16+60]=new[b0+16+40:b0+16+60]
 at=len(data)
 for i in range(1,len(ox)-1):
  z=41<=i<61
  src,off=(new,nx) if z else (old,ox)
  item=src[off[i]:off[i+1]]
  body.append(item if z else (pos+off[i],len(item)))
  struct.pack_into('<HH',data,8+i*8,*divmod(at-a0,2048))
  data[8+i*8+4:16+i*8]=src[8+i*8+4:16+i*8]
  at+=len(item)
 v=bytearray(data)
 for i,chunk in enumerate(body,1):v+=chunk if isinstance(chunk,bytes) else old[ox[i]:ox[i+1]]
 _,z=mz(v)
 for i in range(1,len(ox)-1):
  assert v[z[i]:z[i+1]]==(new[nx[i]:nx[i+1]] if 41<=i<61 else old[ox[i]:ox[i+1]])
 return [bytes(data)]+body
def delta(index):
 nm=ARCHIVES[index];source=g/nm
 src=idx(source);d=bytearray(struct.pack('<12sI',b'HUNEXGGEFA10',len(src)))
 swaps=0;parts=[];cur=0;tc_entry=None
 if index!=2:
  new=idx(D/nm)
  assert list(src)==list(new)
 for name,pos in src.items():
  parts0=[pos]
  if index==2:
   if (a/'chapters'/name).is_file():
    parts0=chapter(one(source,pos),(a/'chapters'/name).read_bytes(),pos[0]);swaps+=1
  else:
   nv=one(D/nm,new[name])
   if one(source,pos)!=nv:
    assert name.startswith(('FONT_zc_','FONT_zt_','Font020','Font030')) or name in ('script_text_zc.ctd','script_text_zt.ctd')
    parts0=[nv];swaps+=1
    if name=='script_text_zt.ctd':tc_entry=nv
  total=sum(len(p) if isinstance(p,bytes) else p[1] for p in parts0)
  d+=struct.pack('<96sII24x',name.encode(),cur,total);cur+=total
  for part in parts0:
   if isinstance(part,tuple) and parts and isinstance(parts[-1],tuple) and sum(parts[-1])==part[0]:
    parts[-1]=(parts[-1][0],parts[-1][1]+part[1])
   else:parts.append(part)
 assert index!=1 or (tc_entry is not None and swaps==2)
 assert swaps>0 and (index!=2 or swaps==4)
 target=R/(nm+'.diff');hashout=hashlib.sha256()
 with target.open('wb') as out,source.open('rb') as orig:
  out.write(b'YDF1')
  for op in [bytes(d)]+parts:
   if index==1 and op is tc_entry:
    # Reserve a command for reconstructing ZT from the verified base archive.
    flags=(D/'tc.flags').read_bytes()
    assert len(flags)==24134 and set(flags)=={0,1,2}
    out.write(struct.pack('<i',-2147483648));out.write(flags)
    hashout.update(op)
   elif isinstance(op,bytes):
    assert len(op)>0
    out.write(struct.pack('<i',len(op)));out.write(op);hashout.update(op)
   else:
    offset,count=op
    if not count:continue
    assert offset+count<=source.stat().st_size
    out.write(struct.pack('<iq',-count,offset))
    orig.seek(offset)
    while count:
     text=orig.read(min(count,1048576));assert text;hashout.update(text);count-=len(text)
  out.write(bytes(4))
 final=hashout.hexdigest().upper()
 if index!=2:assert final==sha(D/nm)
 print(nm,swaps,len(parts),target.stat().st_size,final)
 return [nm,sha(source),final,cur+len(d)]
def deltas():
 info=[delta(i) for i in range(3)]
 (R/'deltas.json').write_text(json.dumps(info),'utf8')
def payload():
 info=json.loads((R/'deltas.json').read_text())
 for f in ('Yozora.bin','Yozora-TC.bin','d3d9.dll'):
  info.append([f,'',sha(D/f),(D/f).stat().st_size])
 from offline import make_recipe
 for key in ('Yozora','Yozora-TC'):make_recipe(D/(key+'.bin'),R/(key+'.recipe'))
 with zipfile.ZipFile(R/'payload.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for name,before,after,size in info:
   f=R/(name+'.diff') if before else D/name
   if name.endswith('.bin'):f=R/(Path(name).stem+'.recipe')
   z.write(f,f.name)
   print('Offline payload',f.name,z.getinfo(f.name).compress_size)
 with (R/'Hashes.cs').open('w',encoding='utf-8-sig') as f:
  print('partial class Patch {',file=f)
  print('internal const string GameHash="'+sha(g/'WoH.exe')+'";',file=f)
  print('internal static readonly Component[] files={',file=f)
  for name,before,after,size in info:print(f'new Component("{name}","{before}","{after}",{size}L),',file=f)
  print('};\n}',file=f)
 print('packed', (R/'payload.zip').stat().st_size)
if __name__=='__main__':
 if not sys.argv[1:] or 'delta' in sys.argv:deltas()
 if 'pack' in sys.argv:payload()
