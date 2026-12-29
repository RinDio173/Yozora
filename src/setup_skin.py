"""Standalone UI text atlas. Use the same local fonts as the game overlays."""
from ui_cards import *
import json,zipfile
labels=[
 ('WITCH ON THE HOLY NIGHT',16,3,'#a8e0e2'),
 ('魔法使之夜',39,3,'#fcffff'),
 ('日中双语补丁',29,2,'#e9fbfc'),
 ('游戏目录',21,1,'#e8fafa'),
 ('选择目录',19,1,'#fbffff'),
 ('安装澄空版的四张章节标题图',19,0,'#ebf7f7'),
 ('安装补丁',24,2,'#fcffff'),
 ('还原原版',21,1,'#e3f5fa'),
 ('检查文件',21,1,'#e3f5fa'),
 ('阅读模式',18,1,'#e1f3f6'),('注音模式',18,1,'#e1f3f6'),('悬停查词',18,1,'#e1f3f6'),
 ('简中采用澄空译文，繁中沿用 Steam 官方译文。',17,0,'#c6e4e6'),
 ('Steam  ver 1.2       /       Build 27223256       /       Yozora 1.1.0',15,0,'#b8dfe3'),
 ('F8',18,0,'#a0f1f3'),('F9',18,0,'#a0f1f3'),('F10',18,0,'#a0f1f3'),
 ('建议预留 2.5 GB',17,0,'#bce0e4'),('建议预留 850 MB',17,0,'#bce0e4'),
 ('已保留原包备份',17,0,'#bce0e4'),
 ('请选择游戏目录中的 WoH.exe',17,0,'#c7e2e5'),
 ('返回',21,3,'#efffff'),('复制详情',21,1,'#e3f5fa'),
 ('未能完成操作',23,2,'#f4fcff'),
 ('按 Esc 返回安装界面。',17,0,'#c6e4e6'),
 ('制作与致谢　〉',16,0,'#a2f4ef'),
 ('制作与致谢',23,2,'#f4fcff'),
 ('双语版制作',18,1,'#a3dce3'),('林雕',22,3,'#fcffff'),
 ('简中翻译',18,1,'#a3dce3'),('澄空汉化组',20,1,'#efffff'),
 ('Steam 移植',18,1,'#a3dce3'),('KurikoMoe　/　WoH_CHS 2.0.0',18,0,'#efffff'),
 ('字体对齐与章节图',18,1,'#a3dce3'),('sprinox',19,0,'#efffff'),
 ('注音与词典参考',18,1,'#a3dce3'),('cerveth07　/　《魔夜读本》v1.2',18,0,'#efffff'),
 ('双语排版参考',18,1,'#a3dce3'),('魔夜 PC 版字体优化版双语补丁',18,0,'#efffff'),
 ('考虑到简繁中文的常用词和表达习惯不同，繁中剧本沿用 Steam 官方译文。',16,0,'#b8dce0'),
 ('双语版制作　林雕',16,0,'#daeeee'),
 ('简中翻译　澄空汉化组',16,0,'#daeeee'),
 ('外来语参考',18,1,'#a3dce3'),('EDRDG  /  JMdict    ·    CC BY-SA 4.0',18,0,'#efffff'),
 ('资料与许可',21,1,'#e3f5fa'),('上一份',20,1,'#e3f5fa'),('下一份',20,1,'#e3f5fa'),
 ('繁中译文',18,1,'#a3dce3'),('Steam 版官方繁体中文',18,0,'#efffff')]
def glyph_text(t,h,gap,color):
 s=2*h;g=2*gap
 w=size('Z',t,s)+(len(t)-1)*g
 im=Image.new('RGBA',(w+2*s,s+4))
 x=s
 for c in t:
  f,ch,advance=uicell('Z',c,s)
  if not c.isspace():
   mask=(backup(ch) if f=='S' else glyph(f,ch))[0].resize((s,s),Image.Resampling.LANCZOS)
   im.paste(color,(round(x+(advance-s)/2),0,round(x+(advance-s)/2)+s,s),mask)
  x+=advance+g
 box=im.getchannel('A').point([0 if i<=6 else 255 for i in range(256)]).getbbox()
 return im.crop(box)
imgs=[glyph_text(*x) for x in labels]
im=Image.new('RGBA',(max(img.width for img in imgs),sum(img.height+4 for img in imgs)))
y=0;coords=[]
for x in imgs:
 im.paste(x,(0,y));coords.append((0,y,x.width,x.height));y+=x.height+4
im.save('release/words.png')
source='\n'.join(Path(f).read_text('utf-8-sig')for f in ['Setup.cs','Patch.cs','Notices.cs','DocumentView.cs','LocalResources.cs','OfflineCache.cs','notice_titles.txt'])
chars=''.join(chr(i) for i in range(32,127))+''.join(sorted(set(re.findall(r'[\u3000-\u303f一-龥，。…！？（）·％－／]',source+'　「」『』…文件魔法使之夜游戏蒸汽本地目录库程序硬盘中文简体启动运行存储位置资料下载'))))
# Measure every bundled document using the same atlas as the installer.
with zipfile.ZipFile('release/notices.zip') as docs:
 text=''.join(docs.read(f).decode('utf8') for f in docs.namelist())
 chars+=''.join(sorted(c for c in set(text)-set(chars) if ord(c)>=127))
wide=[]
a=Image.new('L',(73*16,73*((len(chars)+15)//16)))
for i,c in enumerate(chars):
 f,ch,advance=uicell('Z',c,73);wide.append(advance)
 if c.isspace():continue
 mask=(backup(ch) if f=='S' else composed(ch) if f=='A' else glyph(f,ch))[0]
 x=i%16*73;y=i//16*73
 a.paste(mask,(x,y))
# A single ink with 256 alpha levels. No quantization of the font masks.
a.putpalette([239,250,250]*256)
a.save('release/label.png',transparency=bytes(range(256)),compress_level=9)
Path('release/Words.cs').write_text('using System.Drawing;\npartial class Setup { internal static readonly Rectangle[] Boxes = { '+','.join('new Rectangle(%d,%d,%d,%d)'%v for v in coords)+' }; internal const string Chars = '+json.dumps(chars,ensure_ascii=False)+';internal static readonly int[] Advance={'+','.join(map(str,wide))+'};}\n','utf-8-sig')
print('UI',im.size,'glyphs',len(chars),len(fallback))
