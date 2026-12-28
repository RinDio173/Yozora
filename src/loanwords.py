"""Per-occurrence lookups. The matching pass never contributes ruby or rewrites dialogue.
The source table includes EDRDG/JMdict-derived data (CC BY-SA 4.0), disambiguated and
supplemented for this game. See CREDITS.md for the versions, authors and licence.
"""
import re
import phrase_cards
from pathlib import Path
from collections import Counter

# Match these game spellings as units. For example, a hiragana べ at
# the start of べーカリー would otherwise invite a spurious カリー lookup.
# These readings are card text only. Body readings are untouched.
MIXED={
 '綿アメ':'わたあめ',
 'ホトケ心':'ほとけごころ',
 'コマ使い':'こまづかい',
 '一セント':'いっせんと',
 'フグ目':'ふぐもく',
 'ビート板':'びーとばん',
 '一センチ':'いっせんち',
 '長テーブル':'ながてーぶる',
 '悪ガキ':'わるがき',
 'ルーン使い':'るーんつかい',
 'ロンドン橋':'ろんどんばし',
 '高校デビュー':'こうこうでびゅー',
 'カニパン':'かにぱん',
 'べーカリー':'べーかりー','アッちゃん':'あっちゃん','シュワちゃん':'しゅわちゃん',
 '雨ガッパ':'あまがっぱ','ハモって':'はもって','ゴト師':'ごとし','ワレ関セズ':'われかんせず',
 '合コン':'ごうこん','サラ金':'さらきん','満タン':'まんたん','カン高く':'かんだかく',
 '身もフタもない':'みもふたもない','ミもフタもない':'みもふたもない','スッ転んで':'すっころんで',
 '護リタマエ':'まもりたまえ','戻ッテイイデショウカ':'もどっていいでしょうか',
 'ヤりましょう':'やりましょう','フられました':'ふられました','始マル':'はじまる','終ワルナンテ':'おわるなんて'
}
RUN=re.compile('|'.join(map(re.escape,sorted(MIXED,key=len,reverse=True)))+r'|[ァ-ヶ][ァ-ヶー・]*')
HIRAGANA=str.maketrans({chr(n):chr(n-96)for n in range(0x30a1,0x30f7)})
DEFAULT={}
SENSE={}
SOURCE={}
NATIVE={'日语写法','汉字写法','日语拟声','日语拟态','日语原形','日语用法','日语简称'}
NAMES={'游戏英译','人名原文','品牌原名'}
def _read():
 rows=Path(__file__).with_name('loanwords.tsv').read_text('utf8').splitlines()
 assert rows[0].split('\t')==['表记','场景','来源','原词或写法','释义']
 for row in rows[1:]:
  w,ids,lang,original,gloss=row.split('\t')
  assert RUN.fullmatch(w) and all(t==t.strip() and t for t in (lang,original,gloss))
  if ids=='*':
   assert w not in DEFAULT
   DEFAULT[w]=gloss
  else:
   for k in map(int,ids.split(',')):
    assert 0<=k<24134 and (k,w)not in SENSE
    SENSE[k,w]=gloss
  assert (w,gloss)not in SOURCE
  SOURCE[w,gloss]=(lang,original)
_read()

# Only split combinations actually read in context. In particular, do not match
# コート inside コートハンガー or ブラウン inside an unrelated longer word.
PARTS={
 'プロイキッシャー・スイーツハーツ':('プロイキッシャー','スイーツハーツ'),
 'パーセントジュース':('パーセント','ジュース'),
 'キロマラソン':('キロ','マラソン'),'バカバイト':('バカ','バイト'),
 'クソヤンキー':('クソ','ヤンキー'),'ドッキリテレビ':('ドッキリ','テレビ'),
 'オマケコーナー':('オマケ','コーナー'),'トンデモプロイ':('トンデモ','プロイ'),
 'ゴムマリ':('ゴム',),'ブタコンビ':('ブタ','コンビ'),
 'クソアパッチ':('クソ','アパッチ'),'スーパーカッコイイ':('スーパー',),
 'ミケランジェロクラス':('ミケランジェロ','クラス'),'キレイサッパリ':('キレイ',),
 'マダガスカルガエル':('マダガスカル',),'デオチトロルッスー':('デオチ','トロル','ッスー'),
 'アリナシ':('アリ','ナシ'),'コマドリ・ザ':('コマドリ',),
 'アナタヨ':('アナタ',), 'コイツマジ':('コイツ','マジ'),
 'クソガキ':('クソ','ガキ')
}
for w in ('プロイッス','コトッス','ワケッス','レベルッスー','グレートスリーッス','カテゴリーッス','ヤツッス'):
 i=w.index('ッス')
 PARTS[w]=(w[:i],w[i:])
for w in ('プロイー','ロビンー','リデルーーーーーーー','バカーーー','クマーーーー'):
 PARTS[w]=(w.rstrip('ー'),)

def matches(k,src):
 for m in RUN.finditer(src):
  run=m[0].rstrip('・')
  if run in DEFAULT:pieces=(run,)
  else:pieces=PARTS.get(run,())
  at=0
  for w in pieces:
   at=run.index(w,at)
   l=m.start()+at;at+=len(w)
   gloss=SENSE.get((k,w),DEFAULT[w])
   yield l,l+len(w),w,gloss

# An author's reading over kanji and a word written in katakana are two
# separate keys. E.g. 旋律 read as コード is chord, whereas a wire is cord.
BORROWED={}
for row in Path(__file__).with_name('borrowed.tsv').read_text('utf8').splitlines()[1:]:
 w,rd,lang,spelling,gloss=row.split('\t')
 assert (w,rd) not in BORROWED and gloss and bool(lang)==bool(spelling)
 BORROWED[w,rd]=(lang,spelling,gloss)
def borrowed(vals):
 w,rd,_,_,level,_=vals
 if '原作' in level or '（原作）' in rd:
  key=(w,rd.removeprefix('@_').split('（原作）',1)[0])
  if key in phrase_cards.SPLIT:return phrase_cards.SPLIT[key][1:]
  return BORROWED.get(key)
def origin(vals):
 info=borrowed(vals)
 if info and info[0]:return info[:2]
 return SOURCE.get((vals[0],vals[3]))

def enrich(k,src,lookup):
 for l,h,w,gloss in matches(k,src):
  lang,raw=SOURCE[w,gloss]
  prev=lookup.get((l,h))
  reading=MIXED.get(w,w.translate(HIRAGANA))
  level=pitch=''
  if prev and prev[0]==w and prev[1].removeprefix('@_')==reading:
   if re.fullmatch('N[1-5]',prev[4]):level=prev[4]
   if prev[4]!='原作':pitch=prev[5]
  part='日语' if lang in NATIVE else '专名' if lang in NAMES else '外来语'
  if lang in ('日语拟声','日语拟态'):part='拟声词' if lang=='日语拟声' else '拟态词'
  if lang in ('和制英语','构词','英语词素'):part='和制英语' if lang=='和制英语' else '复合词'
  if w=='ルー・ガルー':level='原作'
  # Drop partial dictionary guesses only inside the confirmed word. Other
  # readings and larger compounds retain their full original hit rectangles.
  for a,b in tuple(lookup):
   if l<=a<b<=h and (a,b)!=(l,h) and ('原作' not in lookup[a,b][4] or w=='ワレ関セズ'):del lookup[a,b]
  lookup[l,h]=(w,reading,part,gloss,level,pitch)

def audit(rows):
 found=Counter();by_lang=Counter();keys=set()
 for k,(src,*_)in enumerate(rows):
  for l,h,w,gloss in matches(k,src):
   assert src[l:h]==w
   found[w,gloss]+=1
   by_lang[SOURCE[w,gloss][0]]+=1
   keys.add((k,w))
 assert SENSE.keys()<=keys and found.keys()==SOURCE.keys(),(SENSE.keys()-keys,SOURCE.keys()-found.keys())
 return {'headwords':len(DEFAULT),'senses':len(SOURCE),'occurrences':sum(found.values()),
         'common_or_japanese':sum(by_lang[k] for k in NATIVE),'game_spellings':by_lang['游戏英译'],
         'by_label':dict(sorted(by_lang.items()))}
