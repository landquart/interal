#!/usr/bin/env python3
"""Independently verify V137 signed scoped routes and publishable receipt."""
import argparse,collections,functools,gzip,json,os,re,sqlite3,zipfile,zlib
from pathlib import Path
from normalize_v125_postroot_first_packets import ET,LAT,SHA,canon,digest,load,once,require,sha
EN={'v141-postroot-exact.jsonl':'ab3eeae22666fdc40cedd998db08cc1f45a793052387a5fac768ea8ba719fced'}
TEXT={'tradition': 'предание', 'extradition': 'A formal process by which a criminal suspect held by one government or jurisdiction is handed over to another government or jurisdiction for trial or, if the suspect has already been tried and found guilty, to serve his or her sentence.', 'influence': 'influenza, ascendente, effetto', 'influential': 'Having or exerting influence.', 'admirable': 'восхитительный, замечательный, поразительный, превосходный', 'retentive': 'Having power to retain.', 'contraction': 'Contraction.', 'distraction': 'отвлечение (внимания)', 'conversion': 'conversione', 'inversion': 'Inversion.', 'diversion': 'A tactic used to draw attention away from the real threat or action.', 'corruption': 'коррупция, порча', 'incredible': 'Too implausible to be credible; beyond belief.', 'inflexible': 'Not flexible; not capable of bending or being bent.'}
SLOTS={'tradition': 1, 'extradition': 1, 'influence': 3, 'influential': 1, 'admirable': 1, 'retentive': 1, 'contraction': 2, 'distraction': 1, 'conversion': 1, 'inversion': 2, 'diversion': 1, 'corruption': 3, 'incredible': 1, 'inflexible': 1}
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
 folder=n/'en-v141-postroot'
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
 child=n/'en-v141-postroot/v141-postroot-signed.json'
 require(digest(child)=='6a0d525b6dadf727049d578aafc5fd3df85c6e23e22d07c40ec64b0445532788','EN signed child packet drift')
 c=json.loads(child.read_bytes())
 require(c['proof_and_new_route_rows']==[r for _,r,_ in en],'EN proof packet differs from canonical rows')
 ex={(l,x['scope']):x for l,y in c['lanes'].items() for x in y}
 acc=collections.defaultdict(list);holds=collections.Counter()
 by={}
 for lane in ('less','cond'):
  fp=n/f'active-handoff-v140/{lane}'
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
 root=n/'root-v141-serial'; c1={}
 pins={
  'less':('212f34d9b4eddd5a41da161177069bb6e67807718a06d07b7764879134912dc0','6cbb990a4cbeff5669fd0f02571f6d8430bd40a4683477f5cb76b815c0199cdf'),
  'cond':('836492df58064515781cdce611e3c99de793ab58772d21de3755bee2ed185964','c6f96b8205709d834146bb600e9dc457cfcca637e6e9bf11ca3bd03ef9f2ebfc')}
 for l,v in pins.items():
  p=root/f'{l}-exact-existing-route-plan.json';q=root/f'{l}-exact-existing-route-proofs.jsonl'
  require(digest(p)==v[0] and digest(q)==v[1],'bulk exact native source plans changed')
  jj=json.loads(p.read_bytes());m=json.loads((n/f'active-handoff-v140/{l}/{l}-receipt.json').read_text())
  require(jj['database_sha256']==m['database_sha256']==c['expected_v140_db_sha256'][l],'independent plans refer to different physical V140')
  lookup={r['word']:(r,h)for r,h in load(q,v[1])}
  require({x['word']for x in jj['rows']}==set(lookup)=={'extraocular','periocular','infrastructure'},'bulk found form set differs')
  for x in jj['rows']:
   r,h=lookup[x['word']]
   d,g=raw(x['word'],r['source_pos'],r['source_native_line']);r0=d['senses'][r['source_slot']]
   require(h==x['proof_sha256'] and g==r['source_original_sha256'] and r['source_slot_identity']==r0['id'] and
     r['archived_exact_gloss'] in r0['glosses'] and r['own_etymology_literal_proof'] in d['etymology_templates'] and
     r['exact_source']==dict(scope=x['scope'],sense=x['sense'],model=x['old_model']) and
     r['exact_target']==dict(scope=x['target_anchor_scope'],sense=x['target_anchor_sense'],model=x['new_model']),'exact native composition disjoint reading')
  c1[l]=sorted(jj['rows']+c['lanes'][l],key=lambda t:(t['language'],t['scope']))
 require(all(len(y)==5 and len({j['new_model']for j in y})==4 for y in c1.values()),'signed shared parent coordinate differs')
 (out.parent/'v141-verified-existing-children.json').write_text(canon(dict(schema='stage643-owner-existing-child-v1',expected_v140_db_sha256=c['expected_v140_db_sha256'],lanes=c1))+'\n')
 ru=n/'ru-v141-postroot'
 packet=ru/'v140-ru-correctio-exact-10015.jsonl'
 rr=load(packet,'af74a9239242dc6ad78612819e688eba93ec824c2186debec14efe1d08f98525')
 require([r['lane']for r,_ in rr]==['less','cond'],'Russian lane evidence missing')
 lat=latin.read_bytes();printed={}
 for k in ('n11273','n11276'):
  mm=re.search(rb'<entryFree[^>]+id="'+k.encode()+rb'"[^>]*>.*?</entryFree>',lat,re.S)
  require(mm is not None,'Russian anchor lacks pinned Latin entry')
  printed[k]=sha(mm.group())
 for r,h in rr:
  l=r['lane'];s='et11:membership:10015';si='et11:sense:10015';li='et11:lexeme:10015'
  require(r['proposed_formative']=='correctio' and r['no_new_admission_or_freq_or_rank_observation'],'precise evidence type drift')
  for kind,idx in [('membership',s),('sense',si)]:
   v,w=et[kind+'s'][idx];p=r['exact_archive_'+kind]
   require(p['row']==v and p['row_sha256']==w,'archived RU scope proof changed')
  for v in r['latin_originals']:require(printed[v['id']]==v['sha256'] and v['edition_sha256']==LAT,'classical exact relative route changed')
  f=n/f'active-handoff-v140/{l}'/f'{l}-model-census.jsonl.gz'
  z=r['current_model_preimage'];raw0=next(__import__('itertools').islice(gzip.open(f,'rb'),z['row']-1,z['row']))
  require(sha(raw0.rstrip(b"\r\n"))==z['sha256'] and json.loads(raw0)==z['value'],'preimage model census mismatch')
  a,=z['value']['documented_candidates'];require(a['lexeme']==li and a['word']=='коррекция' and not z['value']['records_still_open'],'wrong exact counterfactual span')
  acc[l].append(dict(scope=s,lexeme=li,sense=si,word=a['word'],language='ru',old_model=r['current_model'],new_model=r['suggested_distinct_exact_model'],
    expected_F=a['F'],expected_typed_frequency=a['typed_frequency'],proof_sha256=h,branch='correctio',source_class='Independent_printed_Russian_lexicism_and_classical_Russian_recipient_exact_correction'))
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
