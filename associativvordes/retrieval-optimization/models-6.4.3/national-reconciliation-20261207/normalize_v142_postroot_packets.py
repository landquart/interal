#!/usr/bin/env python3
"""Independently verify V137 signed scoped routes and publishable receipt."""
import argparse,collections,functools,gzip,json,os,re,sqlite3,zipfile,zlib
from pathlib import Path
from normalize_v125_postroot_first_packets import ET,LAT,SHA,canon,digest,load,once,require,sha
EN={'v142-postroot-exact.jsonl':'92faab1fc1f945abe8ec14c1b9b58c557999cacc45aadba072d046f02563a2f0'}
TEXT={'revenant': 'Someone who returns from a long absence.', 'revenue': 'The income returned by an investment.', 'request': 'To ask for (something).', 'reconstruction': 'Reconstruction, action de rebâtir une structure.', 'redistribution': 'The act of changing the distribution of resources.', 'descriptive': 'дескриптивный, описательный'}
SLOTS={'revenant': 1, 'revenue': 1, 'request': 1, 'reconstruction': 2, 'redistribution': 1, 'descriptive': 1}
DE={}
def run(n,latin,ar,out,legacy):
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
 folder=n/'en-v142-postroot'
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
 child=n/'en-v142-postroot/v142-postroot-signed-final.json'
 require(digest(child)=='c4eb2a70e770fc3529e7a54e4b0adb4c376dc1a2cd89350d0b47b9354e954cc2','EN signed child packet drift')
 c=json.loads(child.read_bytes())
 require([r for r in c['proof_and_new_route_rows'] if r['word']!='requestable']==[r for _,r,_ in en],'EN proof packet differs from canonical rows')
 ex={(l,x['scope']):x for l,y in c['lanes'].items() for x in y}
 acc=collections.defaultdict(list);holds=collections.Counter()
 by={}
 for lane in ('less','cond'):
  fp=n/f'active-handoff-v141/{lane}'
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
 ext=[r for r in c['proof_and_new_route_rows'] if r['word']=='requestable']
 require([r['lane']for r in ext]==['less','cond'],'both approved serial target projections required')
 path=legacy/'en.gz'
 require(digest(path)=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99','source original older English edition drift')
 literal=next(__import__('itertools').islice(gzip.open(path,'rb'),326835,326836))
 line=json.loads(literal); require(line['word']=='requestable' and [r['glosses']for r in line['senses']]==[['That can be requested.']],
    'original requested lexical reading not unique')
 for r in ext:
  l=r['lane'];a,m=by[l];k,eh=a[r['lexeme']];roo=r['source_original']; d,hh=raw(r['word'],r['pos'],roo['line'])
  require(eh==r['exact_binding_export_sha256'] and k['F']==r['F'] and
     dict(scope=r['scope'],sense=r['sense'],model=r['old_model'])in k['live_scopes'] and m[r['old_model']][1]==r['old_model_census_row_sha256'],
    'current approved requestable source row differs')
  require(sha(literal)==roo['original_line_sha256_including_newline'] and sha(literal.rstrip(b"\r\n"))==hh==roo['sha256'] and
      d==line and len(line['senses'])==1 and line['senses'][0]['id']==roo['slot_ids'][0] and 'request + -able' in d['etymology_text'],
    'original physical suffix evidence not exact')
  p=r['proven_serial_parent'];row,=[x for x in acc[l] if x['scope']==p['scope']=='et11:membership:9706']
  require(row['old_model']==p['old_model']==r['old_model'] and row['new_model']==r['proposed_model']==p['proposed_model'] and
     r['archived_intake_decision'].startswith('s642:decision:'),'not same proven newly formed child parent')
  acc[l].append(dict(scope=r['scope'],lexeme=r['lexeme'],sense=r['sense'],word=r['word'],language='en',old_model=r['old_model'],new_model=r['proposed_model'],
    expected_F=r['F'],expected_typed_frequency=r['expected_typed_frequency'],expected_membership_sha256=r['expected_membership_sha256'],
    expected_old_pool_sha256={k:j['pool_sha256'] for k,j in r['expected_old_mirrors'].items()},
    expected_old_rank_sha256={k:j['rank_sha256'] for k,j in r['expected_old_mirrors'].items()},
    proof_sha256=sha(canon(r).encode()),branch='requeste',source_class='English_pinned_original_serial_suffix')) 
 de=n/'de-v142-postroot'; pp=de/'v142-de-diversio-exact.json'
 require(digest(pp)=='3510e90650299c696e203593dcc1b0faccf5c77b82acb77eeb69709781209ea7','German old-source exact packet drift')
 dp=json.loads(pp.read_text());require(dp['expected_v141_db_sha256']==c['expected_v141_db_sha256'],'German/English destination lanes conflict')
 rawdir=legacy
 gpath=rawdir/'de.gz';require(digest(gpath)=='e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520','German original older archive drift')
 bb=next(__import__('itertools').islice(gzip.open(gpath,'rb'),364730,364731));doc=json.loads(bb)
 require(sha(bb)=='6e197e9ac9ec400977d80d0c4c0e1546028d3af1fa188ceded597b8d66da6167' and doc['word']=='Diversion' and len(doc['senses'])>1,'three distinct frozen article slots must be preserved')
 for l,v in dp['lanes'].items():
  z,=v;p,h=load(de/f'{l}-diversio-proof.jsonl','60ff1b2b364c888c7bc278afe89b55a9fc895ce2dbf40d9013d1f7979dbc8b89')[0]
  require(h==z['proof_sha256'] and p['scope']==z['scope']=='et11:membership:12494' and p['sense']==z['sense'] and p['not_membership_or_frequency_change'],
    'earlier precise Diversion scope no longer identical')
  require(p['exact_frozen_slot']==0 and p['frozen_formation']==doc['etymology_text'],'German precise archived Latin route differs')
  acc[l].append(z)
 ru=n/'ru-v142-postroot'
 packet=ru/'v141-ru-interventio-exact-1078-1082.jsonl'
 rr=load(packet,'53f07d24627946f0d31099005354cb794f329ced53ab334c2e71ffbaaf085e4f')
 require([r['lane']for r,_ in rr]==['less','cond'],'Russian lane evidence missing')
 for r,h in rr:
  l=r['lane'];require(r['proposed_formative']=='interventio' and r['no_new_admission_or_freq_or_rank_observation'],'precise evidence type drift')
  f=n/f'active-handoff-v141/{l}'/f'{l}-model-census.jsonl.gz'
  z=r['current_model_preimage'];raw0=next(__import__('itertools').islice(gzip.open(f,'rb'),z['row']-1,z['row']))
  require(sha(raw0.rstrip(b"\r\n"))==z['sha256'] and json.loads(raw0)==z['value'],'preimage model census mismatch')
  require(len(r['exact_scopes'])==2 and not z['value']['records_still_open'],'wrong exact counterfactual span')
  for x in r['exact_scopes']:
   xs=x['exact_archive_membership']['row'];s,si=x['exact_archive_membership']['row']['id'],xs['sense_id']
   require(s in {'et11:membership:1078','et11:membership:1082'},'unproved scope')
   for kind,idx in [('membership',s),('sense',si)]:
    v,w=et[kind+'s'][idx];p=x['exact_archive_'+kind]
    require(p['row']==v and p['row_sha256']==w,'archived RU scope proof changed')
   a,=[q for q in z['value']['documented_candidates'] if q['lexeme']==xs['lexeme_id']]
   require(a['word'] in {'интервенция','интервенционный'},'outside exact Russian forms')
   acc[l].append(dict(scope=s,lexeme=a['lexeme'],sense=si,word=a['word'],language='ru',old_model=r['current_model'],new_model=r['suggested_distinct_exact_model'],
    expected_F=a['F'],expected_typed_frequency=a['typed_frequency'],proof_sha256=h,branch='interventio',source_class='Scoped_Russian_political_loan_and_serial_adjective'))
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
 p.add_argument('--legacy-dir',type=Path,required=True)
 a=p.parse_args();run(a.national,a.latin,a.archive,a.out,a.legacy_dir)
