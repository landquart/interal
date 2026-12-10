"""Combine one structural comparison guard with precise pooled frequency envelopes."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);b=Path(sys.argv[2]);d=Path(__file__).parent
db=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
Q='stage643_current_recorded_pool';O='stage643_owner_postroot_batch_model_split_history';qs='rank_table=? AND model=?'
def get(t,w,args):
 x,=db.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args,h):
 assert h==get(t,w,args)[1]
 return [t,w,list(args),h]
def replay(p,*args):
 return json.loads(subprocess.check_output([sys.executable,str(p),str(src),*map(str,args)]))
p=d/'evidence'/'three'
g=replay(p/'replay.py',p,b)
assert g['archive_preserved'] and not g['membership_changes'] and not g['source_interval_changes']
oldmap={'iniectio':'jac:en:prefix:direction:in','restrictio':'strig:en:prefix:back:re'}
rows=[]
for m,j in sorted(g['models'].items()):
 if not all(x['all_strict_by_analytical_scope'] for x in j['ranks'].values()):
  assert m=='stage643:model:ag:en:latin-pivot:transactio'
  continue
 old='stage643:model:'+oldmap[m.split(':')[-1]]
 w='et11:lexeme:'+str(j['scoped_incumbent']);floor=j['floor']
 for t,k in sorted(j['ranks'].items()):
  assert k['all_strict_by_analytical_scope']
  rh,ph,oh=k['live']
  q,h=get(Q,qs,(t,m));r,h0=get(t,'model=?',(m,));assert (h0,h)==(rh,ph)
  live,held=q['recorded_competitors'],q['unbounded_or_overlapping_recorded_competitors']
  rr,=[x for x in r['documented_candidates'] if x['lexeme']==w]
  assert rr['typed_frequency'] and rr['F'][0]==floor
  l=[lock('stage643_'+tab+'_disposition',qs,(t,old),sha) for tab,sha in sorted(k['archive'].items())]
  l.append(lock(Q,qs,(t,old),oh))
  l.extend(lock(O,'legacy_model=? AND revision=?',(old,rev),sha) for rev,sha in j['owner_pins'])
  scores={ref:float(v['arithmetic']['F']) for ref,v in k['range_proofs'].items()}
  new=[x[:3]+[scores[x[1]]] if x in held else x for x in live]
  maximum=max([*scores.values(),*[z[-1] for z in new],
    *[z[-1] for z in k['full_original_roster'] if z[1] not in scores and z[1] not in k['exact_competitor_contrasts']]])
  assert maximum<floor
  rows.append(dict(rank_table=t,model=m,winner=w,F=rr['F'],live_rank_sha256=rh,live_q_sha256=ph,
      maximum_possible_F=maximum,live_edges=live,held_edges=held,new_edges=new,archive_locks=l,
      recorded_only=True,coverage_complete=False,global_certified=False,proof=dict(k,source_extracts=g['source_extracts'])))
from gzip import decompress
C='stage643_v181_reconciled_census'
native=json.loads(decompress((d/'evidence'/'german-exact.json.gz').read_bytes()))
exact={}
for h in native:
 k=h['word'].casefold();assert k not in exact;exact[k]=h
old='stage643:model:tend:de:prefix:direction:in'; m='stage643:model:tend:de:latin-pivot:intentio'; sibling='stage643:model:tend:de:latin-pivot:intensivus'
def pin(t,k,ps):
 x,s=get(t,k,ps)
 return x,[t,k,list(ps),s]
vrev=(128,133,144)
hist=[pin(O,'legacy_model=? AND revision=?',(old,rev)) for rev in vrev]
for e,l in hist:assert e['authority']=='user_direct_correction' and not e['comparator_arrays_copied_to_children']
a,b,c=[x[0]['exact_scope_routing'] for x in hist]
assert a['et11:membership:11866']==m and a['et11:membership:11867']==sibling and b['et11:membership:11871']==m
station,mh=db.execute("SELECT id,payload FROM membership WHERE json_extract(payload,'$.word')='Intensivstation'").fetchone()
so,=db.execute('SELECT model_id FROM binding where membership_id=?',(station,)).fetchone()
assert c[station]==sibling==so
sp=['Intensivtäterin','energieintensiv','intensivieren','Intensivstation']
ps='model=?'
slocks=[x[1] for x in hist]
mem,ml=pin('membership','id=?',(station,));slocks.append(ml)
assert exact['intensivstation']['senses'][0]['glosses'][0].startswith('Abteilung eines Krankenhauses')
cens={}
for word,pos in zip(sp,('noun','adj','verb','noun')):
 q0="json_extract(payload,'$.language')='de' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?"
 ce,cl=pin(C,q0,('et11:family:st' if word=='Intensivstation' else 'et11:family:tend',word+'\t'+pos)); s,=ce['slots'];slocks.append(cl)
 h=exact[word.casefold()];g,=h['senses']
 assert h['word']==word and h['pos']==pos and s['source'][1:4]==[h['line'],0,h['sha256']] and s['glosses']==g['glosses']
 if word=='Intensivstation':
  assert s['status']=='undecided' and ce['family']=='et11:family:st' and ce['reference']=='Intensivstation\tnoun'
  assert mem['word']=='Intensivstation' and mem['source']['published_binding']['source_locus'][1:]==[s['source'][0],h['line'],'1526f3469188b5d4a01cd2d322fb07bafcd3d49411de924f1def800e411134eb',0] and mem['source']['published_binding']['source_reading'] in s['glosses'] and 'Adjektiv intensiv' in mem['source']['published_binding']['source_formation'][0]
 else:assert s['status']=='documented_formation_admission_separate' and s['model']==sibling
 expected={'Intensivtäterin':'female habitual offender','Intensivstation':'intensive care unit'}
 sup=ce['supplementary_slots']
 if word in expected:
  xd,=sup; assert xd['status']=='supplemental_source_only' and xd['glosses']==[expected[word]] and not xd['holds']
 else:assert not sup
 cens[word.casefold()]=dict(census_SHA=cl[-1],native_slot=s['source'],same_supplemental_gloss_only=sup,no_membership_admission=True)
eps='fr. intensif, independently distinct from Latin intentio. Existing owner r128/r144 pin the German sibling model.'
sources=['https://www.duden.de/rechtschreibung/Intention','https://www.duden.de/rechtschreibung/intensiv','https://www.duden.de/rechtschreibung/Intensivstation','https://grammis.ids-mannheim.de/sgt/2245']
for t in ('stage643_model_rank','stage643_working_rank'):
 p,ph=get(Q,qs,(t,m));r,rh=get(t,ps,(m,));la=slocks[:];w='et11:lexeme:11866'
 assert p['status']=='coverage_recheck_required' and not p['recorded_competitors'] and not p['coverage_complete'] and not p['global_certified']
 assert not any(r[k] for k in ('open_prior_competitors','open_internal_competitors','open_external_competitors'))
 f,=[z['F'] for z in r['documented_candidates'] if z['lexeme']==w];assert f[0]==26.821859501978086
 original=[]
 for e,_ in hist:original.extend(json.loads(e['original_rank'][t][1])['recorded_competitors'])
 for a0 in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tab='stage643_'+a0+'_disposition'
  o,l=pin(tab,qs,(t,old));la.append(l);original.extend(o['recorded_competitors'])
 s,l=pin(Q,qs,(t,sibling));la.append(l)
 high={e[1] for e in original if e[-1]>=f[0]}
 assert {x.split('\t')[0].casefold() for x in high}==set(cens),high
 assert {z[1] for z in s['recorded_competitors'] if z[-1]>=f[0]} <= high
 max0=max([z[-1] for z in original if z[1] not in high]+[z['F'][1] for z in r['documented_candidates'] if z['lexeme']!=w])
 rows.append(dict(rank_table=t,model=m,winner=w,F=f,live_rank_sha256=rh,live_q_sha256=ph,
      maximum_possible_F=max0,live_edges=[],held_edges=[],new_edges=[],archive_locks=la,
      recorded_only=True,coverage_complete=False,global_certified=False,proof=dict(source_urls=sources,
        old_competitors=sorted({tuple(z) for z in original},key=repr),scope_contrasts=cens,all_high_archived_refs=sorted(high),
        local_german_terminal_distinction=eps,uncertain_v181_station_sense_remains_unchanged=True)))
p=d/'evidence'/'pon'
g=replay(p/'replay.py',p/'native.json.gz',sys.argv[2],*[p/(x+'.json.gz') for x in ('subtitle-map','uk-components','html-bnc','html-uk','html-2016','html-2018','bnc','uk','subtitles')])
old='stage643:model:pon:en:prefix:against:ob'
assert g['no_membership_or_frequency_mutation'] and len(g['rows'])==2
for k in g['rows']:
 t,m=k['rank_table'],k['model']
 q,h=get(Q,qs,(t,m));live=q['recorded_competitors'];held=q['unbounded_or_overlapping_recorded_competitors']
 assert h==k['live_q_sha256'] and live==k['previous_exact_live_edges']
 l=[lock(tb,qs,(t,old),sha) for tb,sha in sorted(k['archived'].items())]
 l.append(lock(O.removesuffix('_history'),'legacy_model=?',(old,),k['owner_event_sha256']))
 for mm,j in sorted(k['live_group_hashes'].items()):
  l.extend([lock(Q,qs,(t,mm),j['pool_sha256']), lock(t,'model=?',(mm,),j['rank_sha256'])])
 scores={ref:v['F_max'] for ref,v in k['source_proofs'].items() if 'F_max' in v}
 new=[z[:3]+[scores[z[1]]] if z in held else z for z in live]
 assert all(z[-1] < k['F_lower'] for z in new) and k['maximum_possible_F'] < k['F_lower']
 rows.append(dict(rank_table=t,model=m,winner=k['winner'],F=k['F'],live_rank_sha256=k['live_rank_sha256'],
    live_q_sha256=h,maximum_possible_F=k['maximum_possible_F'],live_edges=live,held_edges=held,new_edges=new,
    archive_locks=l,recorded_only=True,coverage_complete=False,global_certified=False,proof=k))
assert len(rows)==8
print(json.dumps(dict(records=sorted(rows,key=lambda a:(a['rank_table'],a['model'])),recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
