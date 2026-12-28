"""Localized whole-word hits for the checked utterances, including split reveals."""
from pathlib import Path
from collections import defaultdict
from loanwords import SOURCE
CASES=defaultdict(list)
for row in Path(__file__).with_suffix('.tsv').read_text('utf8').splitlines()[1:]:
 k,p,n,w,y,tag,gloss=row.split('\t')
 a=int(p);b=a+int(n)
 assert y and gloss and (not CASES[int(k)] or CASES[int(k)][-1][1]<=a)
 CASES[int(k)].append((a,b,w,y,tag,gloss))

def refine(k,s,lookup):
 for l,h,w,y,tag,gloss in CASES.get(k,()):
  assert s[l:h]==w or (k in (4828,23563,23564,23565,23771,23772,23773) and s[l:h] in w),(k,w)
  for a,b in tuple(lookup):
   if a<h and l<b:
    prev=lookup[a,b]
    assert (prev[0],prev[3]) not in SOURCE,(k,w,prev)
    del lookup[a,b]
  lookup[l,h]=(w,y,'数量' if tag=='数量' else '语境',gloss,'原作' if tag=='原作' else '','')
