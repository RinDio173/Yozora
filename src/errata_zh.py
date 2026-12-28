"""Apply the bilingual edition's edits after the upstream fixes and quote normalization.

Each record contains an input digest and [start, end, insertion] edits in Unicode
code points, relative to the printed line. It contains no copy of the input line.
Offsets include ruby markup. Mismatched inputs must not receive shifted edits.
"""
from hashlib import sha256
from pathlib import Path
import json

REVERSE_QUOTES=str.maketrans('「」『』','“”【】')
def digest(t):
    return sha256(t.encode('utf8')).hexdigest()
def apply(lines,printed,encode):
    src=Path(__file__).with_name('errata_zh.tsv')
    changes=set()
    output=lines.copy()
    for row in src.read_text('utf8').splitlines():
        if not row or row.startswith('#'):continue
        num,checksum,delta=row.split('\t')
        k=int(num)
        assert 0<=k<len(lines) and k not in changes
        old=printed(lines[k])
        if digest(old)[:24]!=checksum:
            raise ValueError(f'校订前译文与底稿不符　{k}')
        pieces=[]
        pos=0
        for start,stop,value in json.loads(delta):
            assert pos<=start<=stop<=len(old) and old[start:stop]!=value
            pieces.extend((old[pos:start],value))
            pos=stop
        new=''.join(pieces)+old[pos:]
        output[k]=encode(new.translate(REVERSE_QUOTES))
        assert new!=old and printed(output[k])==new
        changes.add(k)
    return output,frozenset(changes)
