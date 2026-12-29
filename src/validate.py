"""Offline checks against the decoded Japanese, the local patch, and the binary actually shipped."""
from ui_cards import *
from quotes import *
from make_files import mark
from tc_archive import tc_mark
from layout import ROWS,TC,PREFIX,CACHE
NATIVE=text('og/script_text_zt.ctd')
from release_data import idx,one,sha
from compile_db import F_HEADER,F_ROW,F_ITEM,F_HIT,F_GLYPH
from collections import Counter,defaultdict
import sys,json,hashlib
summary={}
def result(name,val):
 summary[name]=val;print(name,val,flush=True)
def quote_check(lines,tc=False):
 stack=[];nn=Counter()
 for k,line in enumerate(lines):
  if k in (4623,14959):continue
  for c in line:
   if c in '「『':
    if tc:assert c=='「『'[len(stack)%2],(k,line)
    stack.append((k,c));nn[c]+=1
   if c in '」』':
    assert stack and stack[-1][1]=={'」':'「','』':'『'}[c],(k,line,stack[-2:])
    if tc:
     assert k-stack[-1][0]<=16,(k,line)
     if k!=stack[-1][0]:nn['cross_row']+=1
    stack.pop()
   assert c not in '“”‘’"',(k,line)
 assert not stack
 return nn
TC_MARKS='。「」『』'
def check_tc_lines():
 # Compare independently of the quote formatter. Preserve the direction and
 # position of every mark except the three documented dialogue boundaries.
 direction=str.maketrans('“”『』','「」「」')
 visible=[]
 for k,raw in enumerate(NATIVE):
  original,ruby=parse(raw)
  zh,spans=ROWS[k][2]
  if k in (9094,22363):original+='」'
  if k==9321:original=original[:-1]
  assert spans==ruby and zh.translate(direction)==original.translate(direction),k
  if k in LATIN_LINES:
   line=chant_translation(k)
   readings=parse(NATIVE[REPRISE.get(k,k)])[1]
   assert line.strip('　 「」『』…─')==('　' if k==4217 else '').join(t for _,_,t in readings).strip('…─'),k
   assert re.findall('[「」『』]',line)==re.findall('[「」『』]',zh),k
   zh=line
  visible.append(zh)
 assert visible[4622]==visible[4623] and visible[14959].endswith('」')
 result('traditional_brackets',quote_check(visible,True))
 result('traditional_chant_rows',len(LATIN_LINES))
 return visible

def check_tc_cache(db,pgs,glyphmeta,pospixels,positems,npix,nt):
 # Check the actual glyph IDs and masks in all four display banks and cards.
 from PIL import ImageChops
 plan=json.loads((D/CACHE).with_suffix('.tiles.json').read_text('ascii'))
 assert len(plan)==len(glyphmeta)
 marks={}
 for gid,(sheet,slot,w,h,x,y,face,code) in enumerate(plan):
  c=chr(code)
  assert c not in '“”‘’"',(face,c)
  if face!='Z' or c not in TC_MARKS:continue
  marks[gid]=c
  half,num,_=FONTINFO[face,c]
  assert not half and (sheet,slot)==('FONT_zt_%03d.mzp'%(num//98),num%98)
  layers=[im.resize((w,h),Image.Resampling.LANCZOS).point([0,0,0]+list(range(3,256))) for im in glyph(face,c)]
  off,gw,gh=glyphmeta[gid]
  box=ImageChops.lighter(*layers).getbbox()
  assert box==(x,y,x+gw,y+gh)
  assert Image.merge('LA',layers).crop(box).tobytes()==db[pospixels+off:pospixels+off+gw*gh*2],(gid,c)
 assert set(marks.values())==set(TC_MARKS)
 result('traditional_punctuation_masks',len(marks))
 lines=check_tc_lines()
 cues={}
 for page in pgs:
  for e in page:cues.setdefault(e.trigger,e.keys)
 cues[4623]=[4623];cues[21344]=[21344]
 totals=[]
 for sec in range(4):
  total=0
  for k,keys in cues.items():
   if not 0<=k<24121:continue
   first,count,*_=F_ROW.unpack_from(db,F_HEADER.size+(sec*N+k)*F_ROW.size)
   expected=''.join(c for i in keys if sec>=2 or i not in SINGLE for c in lines[i] if c in TC_MARKS)
   start=positems+first*F_ITEM.size
   printed=''.join(marks[gid] for _,_,gid,sty,_ in F_ITEM.iter_unpack(db[start:start+count*F_ITEM.size]) if sty==3 and gid in marks)
   assert printed==expected,(sec,k,keys,printed,expected)
   total+=len(printed)
  totals.append(total)
 result('traditional_bank_marks',totals)
 cards=Counter()
 for i in range(len(NOTES),nt):
  first,count=struct.unpack_from('<IH',db,pospixels+npix+i*16)
  start=positems+first*F_ITEM.size
  cards.update(marks[gid] for _,_,gid,_,_ in F_ITEM.iter_unpack(db[start:start+count*F_ITEM.size]) if gid in marks)
 assert cards['。'] and cards['「']==cards['」']>0 and cards['『']==cards['』']
 result('traditional_card_marks',cards)

def check_ruby():
 from errata_ja import NUMBER,CHANGES
 assert len(ROWS)==len(TRANS)==len(SHOW_CN)==len(SOURCE_JA)==24134
 assert len(FIX)==14+len(EXTRA_EDITS) and len(PUNCT)==14 and set(FIX).isdisjoint(PUNCT)
 assert {i for i,(a0,b0) in enumerate(zip(CHS,TRANS))if a0!=human(b0)}==set(FIX)
 assert REVIEWED_CN=={k for k,(a0,b0) in enumerate(zip(cn_format(),SHOW_CN))if a0!=b0}
 result('zh_second_pass',len(REVIEWED_CN))
 result('zh_changed_ids',sum(x!=y for x,y in zip(SHOW_CN,RAW_CN)))
 result('zh_brackets',quote_check(map(printed,SHOW_CN)))
 result('ja_brackets',quote_check(jp_view(k,v)for k,v in enumerate(SHOW_JA)))
 n=Counter();nonkan=[];special=[]
 for k,(src,sp,(zh,zs),defs) in enumerate(ROWS):
  ref,old=parse(SOURCE_JA[k])
  assert src==ref
  if not TC:assert parse(SHOW_CN[k])==(zh,zs)
  assert [x[2]for x in sp if x[3]==0]==[r[2]for r in old],k
  seen=set()
  for l,h,y,kind in sp:
   assert 0<=l<h<=len(src) and src[l:h].strip() and y.removeprefix('@_').strip(),(k,l,h,y)
   assert seen.isdisjoint(range(l,h)),(k,l,h,y)
   seen.update(range(l,h));n[kind]+=1
   if kind:
    assert (HAN.search(src[l:h]) or (kind==6 and k in CHANGES and NUMBER.fullmatch(src[l:h]))) and KANA.fullmatch(y),(k,src[l:h],y)
    if not re.fullmatch(r'[一-龯々〆ヶ〇]+',src[l:h]):nonkan.append((k,src[l:h],y))
   elif not HAN.search(src[l:h]):special.append((k,src[l:h],y))
  assert all(m.start()in seen for m in re.finditer('[一-龯々〆〇0-9０-９]',src)),k
  assert all(0<=l<h<=len(zh) and zh[l:h].strip()and t.strip()for l,h,t in zs),k
  assert all(src[l:h]==word for l,h,word,*_ in defs),k
 result('ruby_source_counts',dict(n));result('additional_ruby',sum(n.values())-n[0])
 result('special_nonkanji_original',len(special))
 print('added nonhan combinations',len(nonkan),nonkan[:14])
 assert all(a in ('２人','１日','ヶ所') or (i in CHANGES and NUMBER.fullmatch(a)) for i,a,y in nonkan),nonkan[:8]
 assert n[0]==4679
def book_check():
 import mmap
 records,trig,stats=pickle.load(open(PREFIX+'layout.pkl','rb'))
 comp=pickle.load(open(PREFIX+'compact.pkl','rb'))
 pgs,rep=pages();assert len(stats)==len(pgs)
 assert set(comp)=={k for k in records if k<24121}
 assert all(records[k].items==records[i].items and comp[k].items==comp[i].items for k,i in [(4623,4622),(21344,21343)])
 for k in (21344,4623):assert trig[k]==k
 result('script_pages',sum(p[0].stem!='extra'for p in pgs));result('planning_groups',len(stats))
 result('main_events',len(records));result('review_events',len(comp))
 result('max_bottom',max(x[2]for x in stats))
 result('min_normal_size',min(x[1]for x in stats if x[1]and not x[-1].startswith(('nz','wik_select_'))))
 result('max_choice_height',max(v.stmt for k,v in comp.items()if k>=24015))
 result('max_review_height',max(v.stmt for k,v in comp.items()if k<24015))
 result('authored_english',len(RHYME))
 print('same text lines',len(SINGLE),'chant',len(CHANTS),'repeated triggers',rep)
 assert all(t[0] in ('B','I','Z','J') for v in records.values()for t in v.items)
 quads=Counter();evidence=Counter();hits=Counter();nonJP=[];han_zh=[];roman_missed=[];mixed=Counter()
 data=open(Path('build')/CACHE,'rb');db=mmap.mmap(data.fileno(),0,access=mmap.ACCESS_READ)
 sig,sz,nrow,ni,nh,ng,npix,nui,nt,*rest=F_HEADER.unpack_from(db,0)
 assert sig==b'YOZORA05'and sz==len(db) and nrow==N*4 and rest==[640,222,512,56]
 positems=F_HEADER.size+nrow*F_ROW.size
 poshits=positems+F_ITEM.size*ni
 posgly=poshits+F_HIT.size*nh
 pospixels=posgly+F_GLYPH.size*ng
 assert pospixels+npix+nui==sz
 glyphmeta=list(F_GLYPH.iter_unpack(db[posgly:pospixels]))
 for offs,w,h in glyphmeta:
  assert offs+w*h*2<=npix
  assert any(db[pospixels+offs:pospixels+offs+2*w*h:2]),(offs,w,h)
 result('cached_masks',ng)
 if TC:check_tc_cache(db,pgs,glyphmeta,pospixels,positems,npix,nt)
 row_count=0;icon_count=0;tg=0;word_panels={}
 special=defaultdict(Counter)
 for sec,bank in enumerate([records,comp]):
  for k in range(N):
   first,count,hoff,hcount,page,cx,cy,kind,_=F_ROW.unpack_from(db,F_HEADER.size+(sec*N+k)*F_ROW.size)
   if k not in bank or k>=24121:assert count==hcount==0;continue
   r0=bank[k]
   assert len(r0.items)==count>0 and len(r0.hits)==hcount and (cx,cy)==r0.cursor and kind==r0.stmt and r0.page==page,(k,sec)
   if sec:assert not hcount and 0<kind<=(77 if k>=24015 else 184)
   boundx=1520 if sec and k>=24015 else (kind if not sec and kind else 1535)
   boundy=(77 if k>=24015 else 184)if sec else 405 if kind else 940
   distinct=defaultdict(set)
   for index,(face,ch,x,y,w,h,sty,fx) in enumerate(r0.items):
    dx,dy,gid,style,eff=F_ITEM.unpack_from(db,positems+(first+index)*F_ITEM.size)
    off,gw,gh=glyphmeta[gid]
    assert x<=dx<dx+gw<=x+w and y<=dy<dy+gh<=y+h and sty==style and eff==fx,(k,face,ch,x,y,w,h,dx,dy,gw,gh)
    assert dx>=0 and dy>=0 and dx+gw<=boundx and dy+gh<=boundy,(k,sec,face,ch,dx,dy,gw,gh,boundx,boundy)
    real=actual(face,ch);quads[face]+=1
    if sty<=2 and face not in 'JIB':nonJP.append((k,ch,face))
    if sty in (3,4) and HAN.search(real) and face!='Z':han_zh.append((k,ch,face))
    if isroman(real):
     evidence['roman']+=1
     if face not in 'JIB':roman_missed.append((k,ch,real,face))
    if sty==3 and HAN.search(real):evidence['hanZ']+=1
    if sty==0 and HAN.search(real):evidence['hanJ']+=1
    if sty in (0,3) and (HAN.search(real)or KANA.fullmatch(real)):
     distinct[sty,y].add(face)
    if sty==0 and ch in GID:icon_count+=1
    if sty==0 and k in (17079,17080,17088,17089):special[k][face]+=1
   for (t,y),faces in distinct.items():
    if len(faces)>1:mixed[t,tuple(sorted(faces))]+=1
   if not sec:
    hits.update(x[-1]for x in r0.hits)
    for j,(x,y,xe,ye,vals)in enumerate(r0.hits):
     a1,b1,c1,d1,ix=F_HIT.unpack_from(db,poshits+(hoff+j)*F_HIT.size)
     assert (a1,b1,c1,d1)==(x,y,xe,ye)and 0<=x<xe<=1535 and 0<=y<ye<=940 and 8<=ix<nt,(k,vals)
     assert word_panels.setdefault(vals,ix)==ix
    tg+=len(r0.hits)
   row_count+=1
 # Verify both additional banks, including the Chinese display marks,
 # time stamps and the original glyph effects. There must be no empty cues.
 from compile_db import phases
 for sec,name in [(2,'chinese'),(3,'chinese_small')]:
  bank=pickle.load(open(PREFIX+name+'.pkl','rb'))
  assert set(bank)==set(comp)
  total=0
  for k,r0 in bank.items():
   first,count,hoff,hcount,page,cx,cy,kind,steps=F_ROW.unpack_from(db,F_HEADER.size+(sec*N+k)*F_ROW.size)
   assert count==len(r0.items)>0 and not hcount and (cx,cy)==r0.cursor and kind==r0.stmt
   if sec==3:assert 0<kind<=(77 if k>=24015 else 184)
   expected,times=phases(r0,sec==2 and k<24015)
   assert steps==expected
   for j,(face,ch,x,y,w,h,sty,fx)in enumerate(r0.items):
    a=positems+(first+j)*F_ITEM.size
    dx,dy,gid,style,eff=F_ITEM.unpack_from(db,a)
    _,gw,gh=glyphmeta[gid]
    assert style==sty and sty in (3,4) and eff==fx and db[a+11]==times[j]
    assert x<=dx<dx+gw<=x+w and y<=dy<dy+gh<=y+h
    assert 0<=dx and dx+gw<=(kind if sec==2 and kind else 1520 if sec==3 and k>=24015 else 1535)
    assert 0<=dy and dy+gh<=((77 if k>=24015 else 184)if sec==3 else 405 if kind else 940)
    if HAN.search(actual(face,ch)):assert face=='Z'
    if isroman(actual(face,ch)):assert face in 'JIB'
   total+=count
  result(name+'_rows',len(bank));result(name+'_glyphs',total)
  del bank
 result('verified_db_rows',row_count);result('glyph_fonts',dict(quads))
 result('verified_glyph_types',dict(evidence));print('warnings',nonJP[:10],han_zh[:10],roman_missed[:10],mixed.most_common(10),special)
 assert not nonJP and not han_zh and not roman_missed
 assert not any(sty==3 for (sty,key) in mixed)
 result('mixed_zh_body_han',0)
 import loanwords
 result('katakana',loanwords.audit(ROWS))
 supplied={(v[0],v[3]) for v in hits if (v[0],v[3]) in loanwords.SOURCE}
 used=Counter({v:n for v,n in hits.items() if (v[0],v[3]) in loanwords.SOURCE})
 special=Counter({v:n for v,n in hits.items() if loanwords.borrowed(v)})
 result('katakana_ruby_hits',sum(special.values()))
 result('katakana_ruby_spellings',sum(n for v,n in special.items() if loanwords.origin(v)))
 assert all(expand(v)[3] for v in special)
 result('katakana_hits',sum(used.values()))
 assert all(expand(v)[3]==v[3] for v in used)
 result('katakana_definitions',len(supplied))
 assert supplied==loanwords.SOURCE.keys(),loanwords.SOURCE.keys()-supplied
 playable=Counter(v for k,rc in records.items() if k<24015 and not rc.stmt for *_,v in rc.hits)
 plain=Counter({v:n for v,n in playable.items()if (v[0],v[3]) in loanwords.SOURCE})
 with_source=Counter({v:n for v,n in playable.items() if loanwords.origin(v)})
 result('katakana_in_main',sum(plain.values()))
 result('katakana_playable_heads',len({v[0]for v in plain}))
 result('katakana_ruby_in_main',sum(n for v,n in playable.items()if loanwords.borrowed(v)))
 result('loanword_labels_in_main',sum(n for v,n in with_source.items()if loanwords.origin(v)[0] not in loanwords.NATIVE|loanwords.NAMES))
 result('loanword_english_names_in_main',sum(n for v,n in with_source.items()if loanwords.origin(v)[0]=='游戏英译'))
 for k,w,lang,original in [(1239,'ロビー','英语','lobby'),(4848,'キロ','法语','kilogramme'),
    (1601,'キロ','法语','kilomètre'),(15519,'ロック','英语','lock'),(11092,'ロック','英语','rock'),
    (4976,'ショート','英语','short circuit'),(1948,'パン','葡萄牙语','pão'),
    (20419,'イカ','日语写法','いかす'),(2750,'アリ','日语写法','蟻')]:
  choices=[loanwords.origin(v)for *_,v in records[trig[k]].hits if v[0]==w]
  assert (lang,original) in choices,(k,w,choices)
 assert any(v[0]=='修道女' and loanwords.origin(v)==('英语','sister') for v in playable)
 result('katakana_mimetic_in_main',sum(n for v,n in with_source.items() if loanwords.origin(v)[0] in ('日语拟声','日语拟态')))
 for k,w,raw in [(6772,'べーカリー','bakery'),(23042,'雨ガッパ','capa'),(7290,'カチン','かちんと来る'),
                  (11496,'ケソウ','懸想'),(11410,'シュワちゃん','Schwarzenegger'),(14447,'ブナ','ぶな'),
                  (7698,'身もフタもない','身も蓋もない'),(15618,'アッちゃん','Allie'),(7232,'満タン','tank'),
                  (16111,'ワレ関セズ','我関せず'),(11411,'シュワ','Schwarzenegger'),(5735,'シカ','鹿')]:
  assert any(v[0]==w and loanwords.origin(v) and loanwords.origin(v)[1]==raw for *_,v in records[trig[k]].hits),(k,w)
 for c in 'нормаагитпункт':
  face,code,_=uicell('Z',c,36)
  if face=='S':assert backup(code)[1].getbbox()[3]<73
 assert not any(v[0]=='カリー'for *_,v in records[trig[6772]].hits)
 grouped=loanwords.phrase_cards.SPLIT.keys()
 used_groups={(v[0],v[1].split('（原作）',1)[0])for v in special}
 assert grouped<=used_groups,grouped-used_groups
 result('grouped_readings',len(grouped))
 result('latin_card_spans',sum(n for v,n in playable.items() if v[2]=='拉丁语'))
 for k,w,raw in [(3083,'生成機関','engine'),(1340,'行動記録','record'),(4619,'入り口','gate'),
                 (19635,'魔導書','grimoire'),(10758,'皐月の王様','May King'),(16978,'二工程','draw'),
                 (17475,'主観軸','main'),(16933,'[swel]','Sowilo')]:
  assert any(v[0]==w and loanwords.origin(v) and loanwords.origin(v)[1]==raw for *_,v in records[trig[k]].hits),(k,w)
 for k,w in [(5210,'anima'),(5210,'immortalis'),(5211,'Animam'),(5211,'definire'),(5274,'ワレラ、死セリ')]:
  assert any(v[0]==w and v[2]=='拉丁语' and v[3]for *_,v in records[trig[k]].hits),(k,w)
 assert not any(v[0] in ('ani','immorta','Aute','futu','nec') for *_,v in records[trig[5210]].hits)
 # Check actual hover selection as well as placement. Nested areas can be
 # in bounds and still lose to another card at every position.
 assert set(word_panels.values())==set(range(8,nt))
 priorities={v:struct.unpack_from('<H',db,pospixels+npix+16*ix+12)[0] for v,ix in word_panels.items()}
 def priority(v):return priorities[v]
 centers=0
 for k,rc in records.items():
  if k>=24015 or rc.stmt:continue
  for x,y,right,b,v in rc.hits:
   if not (loanwords.origin(v) or loanwords.borrowed(v) or v[2]=='拉丁语'):continue
   px,py=(x+right)//2,(y+b)//2
   choices=[p for p in rc.hits if p[0]<=px<p[2] and p[1]-(p[3]-p[1])*43//100<=py<p[3]]
   def weight(p):return priority(p[-1])+min(450,p[2]-p[0])+(800 if py>=p[1] else 0)
   top=max(choices,key=weight)[-1]
   assert top==v,(k,v,top)
   centers+=1
 result('checked_card_centers',centers)
 result('dictionary_cards',len(hits));result('hit_spans',tg)
 assert len(hits)==nt-8 and tg==nh
 glosses=sum(n for v,n in hits.items()if expand(v)[3])
 result('definition_spans',glosses);result('reading_only_or_lemma_spans',tg-glosses)
 assert not any('辞書形：' in expand(v)[3]for v in hits)
 result('latin_zh_misses',0)
 db.close();data.close()
def check_tc_atlas(path,entries):
 # The game takes marker pixels from the grid slot matching the font index.
 # Verify the packed bytes of each cell as well as the narrower advance.
 from unpack import dec
 from extract import unmx
 from PIL import Image
 def cell(pattern,i):
  page,x,y=i//98,i%14*73,i%98//14*73
  if page not in sheets:
   sheets[page]=Image.frombytes('L',(1024,1024),unmx(one(path,entries[pattern%page])))
  return tuple(sheets[page].crop((x,y+d,x+73,y+d+73)).tobytes() for d in (0,511))
 stops={}
 stock=idx(g/'data00100.hfa')
 seen=0
 for cod,pattern,capacity,count in [('001','FONT_zt_%03d.mzp',35,64),
                                    ('100','FONT_zt_italic_%02d.mzp',3,25),
                                    ('200','FONT_zt_font3_%02d.mzp',13,10)]:
  raw=dec(one(path,entries['Font030'+cod+'.ccit']))
  n,step=struct.unpack_from('<II',raw)
  assert 0<n<=capacity*98 and step==8
  start=8+n*step
  assert struct.unpack_from('<II',raw,start)==(n,20)
  assert len(raw)==start+8+20*n
  codes={};sheets={};punct={}
  for b,i in struct.iter_unpack('<II',raw[8:start]):
   c=b.to_bytes(4,'big').lstrip(b'\0').decode('utf8')
   if c not in '。“”「」':continue
   p,x,y,w,h=struct.unpack_from('<5I',raw,start+8+i*20)
   assert p==i//98 and y==i%98//14*73 and h==73
   punct[c]=(cell(pattern,i),x-i%14*73,w)
  # Retain the centered full stop in each Traditional Chinese face.
  if cod=='001':
   from serif import cell as draw_cell
   expected=tuple(layer.tobytes() for layer in draw_cell('。',ccit('og/Font030001.ccit')[0]['。'],True))
  else:
   slot=ccit('og/Font030'+cod+'.ccit')[0]['。']
   original=Image.frombytes('L',(1024,1024),unmx(one(g/'data00100.hfa',stock[pattern%(slot//98)])))
   x,y=slot%14*73,slot%98//14*73
   expected=tuple(original.crop((x,y+t,x+73,y+t+73)).tobytes() for t in (0,511))
  assert punct['。'][0]==expected,cod
  bounds=Image.frombytes('L',(73,73),expected[0]).point(lambda v:max(0,v-204)).getbbox()
  assert all(abs(v-36.5)<6 for v in ((bounds[0]+bounds[2])/2,(bounds[1]+bounds[3])/2))
  stops[cod]=bounds
  assert punct['“']==punct['「'] and punct['”']==punct['」'],cod
  for b,i in struct.iter_unpack('<II',raw[8:start]):
   c=b.to_bytes(4,'big').lstrip(b'\0').decode('utf8')
   if not 0x3400<=ord(c)<0x3440:continue
   assert c not in codes and i<n
   codes[c]=i
   page,x,y=i//98,i%14*73,i%98//14*73
   assert struct.unpack_from('<5I',raw,start+8+i*20)==(page,x+28,y,17,73)
   if page not in sheets:
    sheets[page]=Image.frombytes('L',(1024,1024),unmx(one(path,entries[pattern%page])))
   tile=sheets[page]
   for top in (y,y+511):
    for k in range(8):
     ink=208 if k in (0,7) or ((ord(c)>>(k-1))&1) else 204
     assert tile.crop((x+32,top+3+9*k,x+41,top+9+9*k)).getextrema()==(ink,ink)
     assert tile.getpixel((x+36,top+2+9*k))==204
  assert len(codes)==len(set(codes.values()))==count
  if cod=='200':assert set(codes)=={chr(0x3420+i)for i in range(10)}
  seen+=count
 result('traditional_stop_bounds',stops)
 result('traditional_verified_marker_cells',seen)
def hfas():
 from unpack import dec
 for n in ('data00100.hfa','data00200.hfa'):
  old=g/n;new=D/n;ori=idx(old);dest=idx(new)
  assert list(ori)==list(dest)
  diff=[v for v in ori if one(old,ori[v])!=one(new,dest[v])]
  result(n+'_changed',len(diff))
  if n=='data00100.hfa':
   assert all(v.startswith(('FONT_zc_','Font020','FONT_zt_','Font030'))for v in diff)
   for lang,code in (('zc','020'),('zt','030')):
    for v in ori:
     if v.startswith('FONT_'+lang+'_H'):assert one(new,dest[v])==one(old,ori[v.replace('FONT_'+lang+'_','FONT_ja_')])
    assert one(new,dest['Font'+code+'000.ccit'])==one(old,ori['Font000000.ccit'])
   if TC:check_tc_atlas(new,dest)
  else:
   assert diff==['script_text_zc.ctd','script_text_zt.ctd']
   assert dec(one(old,ori[diff[1]]))==Path('og/script_text_zt.ctd').read_bytes()
   # The installer builds this table from the player's copy. Strip the
   # independently stored marker flags and compare every byte, including CRLF.
   tc=dec(one(new,dest[diff[1]])).decode('utf8').split('\r\n')
   flags=(D/'tc.flags').read_bytes()
   assert len(tc)==N+1 and not tc[-1] and len(flags)==len(NATIVE)==N
   for i,(line,raw,flag) in enumerate(zip(tc,NATIVE,flags)):
    prefix=('@r' if i in RIPPLE else '')+tc_mark(i) if flag else ''
    assert line==prefix+raw and flag==(2 if i in RIPPLE else int(bool(flag))),i
   assert sum(map(bool,flags))==23377
   result('traditional_source_rows',len(NATIVE))
   result('traditional_source_ruby',sum(len(parse(s)[1])for s in NATIVE))
   result('traditional_markers',sum(map(bool,flags)))
   assert dec(one(old,ori['script_text_ja.ctd']))==Path('og/script_text_ja.ctd').read_bytes()
   lines=dec(one(new,dest[diff[0]])).decode('utf8').split('\r\n')
   assert len(lines)==N+1 and lines[-1]==''
   num=0
   for i,(cur,t)in enumerate(zip(lines,SHOW_CN)):
    if cur==t:
     assert not flags[i];continue
    assert flags[i]
    assert i not in RHYME and i<24121 and cur==('@r'if i in RIPPLE else '')+mark(i)+t,(i,cur)
    num+=1
   result('render_markers',num)
   assert num==23377
 result('game',sha(g/'WoH.exe'))
if __name__=='__main__':
 check_ruby();book_check();hfas()
 Path(PREFIX+'validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
 print('ALL CHECKS PASSED')
