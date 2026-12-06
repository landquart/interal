import json,collections,gzip,hashlib,math,sys
from pathlib import Path
import en_core_web_sm,spacy
from full_scan import sha,canon,gzwrite
from decimal import Decimal as D, ROUND_HALF_UP
raw=Path('/mnt/data/terminal643/extra/bnc-clean2.num');apath=Path('/mnt/data/ipm-cache/en/bnc-clean2.lemmatized_spacy_ipm6.json');out=Path('/mnt/data/target643/bnc');out.mkdir(exist_ok=True)
ap={w:v for r in json.load(open(apath)).values() for w,v in r.items()};rows=[]
for n,l in enumerate(raw.open(),1):
 p=l.strip().split('\t');rows.append((n,p[0],int(p[1])))
DENO=95796123
counts={w:round(v*DENO/1e6) for w,v in ap.items()}; assert sum(counts.values())==DENO and max(abs(c*1e6/DENO-ap[w]) for w,c in counts.items())<2e-6
nlp=en_core_web_sm.load(disable=['parser','ner']); agg=collections.Counter();pre=collections.defaultdict(list);stats=collections.Counter()
for row,doc in zip(rows,nlp.pipe((x[1] for x in rows),batch_size=1024)):
 n,w,c=row
 if len(doc)==1:lemma=doc[0].lemma_.lower();pos=doc[0].pos_
 else:lemma=' '.join(t.lemma_ for t in doc).lower();pos='MULTI'
 agg[lemma]+=c;pre[lemma].append([n,w,lemma,c,pos]);stats[pos]+=1
print('reconciliation',sum(agg[w]==c for w,c in counts.items()),len(counts),'under',sum(agg[w]<c for w,c in counts.items()),'over',sum(agg[w]>c for w,c in counts.items()),flush=True)
gzwrite(out/'all-preimages.jsonl.gz',({'lemma':w,'original_count':agg[w],'approved_count':counts.get(w),'rows':pre[w]} for w in sorted(pre)))
r=dict(raw_sha256=sha(raw),approved_sha256=sha(apath),model='en_core_web_sm-3.8.0',model_sha256=sha(Path('/mnt/data/target643/en_core_web_sm-3.8.0-py3-none-any.whl')),spacy_version=spacy.__version__,normalizer=DENO,raw_rows=len(rows),raw_mass=sum(x[2] for x in rows),approved_rows=len(counts),approved_integer_total=sum(counts.values()),reconciled=sum(agg[w]==c for w,c in counts.items()),under=sum(agg[w]<c for w,c in counts.items()),over=sum(agg[w]>c for w,c in counts.items()),pos_counts=dict(stats),preimages_sha256=sha(out/'all-preimages.jsonl.gz'));(out/'receipt.json').write_text(canon(r)+'\n');print(canon(r))
