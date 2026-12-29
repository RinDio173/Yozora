"""Build the offline setup executable from local sources. Run in a new disposable directory."""
from pathlib import Path
import sys,os,subprocess as sp,json,zipfile,io,hashlib,shutil
from base import g,a,r,hfa
from release_data import sha
def require(ok,message):
    if not ok:raise RuntimeError(message)
def verify(p,expected):
    require(p.is_file() and sha(p)==expected.upper(),f'缺少文件或版本不符　{p.name}')
def checked_sources():
    manifest=json.loads(Path('inputs.json').read_text('utf8'))
    for name,digest in manifest['game'].items():verify(g/name,digest)
    for name,digest in manifest['chs'].items():verify(a/name,digest)
    verify(Path('ref/woh_chs_fixed.txt'),manifest['comparison'])
    reader=Path(os.environ['YZ_READER'])
    require(reader.stat().st_size<1024**3,'请选择《魔夜读本》v1.2 的安装器。')
    # Never launch either third-party patch. Only two named members are used.
    with reader.open('rb') as f:
        f.seek(max(0,reader.stat().st_size-2**20));start=f.tell()
        tail=f.read()
        pos=tail.rfind(b'PK\x05\x06')
        require(pos>=0,'未找到《魔夜读本》v1.2 的内嵌资料。')
        end=start+pos+22
        f.seek(0)
        data=io.BytesIO(f.read(end))
    r.mkdir(exist_ok=False)
    with zipfile.ZipFile(data)as z:
        for name,digest in manifest['reader'].items():
            full='mahoyo-yomibito/mahoyo-learning/local/'+name
            info=z.getinfo(full)
            require(0<info.file_size<=13000000,'词典文件大小不符。')
            raw=z.read(info)
            require(hashlib.sha256(raw).hexdigest()==digest.lower(),'读本资料版本不符。请使用 v1.2 完整版。')
            (r/name).write_bytes(raw)
    data.close()
def prepare():
    from unpack import unpack
    from extract import unmx,extract
    unpack('og',g/'data00100.hfa',r'Font\w+\.ccit$')
    unpack('og',g/'data00200.hfa','script_text_(zc|zt|ja)')
    for i in range(5):unpack('chs',g/f'data01{i}00.hfa',r'.+\.chs$')
    extract()
    raw=next(data for name,data in hfa(g/'data00100.hfa') if name=='FONT_GAIJI_00.mzp')
    Path('glyphs/gaiji.bin').write_bytes(unmx(raw))
    from mt.cbg import CompressedBG
    Path('ui').mkdir(exist_ok=True)
    todo={'dialog_win.cbg','mode_help.cbg','sel_win.cbg'}
    for name,data in hfa(g/'data00000.hfa'):
        if name not in todo:continue
        CompressedBG(data).img_write(str(Path('ui')/(name[:-4]+'.png')))
        todo.remove(name)
        if not todo:break
    require(not todo,'游戏界面素材不完整。')
def run(step,*args):
    print('\n  '+step,flush=True)
    sp.run([sys.executable,'-X','utf8','-u',*args],check=True)
def main():
    require(__debug__,'本地构建必须启用数据断言。')
    require(Path.cwd().resolve()==Path(__file__).resolve().parent,'请在临时构建目录内运行。')
    print('  1 / 9　核对 Steam、澄空、读本版本',flush=True)
    checked_sources()
    print('  2 / 9　读取日文、剧本标记和字体',flush=True)
    prepare()
    Path('audit').mkdir(exist_ok=True)
    run('3 / 9　对齐中日文本和注音','readings.py')
    run('4 / 9　核对词形','morph_check.py')
    run('5 / 9　逐页排版','layout.py')
    run('5 / 9　排版 Steam 原版繁中剧本','layout.py','--tc')
    run('6 / 9　生成简繁中文资源差异','make_files.py')
    run('7 / 9　生成词卡和回看字形','comp2.py')
    run('7 / 9　生成繁中词卡和回看字形','comp2.py','--tc')
    run('8 / 9　检查简中','validate.py')
    run('8 / 9　检查繁中','validate.py','--tc')
    run('8 / 9　编译渲染模块','nativebuild.py')
    sp.run([str(Path('build/check_cards.exe').resolve())],check=True)
    run('9 / 9　收录署名和许可','notices.py')
    run('9 / 9　制作安装界面','setup_skin.py')
    run('9 / 9　打包本机资源','release_data.py','delta','pack')
    run('9 / 9　生成安装器','installer.py')
    from installer import TARGET
    print('完成　'+TARGET+'  SHA-256 '+sha(Path('release')/TARGET),flush=True)
if __name__=='__main__':main()
