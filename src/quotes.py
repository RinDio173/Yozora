"""Corner brackets, preserving atlas IDs rather than substituting OS fonts."""
from corrections import *
SOURCE_JA=text('og/script_text_ja.ctd')
END_QUOTE={758,4017,8311,10811,16019,16089,20544,23269}
PUNCT={}
for k in END_QUOTE:
 PUNCT[k]=human(TRANS[k])+'”'
for k,old,new in ((8068,'还有，','“还有，'),(12104,'““','“'),(12332,'“只知道','只知道'),(21181,'词么”','词么？'),(22450,'！”','！'),(23804,'！”','！')):
 v=human(TRANS[k]);assert v.count(old)==1 and k not in PUNCT
 PUNCT[k]=v.replace(old,new)
# Two independent branches at 4622 and 4623 have the same closing quote.
# Both render at the same position and must leave the same depth.
def cn_format():
 out=[];stack=[]
 for k,v in enumerate(TRANS):
  s=PUNCT.get(k,human(v))
  if k==4623:out.append(out[4622]);continue
  # This Steam build does not play the three continuation lines 14957..59.
  # Keep the closing bracket on the one line it does play, at 14956.
  if k==14959:out.append(v);continue
  line=''
  for c in s:
   if c in '“‘【':
    special=c in '‘【' and k not in (754,11926)
    dbl=(not stack and special) or (stack and stack[-1][1]=='”')
    right='】' if dbl else '”'
    line+='【' if dbl else '“'
    stack.append((c,right,k))
   elif c in '”’】':
    prev,right,last=stack.pop()
    assert c=={'“':'”','‘':'’','【':'】'}[prev] and k-last<=16,(prev,c,last,k)
    line+=right
   else:line+=c
  out.append(encoded(line))
 assert not stack and len(out)==len(TRANS)
 return out
def jp_format():
 # Only presentation changes. No edits to Japanese data, or to the text used to match study spans.
 out=[];stack=[]
 for k,v in enumerate(SOURCE_JA):
  if k==4623:out.append(out[4622]);continue
  if k==14959:out.append(v);continue
  if k==8068:stack.append('」')
  line=''
  for c in v:
   if c in '「『“' or (c=='"' and (not stack or stack[-1]!='"')):
    double=(c=='『' and not stack) or (stack and stack[-1]=='」')
    line+='『' if double else '「'
    stack.append('"' if c=='"' else ('』' if double else '」'))
   elif c in '」』”"':
    if k==11501 and c=='」':
     line+=c;continue
    right=stack.pop()
    line+=('』' if c=='"' else right)
   else:line+=c
  assert len(v)==len(line)
  out.append(line)
 assert not stack
 return out
SHOW_JA=jp_format()
def jp_view(k,s):
 if k==8068:return '「'+s
 if k==11501:
  assert s.endswith(('』','」'))
  return s[:-1]
 return s
PRINT_MAP=str.maketrans('“”【】','「」『』')
def printed(s):return human(s).translate(PRINT_MAP)
from errata_zh import apply
SHOW_CN,REVIEWED_CN=apply(cn_format(),printed,encoded)
if __name__=='__main__':
 print('CN quote repairs',len(PUNCT),sorted(PUNCT))
 print('Chinese',collections.Counter(c for s in SHOW_CN for c in printed(s) if c in '“”‘’「」『』'))
 print('Japanese',collections.Counter(c for s in SHOW_JA for c in s if c in '“”‘’「」『』'))
 for k in (287,523,757,758,1329,4296,8069,11944,12104,12332,14956,20544,21213):
  print(k,SHOW_JA[k],printed(SHOW_CN[k]))
