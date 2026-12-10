"""Recompute conditional English upper ceilings without mutating any archived record."""
import collections,json,sys,unicodedata
from pathlib import Path
from decimal import Decimal as D, ROUND_CEILING
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import recalc
SRC='en/bnc-clean2.lemmatized_spacy_ipm6.json'
DEN=95796123
cfg={'en/bnc-clean2.lemmatized_spacy_ipm6.json':{'category':'normative'},
 'en/hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':{'category':'subtitles'},
 'en/hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':{'category':'subtitles'},
 'en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json':{'category':'web'}}
def key(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalpha())
p=json.loads(Path(sys.argv[1]).read_text());o=json.loads(Path(sys.argv[2]).read_text())
out=[]
for g in p:
 for x in g['possible']:
  w=x['candidate'].split('\t')[0]
  if ' ' in w:continue
  t=o.get(key(w))
  if not t or not t['exact']:continue
  n=t['sum']; ipm=float((D(n)*D(10**6)/D(DEN)).quantize(D('0.000001'),rounding=ROUND_CEILING))
  sources={s:list(v) for s,v in x['prior_sources'].items()};sources[SRC][1]=ipm
  F=recalc(cfg,sources)[0][1]
  if F<g['documented_floor']:out.append(dict(**x,model=g['model'],source_mass_upper_IPM=ipm,source_mass_upper_count=n,simulated_F_upper=F,documented_floor=g['documented_floor']))
print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
