"""Developer entry point. The public release uses Setup, not this helper."""
import hashlib,zipfile,os,subprocess as sp
from pathlib import Path
root=Path(__file__).resolve().parent
dist=root/'dist'
dist.mkdir(exist_ok=True)
arch=dist/'sources.zip'
with zipfile.ZipFile(arch,'w',compression=zipfile.ZIP_DEFLATED)as z:
 for f in sorted((root/'src').glob('*')):
  if f.suffix.lower()in {'.py','.c','.h','.cs','.json','.tsv'}and f.is_file():
   z.write(f,f.name)
 for f in sorted((root/'docs'/'licenses').glob('*')):
  if f.is_file():z.write(f,'legal/'+f.name)
 z.write(root/'CREDITS.md','legal/CREDITS.md')
compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
dest=dist/'Yozora-Builder-1.1.0-win-x64.exe'
sp.run([str(compiler),'/nologo','/optimize+','/platform:x64','/codepage:65001','/target:exe',
 '/r:System.Windows.Forms.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll',
 '/out:'+str(dest),'/resource:'+str(arch)+',Yozora.sources',str(root/'Bootstrap.cs')],check=True)
print(dest,dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())
