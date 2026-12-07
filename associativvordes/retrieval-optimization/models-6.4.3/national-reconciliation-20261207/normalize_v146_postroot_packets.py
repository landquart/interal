#!/usr/bin/env python3
"""Independently verify V137 signed scoped routes and publishable receipt."""
import argparse,collections,functools,gzip,json,os,re,sqlite3,zipfile,zlib
from pathlib import Path
from normalize_v125_postroot_first_packets import ET,LAT,SHA,canon,digest,load,once,require,sha
EN={'v146-postroot-exact.jsonl':'aa0eab9e7e00c9ae9c94d32c9e3e121679e099150e950d2f2d0dc9ac3686fcba'}
TEXT={'intraocular': 'Inside or within the eye.', 'expedite': 'To accelerate the progress of.', 'affect': 'To make a show of; to put on a pretense of; to feign; to assume. To make a false display of.', 'defect': 'недостаток, дефект, недочет; изъян, порок; неисправность; несовершенство', 'prefect': 'An official of Ancient Rome who controlled or superintended a particular command, charge, department, etc.', 'concrete': 'сгущаться, затвердевать, застывать', 'aggression': 'агрессия', 'progressive': 'Favouring or promoting progress; advanced.', 'abrupt': 'Broken away (from restraint).'}
SLOTS={'intraocular': 1, 'expedite': 1, 'affect': 1, 'defect': 3, 'prefect': 1, 'concrete': 1, 'aggression': 2, 'progressive': 1, 'abrupt': 1}
DE={}
def run(n,latin,ar,out):
 require(digest(latin)==LAT and digest(ar)==ET,'source edition drift')
 et={}
 with zipfile.ZipFile(ar)as z:
  for t in ('memberships','senses','lexemes'):
   et[t]={}
   for b in z.open(f'database/{t}.jsonl'):
    o=json.loads(b);et[t][o['id']]=(o,sha(b.rstrip(b'\r\n')))
 src=n/'v107-original-cache/en-original-lexical-cache.sqlite'
 require(digest(src)==SHA['en'],'English physical cache drift')
 cs=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 folder=n/'en-v146-postroot'
 en=[(f,r,h)for f,d in EN.items()for r,h in load(folder/f,d)]
 loc={}
 for _,r,h in en:
  for e in r.get('latin',[]) or ([r['independent_latin_source']] if r.get('independent_latin_source') else []):
   j=e.get('physical_line',e.get('line')); x=dict(id=e['id'],sha256=e.get('sha256',e.get('entry_sha256')),edition_sha256=e['edition_sha256'])
   require(loc.setdefault(j,x)==x,'conflicting immutable classical witness')
 with latin.open('rb') as f:
  for i,b in enumerate(f,1):
   if i not in loc:continue
   e=loc.pop(i);x=b.split(b'</entryFree>',1)[0]+b'</entryFree>';require(sha(x)==e['sha256'] and e['edition_sha256']==LAT and ('id="'+e['id']+'"').encode()in x,'classical locus moved')
 require(not loc,'printed classical source coordinates missing')
 child=n/'en-v146-postroot/v146-postroot-signed-final.json'
 require(digest(child)=='fd45cefb8e01a4230cb872fadab2044b875e9b5cedc994f89e232722c6e86035','EN signed child packet drift')
 c=json.loads(child.read_bytes())
 require(c['proof_and_new_route_rows']==[r for _,r,_ in en],'EN proof packet differs from canonical rows')
 ex={(l,x['scope']):x for l,y in c['lanes'].items() for x in y}
 acc=collections.defaultdict(list);holds=collections.Counter()
 by={}
 for lane in ('less','cond'):
  fp=n/f'active-handoff-v145/{lane}'
  a=fp/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz'
  ss=fp/f'{lane}-model-census.jsonl.gz'
  freqs={(k['lexeme']):(k,sha(b)) for b in gzip.open(a,'rb') if (k:=json.loads(b))['language']=='en'}
  models={(k['model']):(k,sha(b)) for b in gzip.open(ss,'rb') if (k:=json.loads(b))['language']=='en'}
  by[lane]=(freqs,models)
 @functools.lru_cache(None)
 def raw(word,pos,line):
  h,bb=once(cs,'select sha256,body_z from raw where line=? and word=? and pos=?',(line,word,pos));b=zlib.decompress(bb)
  require(sha(b)==h,'English original bytes changed');return json.loads(b),h
 accepted_parent={(r['lane'],r['scope'],r['proposed_model']) for f,r,_ in en if r.get('result','').startswith('confirmed_split_model')}
 for fn,r,hh in en:
  a,m=by[r['lane']]; k,ah=a[r['lexeme']]; oo,mh=m[r['old_model']]
  require(ah==r['exact_binding_export_sha256'] and mh==r['old_model_census_row_sha256'] and r['membership_frequency_immutable'] and k['F']==r['F'] and
    dict(scope=r['scope'],sense=r['sense'],model=r['old_model'])in k['live_scopes'], 'EN current active witness moved')
  if r.get('result','').startswith('hold'):holds[(r['lane'],'en')]+=1;continue
  if r['result'].startswith('retain'):
   holds[(r['lane'],'verified_serial_no_separate_model')]+=1
   continue
  for x in r.get('published_complete_body_pins',[]):
   require(any(digest(f)==x['body_sha256'] for f in folder.glob('*.html')),'published English linguistic source drift')
  if fn=='v126-serial-sidecar.jsonl':
   require((r['lane'],r['parent_scope'],r['proposed_model'])in accepted_parent and r['classification']=='same_postroot_model_later_extension','serial parent unsupported')
   d,h=raw(r['word'],r['pos'],r['original_line'])
   require(h==r['raw_sha256'] and any(s['id']==r['exact_reading'] and not s.get('form_of') and not s.get('alt_of') for s in d['senses']),'later formative read scope differs')
   if r['word']=='correctionless':
    require(r['full_native_formation']=='correction + -less' and 'correction' in d['etymology_text'],'correctionless original donor differs')
   else:
    require(r['word']=='substantial' and r['pos']=='noun' and r['scope']=='et11:membership:11150' and et['memberships'][r['scope']][0]['status']=='working_included','semantic or POS ambiguity unresolved')
  else:
   st=r['result'];require(st.startswith('confirmed_split_model') and r['archive_pin']==ET and r['do_not_migrate_bare_typed_external_automatically'],'expanded fresh use')
   aa=[et[k0][i]for k0,i in (('memberships',('et11:membership:3407' if r['word']=='extradition' and r['scope']=='stage64:confirmed-membership:ff87410ce3918c70662b1f25e02db52b5558e2fbfdcce08a1fd9ca851715a950' else r.get('archive_scope',r['scope']))),('senses',r['sense']),('lexemes',r['lexeme']))]
   require([x[1]for x in aa]==r['archive_rows_sha256']and aa[0][0]['status']=='working_included'and aa[1][0]['gloss']==r['gloss'],'exact EN archived identity moved')
   d,h=raw(r['word'],r['pos'],r['source_original']['line']);slots={s['id']:s for s in d['senses'] if 'id'in s}; z=[slots[i]for i in r['source_original']['slot_ids']]
   require(h==r['source_original']['sha256'] and bool(z) and all(not x.get('form_of')and not x.get('alt_of')for x in z),'EN exact source role missing')
   if st=='confirmed_split_model_exact_semantic_anchoring':
    require(len(z)==SLOTS.get(r['word'],1) and TEXT[r['word']]==r['gloss'] and bool(r['reason']),'independent translator scope misapplied')
   else:require(all(r['gloss']in x['glosses']for x in z),'unapproved English paraphrase')
  require(r['old_model']!=r['proposed_model'],'no classification change')
  if r['target_exists']:
   x=ex.pop((r['lane'],r['scope']))
   require(x['proof_sha256']==sha(canon(r).encode()) and x['new_model']==r['proposed_model'] and
     x['expected_F']==r['F'] and x['sense']==r['sense'],'existing child packet detached from exact proof')
   continue
  acc[r['lane']].append(dict(scope=r['scope'],lexeme=r['lexeme'],sense=r['sense'],word=r['word'],language='en',old_model=r['old_model'],new_model=r['proposed_model'],
      expected_F=r['F'],proof_sha256=hh,branch=r['proposed_model'].rsplit(':',1)[-1],source_class='approved_edition_first_formative_or_exact_serial_parent'))
 require(not ex,'signed existing child proposal lacks exact evidence')
 ru=n/'ru-v146-postroot'
 rr=load(ru/'v145-ru-contextus-exact-12041-12045-12046.jsonl','e2116bc8c15b8b8d29fa34ecfcaa5ce42cdf02746bc23c72e514607bc6b8b691')
 require([r['lane']for r,_ in rr]==['less','cond'],'Russian lane evidence missing')
 lat=latin.read_bytes();printed={}
 for k in ('n10805','n10806'):
  mm=re.search(rb'<entryFree[^>]+id="'+k.encode()+rb'"[^>]*>.*?</entryFree>',lat,re.S)
  require(mm is not None,'Russian anchor lacks pinned Latin entry')
  printed[k]=sha(mm.group())
 for r,h in rr:
  l=r['lane'];kind0=r['proposed_formative'];require(kind0=='contextus' and r['no_new_admission_or_freq_or_rank_observation'],'precise evidence type drift')
  f=n/f'active-handoff-v145/{l}'/f'{l}-model-census.jsonl.gz'
  z=r['current_model_preimage'];raw0=next(__import__('itertools').islice(gzip.open(f,'rb'),z['row']-1,z['row']))
  require(sha(raw0.rstrip(b"\r\n"))==z['sha256'] and json.loads(raw0)==z['value'],'preimage model census mismatch')
  require(r['membership_count']==len(r['exact_scopes'])==3,'wrong accepted exact scope count')
  k0='n10806'
  require(any(x['id']==k0 and x['entry_sha256']==printed[k0] and x['edition_sha256']==LAT for x in r['latin_originals']),'core classical physical proof mismatch')
  for x in r['exact_scopes']:
   xs=x['exact_archive_membership']['row'];s,si=x['exact_archive_membership']['row']['id'],xs['sense_id']
   require(s in {'et11:membership:12041','et11:membership:12045','et11:membership:12046'},'unproved scope')
   for k,idx in [('membership',s),('sense',si)]:
    v,w=et[k+'s'][idx];p=x['exact_archive_'+k]
    require(p['row']==v and p['row_sha256']==w,'archived RU scope proof changed')
   a,=[q for q in z['value']['documented_candidates'] if q['lexeme']==xs['lexeme_id']]
   require(a['word'] in {'контекст','контекстуальный','контекстуализировать'},'outside exact Russian forms')
   acc[l].append(dict(scope=s,lexeme=a['lexeme'],sense=si,word=a['word'],language='ru',old_model=r['current_model'],new_model=r['suggested_distinct_exact_model'],
    expected_F=a['F'],expected_typed_frequency=a['typed_frequency'],proof_sha256=h,branch=kind0,source_class='Scoped_original_Russian_primary_loan_and_serial_formation'))
 de=n/'de-v146-postroot'; pp=de/'v146-de-solipsist-existing-child.json'
 require(digest(pp)=='877e797683c125df84409009660fd6b4ae8ce8c1ed6e1f89c8c78d191fac30c2','German exact solved id packet drift')
 dp=json.loads(pp.read_text());require(dp['expected_v145_db_sha256']==c['expected_v145_db_sha256'],'German/English destination lanes conflict')
 zpath=n/'v107-original-cache/de-original-lexical-cache.sqlite'
 require(digest(zpath)==SHA['de'],'German frozen edition changed')
 zd=sqlite3.connect(zpath.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for l,rrr in dp['lanes'].items():
  z,=rrr
  (q,h),=load(de/f'{l}-solipsist-proof.jsonl','9c112793f536bbeb77ade7dddcdb49a98d6d09930409acf24be5a02092ac8ac9')
  require(h==z['proof_sha256'] and q['active_source_scope']==z['scope']=='et11:membership:10781' and q['active_source_sense']==z['sense'] and
     q['active_target_scope']==z['target_anchor_scope']=='et11:membership:10780' and q['active_target_sense']==z['target_anchor_sense'] and q['frequency_and_admission_unchanged'],
    'German exact scope not the approved philosophical referent')
  for d,t in [(q['exact_source_line'],q['exact_source_gloss']),(q['target_exact_source_line'],q['target_active_gloss'])]:
   hh,bb=once(zd,'select sha256,body_z from raw where line=? and word=? and pos=?',(d['line'],d['word'],d['pos']))
   raw1=zlib.decompress(bb);a=json.loads(raw1)
   require(hh==d['raw_sha256']==sha(raw1) and t in a['senses'][0]['glosses'],'German exact philosophical source sense drift')
  for a in q['original_publisher_pins']:require(digest(de/a['file'])==a['sha256'],'German primary source receipt drift')
 both=dict(schema='stage643-owner-existing-child-v1',expected_v145_db_sha256=c['expected_v145_db_sha256'],
  lanes={l:sorted(dp['lanes'][l]+c['lanes'][l],key=lambda t:(t['language'],t['scope'])) for l in dp['lanes']})
 require(all(len(y)==2 for y in both['lanes'].values()),'verified two shared model joins missing')
 (out.parent/'v146-verified-existing-children.json').write_text(canon(both)+'\n')
 for lane,y in acc.items():
  require(len(y)==len({r['scope']for r in y}),'one scope scheduled twice')
  require(all(r['old_model'].split(':')[:4]==r['new_model'].split(':')[:4] and r['old_model']!=r['new_model'] for r in y),'lane model escapes family or language')
  y.sort(key=lambda r:(r['language'],r['old_model'],r['new_model'],r['scope']))
 require(set(acc)=={'less','cond'},'exact separate lanes missing')
 out.write_text(canon(dict(schema='stage643-owner-postroot-batch-v1',lanes=acc))+'\n')
 print(canon(dict(verified_per_lane={l:dict(collections.Counter(r['language']for r in y))for l,y in sorted(acc.items())},
     still_held=[[list(k),v]for k,v in sorted(holds.items())],sha256=digest(out))))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','latin','archive','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.national,a.latin,a.archive,a.out)
