"""Package attribution and licenses as offline, selectable text."""
from pathlib import Path
import zipfile,re
def plain(s):
    s=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'\1\n\2\n',s)
    s=re.sub(r'\[([^\]]+)\]\((?!http)[^)]+\)',r'\1',s)
    s=re.sub(r'^#+ +','',s,flags=re.M)
    s=re.sub(r'^\|[ \-:|]+\|\s*$','',s,flags=re.M)
    s=re.sub(r'^\|\s*(.*?)\s*\|\s*(.*?)\s*\|$',r'\1　\2',s,flags=re.M)
    return re.sub(r'\n{3,}','\n\n',s.replace('**','').replace(chr(96),'').replace('<br>','')).strip()
def pack():
    base=Path('legal')
    pages=[
        ('补丁说明与分享须知','NOTICE.txt'),
        ('制作与资料来源','CREDITS.md'),
        ('日中词典　Tomoshi','Tomoshi-NOTICE.md'),
        ('Tomoshi　数据许可','Tomoshi-LICENSE.md'),
        ('词典来源　JMdict','JMdict-Project.txt'),
        ('EDRDG　使用条款','EDRDG.txt'),
        ('学习分级　JLPT','JLPT-supplement.md'),
        ('Open Anki JLPT　许可','Open-Anki-JLPT.txt'),
        ('词表许可　CC BY-SA 4.0','CC-BY-SA-4.0.txt'),
        ('正文与补字　思源宋体','SourceHanSerifSC-OFL.txt'),
        ('补字字体　Noto Serif SC','NotoSerifSC-OFL.txt'),
        ('词卡繁化　OpenCC','OpenCC-LICENSE.txt'),
    ]
    Path('release').mkdir(exist_ok=True)
    with zipfile.ZipFile('release/notices.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as z:
        for title,src in pages:
            s=(base/src).read_text('utf-8-sig').strip()
            if src=='CREDITS.md':s=plain(s.split('[返回主页]')[0])
            if src=='JLPT-supplement.md':s=plain(s)
            z.writestr(title+'.txt',s.encode('utf8'))
    Path('notice_titles.txt').write_text('\n'.join(name for name,_ in pages),'utf8')
if __name__=='__main__':pack()