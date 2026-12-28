"""Join split ruby for hover cards without changing the author's glyph placements."""
import re
from pathlib import Path

SPLIT={}
for line in Path(__file__).with_name('read_as.tsv').read_text('utf8').splitlines()[1:]:
 word,ruby,normal,lang,original,gloss=line.split('\t')
 assert (word,ruby) not in SPLIT and gloss and bool(lang)==bool(original)
 SPLIT[word,ruby]=(normal,lang,original,gloss)

def joined(k,src,auth):
 for index,(a,b,r) in enumerate(auth):
  rd=''
  for i in range(index,min(index+8,len(auth))):
   l,h,key=auth[i]
   if i>index and l!=auth[i-1][1]:break
   rd+=re.sub(r'\s+','',key)
   pair=(src[a:h],rd)
   if pair in SPLIT:yield a,h,pair

# The Latin in these four passages is on the baseline. Some original katakana
# spans stop in the middle of a word (e.g. ani over anima). Extend only the
# hit region, and take the Latin spelling from the user's copy of the game.
LATIN={
 'vivo':'我生活，我活着。','in':'在……中。这里后接表示所处状态或地点的词。',
 'somno':'「somnus」的变格形式。这里指在睡梦中。','solitarie':'独自地，孤独地。',
 'putresco':'我逐渐腐烂、腐朽。','inferis':'地下的世界，冥府。这里与「in」连用。',
 'hic':'这个。这里修饰「dies」，即这一天。','dies':'日子，一天。','meus':'我的。',
 'obitus':'死亡。与「dies」连用，指死去的那一天。','et':'和，并且。','nativus':'与出生有关的。这里指诞生之日。',
 'te':'你。第二人称代词的宾格。','obeam':'「obeo」的虚拟式，可指前去迎接、面对。',
 'mea':'我的。随所修饰的名词改变词尾。','anima':'灵魂，生命，气息。','immortalis':'不死的，不朽的。',
 'autem':'然而，可是。表示转折。','futura':'未来的事物，将来。','necata':'「neco」的被动分词，意为被杀死、被毁掉。',
 'sunt':'「sum」的第三人称复数。这里与前面的分词合用，表示被动。',
 'manes':'亡灵，死者的灵魂。','sum':'我是，我存在。','animam':'「anima」的宾格，意为灵魂。',
 'definire':'界定，给出定义。','ambiguum':'含糊的，难以确定的。','est':'是。动词「sum」的第三人称单数。'
}
# English and Latin readings can comment on the Japanese rather than
# translate it. Give the two layers separate meanings, without normalising
# the author’s spelling or treating the Japanese as the etymon.
OVER={
 4291:[(0,0,'拉丁语','日文为请进、迎入。上方的拉丁语有招呼人来的意思。')],
 4292:[(0,0,'拉丁语','日文写的是如泥一般的死亡。上方的「somnium」是梦。')],
 4293:[(0,0,'拉丁语','日文写的是化为尘埃、轻声低语。拉丁语中的「pulveri」与尘土有关。')],
 4294:[(0,0,'拉丁语','日文写的是挖出心脏。「cor」意为心，心脏。')],
 4296:[(0,0,'拉丁语','日文写的是把死亡赐予对方。上方的拉丁语意为「我审判你」。')],
 4927:[(0,0,'拉丁语','日文写的是把死亡赐予对方。上方的拉丁语意为「我审判你」。')],
 5274:[(0,0,'拉丁语','日文用古风的「死せり」表示已经死去。上方的「salvatio」意为救赎。')],
 5556:[(0,0,'英语','刺，扎。原作借用「zap」来表现突如其来的一击。')]*4,
 14934:[(0,0,'英语','英国童谣中问「谁杀死了知更鸟」的一句。')],
 17164:[(0,0,'英语','日文为全部、一切。上方的「not」表示否定。'),(0,0,'英语','日文为正确地。上方的「sane」指神志清醒、理智。')],
 17171:[(0,0,'英语','日文为秩序，条理。上方的「five」是数字五。'),(0,0,'英语','日文写的是在此崩塌。上方的英语意为超越时间的话语。')]
}

def add(k,src,spans,lookup,rows):
 auth=[(l,h,r.removeprefix('@_').strip())for l,h,r,m in spans if m==0 and r!='・']
 if not auth:return
 def put(l,h,rd,part,gloss,normal=''):
  assert 0<=l<h<=len(src) and gloss and rd
  if normal:rd+='（原作） / '+normal+'（辞書）'
  lookup[l,h]=(src[l:h],rd,part,gloss,'原作','')
 for l,h,pair in joined(k,src,auth):
  normal,lang,original,gloss=SPLIT[pair]
  for a,b in tuple(lookup):
   if l<=a<b<=h and (a,b)!=(l,h) and ('原作' in lookup[a,b][4] or '（原作）' in lookup[a,b][1]):del lookup[a,b]
  put(l,h,pair[1],'',gloss,normal)
 if k in (5150,5151,5210,5211):
  terms=list(re.finditer('[A-Za-z]+',src))
  assert len(terms)==len(auth)
  for m,(l,h,rd)in zip(terms,auth):
   assert m.start()==l and h<=m.end()+1
   lookup.pop((l,h),None)
   put(l,m.end(),rd,'拉丁语',LATIN[m[0].lower()])
 elif k in OVER:
  assert len(OVER[k])==len(auth)
  for (l,h,rd),(left,right,part,gloss) in zip(auth,OVER[k]):
   lookup.pop((l,h),None)
   put(l-left,h+right,rd,part,gloss)
   if k in (4296,4927,5274):
    # Keep the Japanese pronoun on the left and the Latin reading over the
    # verb on the right. Both cards remain reachable on the same short line.
    a,b=l-left,h+right
    mid=src.index('、',a,b)+1
    full=lookup.pop((a,b))
    for p,q in tuple(lookup):
     if mid<=p<q<=b:del lookup[p,q]
    lookup[mid,b]=full
 elif k==5255:
  # The game itself prints the corresponding Latin parts a few lines later.
  a,b,c=[rows[i][0].strip('　“” .,') for i in (5266,5267,5268)]
  originals=[*a.split('. '),b,*c.split('. ')]
  notes=['日文意为不需要智慧。','日文说虔诚成了负担。','日文说互相争夺是我们的本性。',
         '日文说理性都是事后才有的。','日文把大脑说成痛苦的源头。']
  assert len(auth)==7 and len(originals)==5
  for key,(one,two)in enumerate(((0,0),(1,1),(2,3),(4,4),(5,6))):
   l=auth[one][0];h=auth[two][1]
   for first,last,_ in auth[one:two+1]:lookup.pop((first,last),None)
   rd='・'.join(r for _,_,r in auth[one:two+1])
   put(l,h,rd,'拉丁语',originals[key]+'\n'+notes[key])
 elif k in (5266,5267,5268):
  # The Japanese line above this Latin is an independent dramatic reading.
  for l,h,rd in auth:
   lookup.pop((l,h),None)
   while src[l].isspace():l+=1
   note={5266:'上方日文让人抛开正义，暂且放下虔诚。',
         5267:'上方日文把人比作互相吞食的兽。',
         5268:'上方日文说把全部的智慧都倾吐出来。'}[k]
   put(l,h,rd,'拉丁语',note)
