import gzip,json,hashlib,collections as C,sys,re,base64
from pathlib import Path
import argparse
parser=argparse.ArgumentParser()
for key in ('root','legacy','english','output'):parser.add_argument('--'+key,type=Path,required=True)
a=parser.parse_args(); w=a.root;d=w/'national';p=a.legacy;a.output.mkdir(parents=True,exist_ok=True)
output=a.output; english=a.english
sys.path.insert(0,str(d))
from recover_grouped_external_origins import LEGACY,DUMP
H=lambda b:hashlib.sha256(b).hexdigest()
def rows(f):
 for i,b in enumerate(gzip.open(f,'rb'),1):yield json.loads(b),i,H(b.rstrip(b'\n'))
Q={};typed=C.defaultdict(list);oldQ=C.defaultdict(list)
for l in ('less','cond'):
 for x,i,h in rows(d/f'active-handoff-v82/{l}/{l}-exact-recorded-competition.jsonl.gz'):
  if x['language']!='en' or x['kind']!='external' or not x['ref']:continue
  if '\t' not in x['ref'] and x['comparator_can_affect_representative']:Q[l,x['model'],x['ref']]=(x,i,h)
  elif '\t' in x['ref']:typed[l,x['model'],x['ref'].split('\t')[0].casefold()].append((x,i,h))
 for x,i,h in rows(w/f'pos/queue-{l}/remaining-recorded-competitors.jsonl.gz'):
  if x['language']!='en' or x['kind']!='external' or not x['reference'] or '\t' in x['reference']:continue
  oldQ[l,x['model'],x['reference']].append((x,i,h))
prior={}
for f,(c,u) in LEGACY.items():
 o=(p/f).read_bytes();assert (H(o),H(gzip.decompress(o)))==(c,u)
 for y,i,h in rows(p/f):
  if f.startswith('cross-source'):
   for x in y['observed_outside_candidates']:
    prior[f,y['model'],x['key']]=(x,i,h)
  else:prior[f,y['model'],y['word'],y['pos']]=(y,i,h)
phys={}
for q,i,h in rows(d/'v51-reused-legacy-provenance/legacy-grouped-external-source-records.jsonl.gz'):
 if q['language']=='en':
  b=base64.b64decode(q['raw_base64']);assert H(b)==q['raw_sha256'];phys[q['line']]=(q,json.loads(b))
# Source coordinates are persisted by the historical documentary graph, not reconstructed from head text.
targets={}
for l,m,k in Q:
 grp=prior.get(('cross-source-model-frontier-ranking.jsonl.gz',m,k))
 if not grp:continue
 for a in grp[0]['observations']:
  dq=prior.get(('expanded-documentary-model-search.jsonl.gz',m,a['word'],a['POS']))
  if not dq:continue
  for n,ch,slots,links in dq[0]['exact_dictionary_loci']:
   assert dq[0].get('source_pin')==DUMP['en']
   targets.setdefault(n,set()).add((ch,a['word'],a['POS']))
  for q in dq[0].get('transitive_documentary_loci',[]):
   targets.setdefault(q['pinned_line'],set()).add((q['raw_sha256'],a['word'],a['POS']))
rawfile=english
with rawfile.open('rb') as dbin:assert hashlib.file_digest(dbin,'sha256').hexdigest()==DUMP['en']
wanted=set(targets)-set(phys)
for n,b in enumerate(gzip.open(rawfile,'rb'),1):
 if n not in wanted:continue
 x=json.loads(b);hh=H(b)
 assert targets[n]=={(hh,x['word'],x['pos'])} and x['lang_code']=='en'
 phys[n]=({'raw_base64':base64.b64encode(b).decode(),'raw_sha256':hh},x)
if wanted-set(phys):raise ValueError('old raw source coordinates were not physically present')
print('direct_current_old-source additional lines',len(wanted),'total unique required',len(targets))
stats=C.Counter();gen=C.defaultdict(list);selection=[]
for (l,m,k),(x,i,h) in sorted(Q.items()):
 named=prior.get(('cross-source-model-frontier-ranking.jsonl.gz',m,k))
 stats[l,'total']+=1
 if not named:stats[l,'no_direct_cross_source_key']+=1;continue
 stats[l,'direct_cross_source_key']+=1
 g,gi,gh=named
 notes=[]; cls=[]
 for a in g['observations']:
  s=a['lane']; tag=a['proof_scope']; cls.append((s,tag))
  lex=prior.get(('expanded-documentary-model-search.jsonl.gz',m,a['word'],a['POS']))
  bound=prior.get(('expanded-outside-model-neighbor-spelling-bounds.jsonl.gz',m,a['word'],a['POS']))
  coords=[]
  if lex and bound:
   lp,li,lh=lex;bp,bi,bh=bound
   assert lp['exact_dictionary_loci']==bp['exact_dictionary_loci']
   for n,ch,slots,links in lp['exact_dictionary_loci']:
    if n not in phys:continue
    q,b=phys[n]
    # The V51 source row record stripped LF in this edition's own freeze. If needed, allow only its explicitly verified original LF also.
    raw=base64.b64decode(q['raw_base64']);assert ch in {H(raw),H(raw+b'\n'),H(raw.rstrip(b'\n'))}
    assert (b['word'],b['pos'],b['lang_code'])==(a['word'],a['POS'],'en')
    coords.append(dict(line=n,physical_sha256=ch,slots=[dict(slot=j,sense=b['senses'][j].get('id'),glosses=b['senses'][j].get('glosses'))for j in slots],formation_positions=links))
   prior_trans=[]
   for q in lp.get('transitive_documentary_loci',[]):
    n=q['pinned_line']; sr,b=phys[n];raw=base64.b64decode(sr['raw_base64'])
    assert q['raw_sha256'] in {H(raw),H(raw+b'\n'),H(raw.rstrip(b'\n'))}
    assert (b['word'],b['pos'],b['lang_code'])==(a['word'],a['POS'],'en')
    prior_trans.append(dict(line=n,physical_sha256=q['raw_sha256'],slots=[dict(slot=j,sense=b['senses'][j].get('id'),glosses=b['senses'][j].get('glosses'))for j in q['available_ordinary_reading_slots']],transitive_graph_edge={k:v for k,v in q.items()if k not in ('raw_sha256','pinned_line','available_ordinary_reading_slots')}))
   locus_proofs=dict(graph_line=li,graph_row_sha256=lh,old_spelling_observation_line=bi,old_spelling_observation_sha256=bh,transitive_source_coordinates=prior_trans)
  else:locus_proofs={}
  notes.append(dict(word=a['word'],pos=a['POS'],lane=s,proof_scope=tag,coordinates=coords,**locus_proofs))
 for s,t in set(cls):stats[l,s+'|'+t]+=1
 if any(n['coordinates'] for n in notes):stats[l,'has_replayed_physical_coordinate']+=1
 if any(n.get('transitive_source_coordinates') for n in notes):stats[l,'has_replayed_transitive_physical_coordinate']+=1
 if any(n['coordinates'] or n.get('transitive_source_coordinates') for n in notes):stats[l,'has_any_replayed_original_physical_coordinate']+=1
 if any(n['coordinates'] or n.get('transitive_source_coordinates') for n in notes):
  selection.append(dict(lane=l,model=m,legacy_reference=k,current_rank_locator={k0:x[k0]for k0 in ('rank_ordinal','pool_sha256','current_F_upper','confirmed_F_floor')},current_exact_rank_line=i,current_exact_rank_record_sha256=h,group_line=gi,group_row_sha256=gh,group_scope_fields=sorted(g),old_remaining_queue=[{k0:q[k0]for k0 in ('reference','possible_origins')}|dict(line=line,sha256=hs) for q,line,hs in oldQ[l,m,k]],original_source_observations=notes,separate_typed_pool_witnesses=[dict(exact_reference=q['ref'],rank_ordinal=q['rank_ordinal'],exact_record_sha256=hs,line=li,scope_proofs=q['proof_links'])for q,li,hs in typed[l,m,k.casefold()]],no_assignable_pos_or_sense_to_bare_key=True))
 gen[l].append([m,k,len(notes),len([x for x in notes if x['coordinates']])])
selection.sort(key=lambda t:(-(t['current_rank_locator']['confirmed_F_floor'] or 0), t['legacy_reference'],t['lane']))
(output/'all-889-exact-bare-origin-source-pointers.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(a,ensure_ascii=False,sort_keys=True)+'\n'for a in selection).encode(),mtime=0))
(output/'direct-and-transitive-exact-coverage.json').write_text(json.dumps({'coverage':[[*k,v]for k,v in sorted(stats.items())],'notes':'Original replay typed evidence records explicitly describe a spelling-only bound, never rank identity.'},sort_keys=True)+'\n')
print(sorted(stats.items())); print([(x['lane'],x['legacy_reference'],x['current_rank_locator']['confirmed_F_floor'],[(r['word'],r['pos'],len(r['coordinates']))for r in x['original_source_observations']])for x in selection[:30]])
