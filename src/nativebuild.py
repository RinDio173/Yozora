import os,subprocess as sp
from pathlib import Path
p=Path('build')
p.mkdir(exist_ok=True)
env=dict(os.environ,ZIG_GLOBAL_CACHE_DIR=str(Path('zig-cache').absolute()),ZIG_LOCAL_CACHE_DIR=str(Path('zig-temp').absolute()))
for lib in (True,False):
 args=[os.environ['YOZORA_ZIG'],'cc','-target','x86_64-windows-gnu','-std=c11','-O2','-fno-ident']
 args+=['-shared','-s','mod.c','-o',str(p/'d3d9.dll')]if lib else ['check_cards.c','-o',str(p/'check_cards.exe')]
 sp.run(args+['-luser32','-lkernel32','-lgdi32'],check=True,env=env)
