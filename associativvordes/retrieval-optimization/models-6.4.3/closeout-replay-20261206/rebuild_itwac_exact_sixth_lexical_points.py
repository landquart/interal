"""Generate exact reviewed itWaC lexical points, not token/sense POS frequencies."""
import collections,gzip,html,json,re,sys,unicodedata
from pathlib import Path
from automatic_frequency import canon,digest,dbread
O=Path(__file__).parent;R=Path(sys.argv[1]);D=Path(sys.argv[2])
c=dbread(R/'index.sqlite')
p={x['word']:x for x in json.load(open(O/'publisher-metadata-retry.json')) if x['publisher']=='treccani'}
d={x['word']:x for x in json.load(open(O/'publisher-metadata-retry.json')) if x['publisher']=='de_mauro'}
native=json.load(open(O/'native-authority-cache.json'))
assert len(native)==2
PIN='3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd'
MORPH='705da3220c8b7dafa0731f057303da0c474efe248abe6d7ae331d1e470fd55fa'
S='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
OLD={}
for f in D.glob('stage643-itwac-exact*.gz'):
 for z in map(json.loads,gzip.open(f,'rt')):OLD[z['lexeme']]=f.name
def accents(s):return ''.join(ch for ch in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(ch))
def txt(s):return html.unescape(re.sub(r'<[^>]+>','',s)).strip()
tags={'NOUN':'noun','ADJ':'adj','VER':'verb','ADV':'adv'}
def parse(s):
 return sorted({c for c,t in {'NOUN':r'(?<![a-z])s\.\s*(?:[mf])\.', 'ADJ':r'(?<![a-z])agg\.', 'VER':r'(?<![a-z])v\.\s*(?:tr|intr|pronom)\.', 'ADV':r'(?<![a-z])avv\.', 'PRON':r'(?<![a-z])pron\.', 'INTJ':r'(?<![a-z])(?:inter|interiez)\.', 'PREP':r'(?<![a-z])prep\.', 'CONG':r'(?<![a-z])cong\.'}.items() if re.search(t,s,re.I)})
owner=dbread(Path('interal643-work/Interal_6.4_owner_batch_applied/effective-index.sqlite'))
reject={};out=[]; projected={}
portfolio=json.load(open(O/'shortlist.json'))
protected={a for a, in c.execute('select id from residual where protected=1')}
for i,q in portfolio.items():
 w=q['word'];pos=q['morph'][0][-1];a,b=p.get(w,{}),d.get(w,{})
 extra={
 'dentato':('verb_participle_collision','https://www.treccani.it/vocabolario/dentare/'),
 'avvocato':('historical_verb_participle_collision','https://tlio.ovi.cnr.it/voci/005234.htm'),
 'segnatura':('publisher_distinguishes_native_derivative_and_medieval_loan','https://www.treccani.it/vocabolario/segnatura/'),
 'spedizione':('publisher_distinguishes_native_derivative_and_latin_loan','https://www.treccani.it/vocabolario/spedizione/')}
 if w in extra:reject[w]='evidence_of_collision:'+extra[w][0]+':'+extra[w][1];continue
 passed=any(m['could_admitted'] for m in q['models'])
 if not passed:reject[w]='no_strict_priority_in_initial_pass';continue
 if i in OLD:reject[w]='already_documented_exact_source';continue
 if ('error' in a or 'error' in b or not a.get('leads') or not b.get('lead')):
  reject[w]='publisher_unresolved';continue
 if any(accents(txt(x['header']))!=accents(w) or '<sup>' in x['header'] or '/ricerca/' in x['final_url'] for x in (a,b)):
  reject[w]='numbered_or_redirected_publisher_head';continue
 if any(re.search(r'(?:_(?:\d+)|-\d+)(?:/|$)',z) for z in a['related']+b['related']):
  reject[w]='numbered_publisher_alternatives';continue
 leads=sorted(set(a['leads']))
 if parse(' '.join(t[:260] for t in leads)) != [pos] or parse(b['lead']) != [pos]:
  reject[w]='multiple_or_mismatched_publisher_POS';continue
 records=[[r for r in v['observations'].get(w,[])] for v in native]
 if any(r['pos']!=tags[pos] for t in records for r in t) or any(len({r['etymology_number'] for r in t if r['etymology_number'] is not None})>1 for t in records):
  reject[w]='exact_frozen_native_competing_POS_or_lexeme';continue
 if not any(records):reject[w]='no_frozen_native_lemma';continue
 l=c.execute('select m.id,m.sense_id,m.family,m.payload from binding z join membership m on m.id=z.membership_id where m.lexeme_id=? order by m.id',(i,)).fetchall()
 if not l or any(t[0] in protected for t in l):reject[w]='unbound_or_protected';continue
 if owner.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where lower(e.word)=? and e.language='it' and d.status='excluded'",(w,)).fetchone():
  reject[w]='owner_exclusion';continue
 obs=json.loads(c.execute('select payload from ipm_lexeme where id=?',(i,)).fetchone()[0]); assert not obs['IPM'][S][0]>0
 if obs['conflicts'] or any(e.get('evidence_id')=='stage643-itwac-exclusive-lexical:'+i for e in obs['source_evidence']):reject[w]='existing_conflict_or_same_evidence';continue
 head={name:{k:z[k] for k in ('url','sha256','header')} for name,z in [('treccani',a),('de_mauro',b)]}
 head['treccani']['lead']=leads[0];head['de_mauro']['pos']=b['lead']
 out.append(dict(lexeme=i,language='it',word=w,source=S,raw_sha256=PIN,source_sha256='aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1',IPM=[float(q['IPM'])]*2,raw_lines=q['raw'],morph_loci=q['morph'],morph_raw_sha256=MORPH,
 scope='verified_lexeme_not_sense',sense_IPM_certified=False,token_POS_certified=False,publisher_lexical_head=head,
 independent_scope_loci=[{'source_sha256':z['source_pin'],'loci':[{k:r[k] for k in ('line','raw_sha256','pos','etymology_number')} for r in rec]} for z,rec in zip(native,records) if rec],
 archived_bindings=[dict(scope=s,sense_locator=t,family=f) for s,t,f,_ in l],evidence_id='stage643-itwac-exclusive-lexical:'+i))
 projected[i]={'word':w,'new_F_projected':q['F'],'potential_distinct_admitted_win_models':[m['model'] for m in q['models'] if m['could_admitted']], 'possible_captured_finite_winner_models':[m['model'] for m in q['models'] if m['could_admitted'] and q['F'][0]>m['outside']]}
raw=b''.join((canon(r)+'\n').encode() for r in sorted(out,key=lambda a:a['lexeme']))
Z=Path(sys.argv[3]); Z.write_bytes(gzip.compress(raw,mtime=0))
summary={'schema':'review-italian-itwac-fifth-receipt/1','new_source_points':len(out),'sha256':digest(Z),'baseline_sha256':digest(R/'index.sqlite'),
'potential_distinct_admitted_win_models':len({m for v in projected.values() for m in v['potential_distinct_admitted_win_models']}),
'possible_captured_finite_winner_models_not_globally_certified':len({m for v in projected.values() for m in v['possible_captured_finite_winner_models']}),
'projections':projected,'rejections':reject,'reasons':collections.Counter(reject.values()),'prior_exact_excluded':len(OLD),'not_applied_here':True}
Z.with_suffix('.receipt.json').write_text(canon(summary)+'\n')
print(digest(Z),len(out),collections.Counter(reject.values()))
for k,x in sorted(projected.items()):print(k,x['word'],x['new_F_projected'])
