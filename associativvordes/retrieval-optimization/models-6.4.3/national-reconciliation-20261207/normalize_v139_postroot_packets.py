#!/usr/bin/env python3
"""Independently verify V139 signed scoped routes and publishable receipt."""
import argparse,collections,functools,gzip,json,os,re,sqlite3,zipfile,zlib
from pathlib import Path
from normalize_v125_postroot_first_packets import ET,LAT,SHA,canon,digest,load,once,require,sha
EN={'v139-postroot-exact.jsonl':'38a5f24a20cb7412049c98c89fb1e3bd5f19cea01c3ad65470474e2cc7293653'}
TEXT={'recurrence':'Récurrence.','indignity':'недостойное обращение, унижение','definitely':'определённо, с определённостью; точно'}
SLOTS={'indignity':2,'definitely':2}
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
 folder=n/'en-v139-postroot'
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
 child=n/'en-v139-postroot/v139-postroot-signed.json'
 require(digest(child)=='dcceeddf04d19787b95a184e7503767e147a0a34f4123fb7ca202ab1a4eb9add','EN signed child packet drift')
 c=json.loads(child.read_bytes())
 require(c['proof_and_new_route_rows']==[r for _,r,_ in en],'EN proof packet differs from canonical rows')
 ex={(l,x['scope']):x for l,y in c['lanes'].items() for x in y}
 acc=collections.defaultdict(list);holds=collections.Counter()
 by={}
 for lane in ('less','cond'):
  fp=n/f'active-handoff-v138/{lane}'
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
   aa=[et[k0][i]for k0,i in (('memberships',r.get('archive_scope',r['scope'])),('senses',r['sense']),('lexemes',r['lexeme']))]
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
 de=n/'de-v139-postroot'; pp=de/'v139-de-son-existing-child.json'
 require(digest(pp)=='70ac212f6f22fd2eabd80cc8e1b94e73f1d6ad2578b41b616dda049ad87faf50','German exact route plan drift')
 dc=json.loads(pp.read_text())
 require(dc['expected_v138_db_sha256']==c['expected_v138_db_sha256'],'independent existing-child plans have different actual base')
 for lane,y in dc['lanes'].items():
  require(len(y)==3 and {x['target_anchor_scope']for x in y}=={'et11:membership:10908'},'not exact German physical parent')
 require(all(len(y)==1 for y in c['lanes'].values()),'English existing-parent roster changed')
 both=dict(schema='stage643-owner-existing-child-v1',expected_v138_db_sha256=dc['expected_v138_db_sha256'],
  lanes={l:sorted(dc['lanes'][l]+c['lanes'][l],key=lambda t:(t['language'],t['scope'])) for l in dc['lanes']})
 (out.parent/'v139-verified-existing-children.json').write_text(canon(both)+'\n')
 ru=n/'ru-v139-postroot'
 rp=ru/'v138-ru-struct-exact-helpful-and-held.jsonl'
 held=load(rp,'99d1dcb403e782ff5ebbd0ed49675d520a47c2c89906ca2618b9a1f6a19e6d4f')
 dbpath=n/'v107-original-cache/ru-original-lexical-cache.sqlite'
 require(digest(dbpath)=='667d8297eead4114b31d3776807bac31ca5e7479aebf8ac6b1b64f3fcef3fd68','pinned Russian cache drift')
 cs2=sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for r,h in held:
  l=r['lane'];fp=n/f'active-handoff-v138/{l}';mt=fp/f'{l}-model-census.jsonl.gz'
  z=r['current_model_preimage'];raw0=next(__import__('itertools').islice(gzip.open(mt,'rb'),z['row']-1,z['row']))
  require(sha(raw0.rstrip(b"\r\n"))==z['sha256'] and json.loads(raw0)==z['value'],'preimage model census mismatch')
  row,=[x for x in r['checks'] if x['status']=='resolved_exact_helpful_lexical_historic_formation']
  a=row['anchor'];ss=row['raw'];s='et11:membership:11361';si='et11:sense:11361';lid='et11:lexeme:11361';q=r['active_model']
  ar=et['memberships'][s][0];require(ar['status']=='working_included' and et['senses'][si][0]['gloss']=='constructive (helpful)' and a['lexeme']==lid,
      'Russian exact archived helpful sense changed')
  f=fp/f'{l}-approved-lexeme-frequency-intervals.jsonl.gz'
  w,=[k for k in map(json.loads,gzip.open(f,'rb')) if k['lexeme']==lid]
  require(a['word']==w['word']=='конструктивный' and a['F']==w['F'] and dict(model=q,scope=s,sense=si)in w['live_scopes'],
    'closed active formation proposal does not identify exact archived scope')
  k,bb=once(cs2,'select sha256,body_z from raw where line=? and word=? and pos=?',(ss['line'],a['word'],'adj'));bb=zlib.decompress(bb)
  require(k==sha(bb)==ss['sha256_excluding_line_ending'] and json.loads(bb)['senses'][0]['glosses']==['constructive (helpful)'] and row['reading_slot']==0,
    'not the original specific nontechnical reading')
  acc[l].append(dict(scope=s,lexeme=lid,sense=si,word=a['word'],language='ru',old_model=q,new_model='stage643:model:struct:ru:latin-pivot:constructivus',
    expected_F=a['F'],expected_typed_frequency=a['typed_frequency'],proof_sha256=h,branch='constructivus',source_class='Russian_historical_lexicography_and_TLFi_exact_helpful_reading'))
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
