"""Build the offline x64 installer with the system .NET Framework compiler."""
import os,subprocess as sp,sys
from pathlib import Path
R=Path('release')
TARGET='Yozora-Setup-1.1.0-win-x64.exe'
def build():
    csc=Path(os.environ.get('WINDIR',r'C:\Windows'))/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    if not csc.is_file():raise FileNotFoundError('Missing .NET Framework x64 csc.exe')
    dst=R/TARGET
    args=[str(csc),'/nologo','/optimize+','/platform:x64','/codepage:65001']
    args+=['/r:'+lib+'.dll'for lib in ['System.IO.Compression','System.IO.Compression.FileSystem','System.Windows.Forms','System.Drawing']]
    args+=['/target:winexe']
    args+=['/out:'+str(dst)]
    for f,name in [('ui/dialog_win.png','frame'),('ui/sel_win.png','choice'),('release/words.png','words'),('release/label.png','letters'),('release/payload.zip','payload'),('release/notices.zip','notices')]:
        args+=['/resource:'+str(Path(f))+',Yozora.'+name]
    args+=['Setup.cs','Patch.cs','Notices.cs','DocumentView.cs','LocalResources.cs','OfflineCache.cs',str(R/'Words.cs'),str(R/'Hashes.cs')]
    sp.run(args,check=True)
    print('Built',dst,dst.stat().st_size,flush=True)
    return dst

if __name__=='__main__':build()
