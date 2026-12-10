"""Verify narrower frozen source ceilings for exact named rival records (no mutations)."""
import collections,json,math,re,sqlite3,sys,unicodedata
from pathlib import Path
from decimal import Decimal as D, ROUND_CEILING
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import sha,recalc,RANKS,need
A='stage643_original_cap_model_disposition';P='stage643_current_recorded_pool'
S='en/bnc-clean2.lemmatized_spacy_ipm6.json'; SOURCE='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
def key(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalpha())
def outer(n):return float(D(str(n)).quantize(D('0.000001'),rounding=ROUND_CEILING))
def scan(dbc,props,words,lex,approved):
 cfg={s:{'category':t} for s,t in dbc.execute("select id,category from ipm_source where language='en' and available=1")}
 withhold={}
 applied=collections.defaultdict(list)
 for x in props:
  m=x['model']; word,_,pos=x['candidate'].partition('\t'); k=key(word)
  entries=lex[word.casefold()];w=words[k];pat=re.compile(w['pattern'])
  need(w['exact'] and w['sum']==sum(w['wordforms'].values()) and x['source_mass_upper_count']==w['sum'],'known positive exact source')
  if not entries or pos and not any(e['pos']==pos for e in entries):
   withhold[word]='exact dictionary POS not established';continue
  forms=sorted({f['form'] for e in entries for f in e['forms']})
  aliases=sorted({a['word'] for e in entries for sl in e['alt'] for a in ((sl[1] or [])+(sl[2] or []))})
  if not all(pat.search(key(f)) for f in (*forms,*aliases,word)):
   withhold[word]='alternate requires wider source envelope';continue
  broad=sum((D(str(v)) for row in approved.values() for w0,v in row.items() if pat.search(key(w0))),D(0))
  hi=max(outer(x['source_mass_upper_IPM']),outer(broad))
  bounds={s:list(v) for s,v in x['prior_sources'].items()};need(bounds[S][1] is None,'prior source must be unknown')
  bounds[S][1]=hi; F=outer(recalc(cfg,bounds)[0][1])
  if F>=x['documented_floor']:withhold[word]='whole preimage does not strictly separate';continue
  for t in RANKS:
   q0,=dbc.execute(f'select payload from {A} where model=? and rank_table=?',(m,t)).fetchone()
   arch=[z for z in json.loads(q0)['external_blocker_source_intervals'] if z['candidate']==x['candidate']]
   need(len(arch)==1 and arch[0]['nonpoint_sources']==x['prior_sources'],'original source pin drift')
   raw,=dbc.execute(f'select payload from {P} where model=? and rank_table=?',(m,t)).fetchone()
   q=json.loads(raw);old=[z for z in q['recorded_competitors'] if z[:2]==['external',x['candidate']]]
   need(q['representative_F_lower']==x['documented_floor'] and len(old)==1 and old[0][-1]==x['prior_upper'] and F<old[0][-1],
        'existing comparison not exact')
   applied[t,m].append(dict(ref=x['candidate'],previous=old[0],new_F_upper=F,typed_pos=pos or None,
      bnc_upper=hi,source_wordforms=w['wordforms'],source_pattern=w['pattern'],captured_forms=forms,
      captured_aliases=aliases,dictionary_rows=[[e['line'],e['sha'],e['pos']] for e in entries],
      incorporated_original_approved_source_superset=outer(broad),immutable_model_rank=True))
 checks=[]
 for (t,m),xs in sorted(applied.items()):
  p=json.loads(dbc.execute(f'select payload from {P} where model=? and rank_table=?',(m,t)).fetchone()[0]); touched={x['ref'] for x in xs}
  remaining=[x for x in p['recorded_competitors'] if x[-1]>=p['representative_F_lower'] and not(x[0]=='external' and x[1] in touched)]
  need(remaining,'the preflight must not silently produce a new representative')
  checks.append(dict(rank_table=t,model=m,frequencies=xs,documented_floor=p['representative_F_lower'],
    remaining_recorded_overlaps=remaining,global_certified=False))
 return dict(models=checks,withheld=withhold,strict_winner_delta=0,member_or_frequency_writes=0,global_certified=False,
    scope='frozen recorded lexical/typed external comparisons only; exact approved source aggregate is not an individual sense count')
if __name__=='__main__':
 db,pp,rr,ll,aa=map(Path,sys.argv[1:])
 need(sha(aa)==SOURCE,'approved source archive pin')
 with sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db0:
  out=scan(db0,*(json.loads(x.read_text()) for x in (pp,rr,ll,aa)))
 print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
