#!/usr/bin/env python3
"""Independently verify V137 signed scoped routes and publishable receipt."""
import argparse,collections,functools,gzip,json,os,re,sqlite3,zipfile,zlib
from pathlib import Path
from normalize_v125_postroot_first_packets import ET,LAT,SHA,canon,digest,load,once,require,sha
EN={'v147-postroot-exact.jsonl':'521d32b45dac63c51dc0f78369436a0512900aa89094011ce74f673b55e9b4af'}
TEXT={'transcription': 'лингв. транскрипция', 'direct': 'Proceeding without deviation or interruption.', 'directive': 'That which directs; serving to direct, indicate, or guide.', 'constructive': 'Relating to or causing construction.'}
SLOTS={'transcription': 1, 'direct': 1, 'directive': 1, 'constructive': 1}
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
 folder=n/'en-v147-postroot'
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
 c={'expected_v147_db_sha256':{l:json.loads((n/f'active-handoff-v147/{l}/{l}-receipt.json').read_text())['database_sha256']
    for l in ('less','cond')}}
 ex={};acc=collections.defaultdict(list);holds=collections.Counter()
 by={}
 for lane in ('less','cond'):
  fp=n/f'active-handoff-v147/{lane}'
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
 ru=n/'ru-v147-postroot'
 rr=load(ru/'v146-ru-substantia-exact-11216-11221.jsonl','4e5e67003543b96babba3407af8093b88920eaee07f963dc57515148b0bc42e3')
 require([r['lane']for r,_ in rr]==['less','cond'],'Russian lane evidence missing')
 lat=latin.read_bytes();printed={}
 for k in ('n46079','n46080'):
  mm=re.search(rb'<entryFree[^>]+id="'+k.encode()+rb'"[^>]*>.*?</entryFree>',lat,re.S)
  require(mm is not None,'Russian anchor lacks pinned Latin entry')
  printed[k]=sha(mm.group())
 for r,h in rr:
  l=r['lane'];kind0=r['proposed_formative'];require(kind0=='substantia' and r['no_new_admission_or_freq_or_rank_observation'],'precise evidence type drift')
  f=n/f'active-handoff-v147/{l}'/f'{l}-model-census.jsonl.gz'
  z=r['current_model_preimage'];raw0=next(b for b in gzip.open(f,'rb') if json.loads(b)['model']==r['current_model'])
  require(sha(raw0.rstrip(b"\r\n"))==z['sha256'] and json.loads(raw0)==z['value'],'preimage model census mismatch')
  require(r['membership_count']==len(r['exact_scopes'])==2,'wrong accepted exact scope count')
  k0='n46079'
  require(any(x['id']==k0 and x['entry_sha256']==printed[k0] and x['edition_sha256']==LAT for x in r['latin_originals']),'core classical physical proof mismatch')
  for x in r['exact_scopes']:
   xs=x['exact_archive_membership']['row'];s,si=x['exact_archive_membership']['row']['id'],xs['sense_id']
   require(s in {'et11:membership:11216','et11:membership:11221'},'unproved scope')
   for k,idx in [('membership',s),('sense',si)]:
    v,w=et[k+'s'][idx];p=x['exact_archive_'+k]
    require(p['row']==v and p['row_sha256']==w,'archived RU scope proof changed')
   a,=[q for q in z['value']['documented_candidates'] if q['lexeme']==xs['lexeme_id']]
   require(a['word'] in {'субстанция','субстанциальный'},'outside exact Russian forms')
   acc[l].append(dict(scope=s,lexeme=a['lexeme'],sense=si,word=a['word'],language='ru',old_model=r['current_model'],new_model=r['suggested_distinct_exact_model'],
    expected_F=a['F'],expected_typed_frequency=a['typed_frequency'],proof_sha256=h,branch=kind0,source_class='Scoped_original_Russian_primary_loan_and_serial_formation'))
 de=n/'de-v147-postroot'; pp=de/'v147-de-mercantile-exact.json'
 require(digest(pp)=='d7013c171cde21cb6509a1b2d1b381f46ece21d4c66a9b67ae6f9e27a7eefca4','German exact later-suffix cohort changed')
 dp=json.loads(pp.read_text())
 gc=n/'v107-original-cache/de-original-lexical-cache.sqlite'
 require(digest(gc)==SHA['de'],'German frozen dictionary drift')
 gm=sqlite3.connect(gc.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for l,packs in dp['lanes'].items():
  pre=json.loads((n/f'active-handoff-v146/{l}/{l}-receipt.json').read_text())
  independent=json.loads((n/f'live-v147/{l}.repeat1.json').read_text())
  require(dp['expected_v146_db_sha256'][l]==pre['database_sha256']==independent['input_sha256'] and independent['output_sha256']==c['expected_v147_db_sha256'][l] and
    independent['source_F_membership_protection_and_unrelated_tables_unchanged'] and not any('707' in s for s in independent['superseded_scopes']),
    'V146 receipt cannot rebase to separately guarded V147')
  rr0={q['active_source_scope']:(q,h)for q,h in load(de/f'{l}-merc-proof.jsonl','2def8d231c1dcff3fb63cf0e076980b1d88fb25b5036a6b97d80d6e3918a1a84')}
  require(len(packs)==len(rr0)==2,'exact German late serial-suffix roster changed')
  for z in packs:
   q,h=rr0[z['scope']]
   require(h==z['proof_sha256'] and q['active_source_sense']==z['sense'] and q['active_target_scope']==z['target_anchor_scope']=='et11:membership:7082' and
       q['active_target_sense']==z['target_anchor_sense'] and q['frequency_and_admission_unchanged'] and q['shared_first_lexical_pivot']=='Italian lexical mercantile via French mercantile from Italian mercante',
     'German exact later suffix on earlier lexical adjective not supported')
   d=q['exact_3405_frozen_recipient'];h0,bb=once(gm,'select sha256,body_z from raw where line=? and word=? and pos=?',(d['line'],d['word'],d['pos']))
   require(h0==d['raw_sha256']==sha(zlib.decompress(bb)),'German exact recipient form moved')
   for f in q['original_publisher_pins'].values():require(digest(de/f['file'])==f['raw_sha256'],'German original printed etymology drift')
 both=dict(schema='stage643-owner-existing-child-v1',expected_v147_db_sha256=c['expected_v147_db_sha256'],lanes=dp['lanes'])
 (out.parent/'v148-verified-existing-children.json').write_text(canon(both)+'\n')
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
