from pathlib import Path
import argparse, collections, gzip, hashlib, json, sqlite3
parser=argparse.ArgumentParser(description='Verify German approved-source limitations without mutating the index.')
for name in ('index','worklist','approved-dir','dlex-table','hermit-raw','earlier-jsonl','out'):
 parser.add_argument('--'+name,type=Path,required=True)
parser.add_argument('--earlier-proof',type=Path,action='append',required=True)
opt=parser.parse_args()
B=opt.index.resolve()
Q=opt.worklist
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
c=sqlite3.connect(B.as_uri()+'?mode=ro&immutable=1',uri=True)
q=[r for r in json.load(gzip.open(Q))['actions'] if r['language']=='de']
a=[r for r in q if r['requirements'].get('admitted')]
assert len(q)==94 and len(a)==33 and len({r['model'] for r in a})==11
src={i:json.loads(p)['lock'] for i,p in c.execute("select id,payload from ipm_source where language='de'")}
inputs={}
for i,x in src.items():
 f=opt.approved_dir/i
 assert sha(f)==x['sha256']
 inputs[i]=dict(source_file=i,approved_sha256=x['sha256'],lemmatization=x['lemmatization'],coverage=x['coverage'])
wants={r['word'] for r in a}
f=opt.dlex_table; h=sha(f);assert h=='62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2'
seen=collections.defaultdict(list)
with f.open() as inp:
 header=inp.readline().rstrip().split('\t');assert header[:4]==['lem_cit','lem_len','lem_freq_abs','lem_freq_nor'] and not any('pos' in x.lower() for x in header)
 for n,l in enumerate(inp,2):
  x=l.rstrip().split('\t')
  if x[0].casefold() in wants:seen[x[0].casefold()].append([n,*x[:4]])
raw=opt.hermit_raw
hz=sha(raw); hrows=collections.defaultdict(list)
for n,l in enumerate(raw.open('rb'),1):
 x,k=l.rsplit(b' ',1)
 try:t=x.decode()
 except UnicodeDecodeError:continue
 if t.casefold() in wants:hrows[t.casefold()].append([n,t,int(k)])
covered=set(); typed_heads={}
focal={}
for f in opt.earlier_proof:
 p=json.load(gzip.open(f)); z=p['proofs']
 for r in (z if isinstance(z,list) else z.values()):covered.add(r.get('word') or r.get('lemma'))
f0=opt.earlier_jsonl
covered|={json.loads(r)['word'] for r in gzip.open(f0,'rt')}
for r in a:
 i=r['lexeme']; sid=r['source']; w=r['word']
 lo,hi,p,state=c.execute('select ipm_lower,ipm_upper,lexical_point_ipm,state from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,sid)).fetchone()
 assert lo==r['current_ipm'][0] and hi==r['current_ipm'][1] and p is None
 if 'dlexdb.' in sid:
  reason='title_case_noun_is_not_the_lowercase_adjective' if w=='korporal' and not any(x[1]==w for x in seen[w]) else 'only_untyped_original_lemma_census_or_held_same_spelling'
  proof=seen[w]
 elif 'hermit_' in sid:reason='original_subtitle_wordform_counts_have_no_POS_context';proof=hrows[w]
 elif 'sorted.de.' in sid:reason='approved_deWaC_is_untyped_lemma_aggregate_no_approved_typed_rows_locally';proof=[]
 else:reason='approved_Leipzig_adaptation_is_untyped_no_approved_typed_original_locally';proof=[]
 focal.setdefault(w,[]).append(dict(source=sid,lexeme=i,model=r['model'],source_state=state,ipm=[lo,hi],min_required=r['requirements']['admitted']['minimum_source_IPM_lower'],qualified_prior_dlex_proof=w in covered,hold=reason,original_loci_if_local=proof))
result=dict(schema='stage643-de195-focal-native-rank-exact-source-negative-audit/1',worklist_sha256=sha(Q),index_sha256=sha(B),total_german_actions=len(q),focus_admitted_actions=len(a),focus_admitted_models=len({r['model'] for r in a}),approved_pins=inputs,raw_dlex_lemma_sha256=h,raw_hermit_original_sha256=hz,scope_change_count=0,new_exact_points=0,new_lexical_floors=0,raw_dlex_typed_network_requests=0,earlier_hold_temporal_unchanged=True,points=focal)
z=(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
p=opt.out;p.write_bytes(gzip.compress(z,mtime=0));print(sha(p),len(a),len(focal),sorted(covered)); print(collections.Counter(x['hold'] for rows in focal.values() for x in rows))
