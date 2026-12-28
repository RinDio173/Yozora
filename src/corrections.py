"""Traceable, conservative edits to the user's Sumisora source.
The original material stays untouched. All replacements go through the same
remapped glyph table as the rest of the supplied patch."""
from story import *
RAW_CN=text(a/'fonts/remapped.txt')
BASE_CN=text('ref/woh_chs_fixed.txt')
assert hashlib.sha256(Path('ref/woh_chs_fixed.txt').read_bytes()).hexdigest()=='2f2e40ac1d875c4e5b551334be94c2b9e3a51fd89b434fdffe932544308e64f9'
def real_cn_map():
 cs={}
 for u,v in zip(RAW_CN,BASE_CN):
  if len(u)==len(v):
   for x,y in zip(u,v):
    if x in cs:assert cs[x]==y
    cs[x]=y
 assert len(cs)==len(set(cs.values()))==3386
 # The two uses of 攸 in the desktop file are both in the four non-matching lines.
 assert set(''.join(RAW_CN))-cs.keys()=={'攸'}
 cs['攸']='攸'
 assert set(''.join(RAW_CN))<=cs.keys()
 return cs
from serif import extend
REAL=real_cn_map()
extend(REAL)
ENC={v:k for k,v in REAL.items()}
DECODE=str.maketrans(REAL)
def human(t):return t.translate(DECODE)
def encoded(s):
 v=''.join(ENC[c]for c in s)
 assert human(v)==s
 return v
CHS=[human(t)for t in RAW_CN]
FIX={};REASON={}
def replace(k,s,t,why):
 assert k not in FIX and CHS[k].count(s)==1,(k,s,CHS[k])
 FIX[k]=CHS[k].replace(s,t)
 REASON[k]=why
replace(1917,'的名字知道吗','的名字吗','删掉问句里重复的第二个“知道”。原版只问了一次。')
replace(2682,'……就在此时。','……','日文和官方简中都是停顿。这里还在同一段呼喊中，删去夹入的旁白。')
replace(5245,CHS[5245],BASE_CN[5245],'删掉误接在“牵引力”后面的另一段台词。日文到这里结束，另一个场景在 3146。')
replace(5255,CHS[5255],BASE_CN[5255],'本地 2.0.0 这一格只有拉丁文。恢复同源澄空底稿的汉语正文和拉丁文注释，保留原有咏唱。')
replace(11339,'。，','。','句末多出一个逗号。下一句已换人说话。')
replace(13158,'挥了手挥','挥了挥手','纠正颠倒的字序，对应「手を振って」。')
replace(14412,'”','嗯哼。”','原文的「ぽこ」只剩右引号。这里采用官方简中与读本一致的拟声译法，保留上半句停顿。')
replace(19792,'！？……','……咦！？','「アレ！？」只有标点。按前一格接续的台词补出惊疑声，保留停顿。')
replace(21091,CHS[21091],'　'+CHS[21092].strip(),'原版的「と。」是旁白，和下一格对白对调，保留旁白缩进。')
replace(21092,CHS[21092],CHS[21091].strip(),'「おや？　新しい迷子ですか？」是修女的对白，和前一格旁白对调。')
replace(21343,CHS[21343],CHS[21344],'两个不同语言分支的日文都是「芳助と、」。统一成澄空已经写出的完整接续“除了芳助之外，”。')
replace(21345,'老師','老师','同一人物在简中稿中通常作“山城老师”，这里混入繁体“師”。')
replace(23570,'所以也习惯了。','所以也习惯了，便强忍了下来。','补回句末「ぐっと耐えた」的动作，其他部分沿用澄空。')
replace(17463,'你所做的时候只是','你所做的事只是','「おまえがしたコト」是所做的事，原译误多了一个“候”，并非问时间。')
EXTRA_EDITS={
 215:('这样的而坚定','这样的坚定','多余虚词','「その強さ」承接前句的坚定意志，删去夹在定语和中心词之间的「而」。'),
 1698:('那俩全新的','那辆全新的','量词误字','前文的「新車」是山城买的一辆新车。「俩」误作车辆的量词，改为「辆」。'),
 2252:('将前前代的学生开始','将从前前代学生会开始','漏字','「先々代の生徒会から」指从前前代学生会开始。补出「从」和「会」。'),
 5835:('如果扑捉的对象','如果捕捉的对象','形近误字','「捕捉した対象」用「捕捉」表示锁定目标。'),
 7290:('一如既然','一如既往','成语误字','「相変わらず」意为跟平常一样。依本篇其他用例写作「一如既往」。'),
 14447:('后院的桦树','后院水青冈','树名误译','「ブナ」是山毛榉，游戏英文版也作 beech，官方简中作「山毛榉」。正文采用澄空已有字形「水青冈」，常用译名列在词卡中。'),
 7994:('无奈地地','无奈地','重复字','「地」连续出现两次。'),
 8674:('首先先打听','首先打听','重复字','同一处「まずは」写成了「首先先」。保留下文另一次「首先」。'),
 9412:('。”。','。”','重复句号','保留引号内的句号，删去紧贴右引号的第二个句号。'),
 10381:('不可侵犯的又','不可侵犯，又','多余虚词','「神聖不可侵にして冷酷非道」的两项描述并列，删去误入的「的」，在此处停顿。'),
 11025:('滔滔不绝起地','滔滔不绝地','错插一字','「谈论起」之前多出一个「起」。'),
 12972:('好象是在','好像是在','形近误字','此处表示「似乎」。与全篇其余同义用例统一为「好像」。'),
 15911:('真的而是','真的是','多余虚词','「真的而是」中的「而」多余。'),
 17801:('看着着','看着','重复字','「看着」后多出一个「着」，后文的「抱着」保留。'),
 18733:('这样就就','这样就','重复字','开头「これで」对应「这样就」，去掉重复的「就」。'),
 23801:('热烈些的而','热烈些而','多余虚词','「为了……而……」中间多出一个「的」。'),
}
for k in (552,2245,2250,3473,5027):
 EXTRA_EDITS[k]=('別','别','简繁混用','简体译文中混入日文字形「別」，改为澄空字库内已有的「别」。日文保持原样。')
for k,pair in {1911:'魚鱼',3058:'話话',4239:'離离',5249:'橫横',6712:'紋纹',9777:'決决',10451:'沒没',
               10531:'決决',10791:'內内',11063:'著着',12110:'親亲',12111:'親亲',16098:'較较',17470:'遺遗'}.items():
 EXTRA_EDITS[k]=(*pair,'简繁混用',f'此处的「{pair[0]}」在简体句中应作「{pair[1]}」。只替换这一处，日文保持原样。')
EXTRA_EDITS[4980]=('无法凑效','无法奏效','形近误字','这里说干扰无法起作用，固定写法是「奏效」。')
for k,(before,after,label,why)in EXTRA_EDITS.items():replace(k,before,after,why)
TRANS=list(RAW_CN)
for k,v in FIX.items():
 TRANS[k]=encoded(v)
assert {k for k,(x,y)in enumerate(zip(RAW_CN,TRANS))if x!=y}==set(FIX)
if __name__=='__main__':print(len(FIX),sorted(FIX))
