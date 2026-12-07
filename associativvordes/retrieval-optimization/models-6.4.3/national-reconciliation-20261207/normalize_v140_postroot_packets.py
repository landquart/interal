#!/usr/bin/env python3
"""Independently verify V137 signed scoped routes and publishable receipt."""
import argparse,collections,functools,gzip,json,os,re,sqlite3,zipfile,zlib
from pathlib import Path
from normalize_v125_postroot_first_packets import ET,LAT,SHA,canon,digest,load,once,require,sha
EN={'v140-postroot-exact.jsonl':'668d716435ff1fb6773decfe796f8aadeb8b3fee3e52099546b64dbdefa592c3'}
TEXT={'convent': 'A religious community whose members live under strict observation of religious rules and self-imposed vows.', 'conventicle': 'A secret, unauthorized or illegal religious meeting.', 'coven': 'A nunnery, a convent.', 'covenant': 'заключать договор, соглашение', 'inquisitive': 'Eager to acquire knowledge; acquisitive.', 'inquisitor': 'A person who inquires, especially searchingly or ruthlessly.', 'attraction': 'The tendency to attract.', 'attractive': 'Causing attraction; having the quality of attracting by inherent force.', 'success': 'успех', 'successful': 'Resulting in success; assuring or promoting success; accomplishing what was proposed; having the desired effect.', 'evolution': 'A change of position.', 'evolutionary': 'Of or relating to the biological theory of evolution.', 'revolutionary': 'Of or pertaining to a revolution in government; tending to, or promoting, revolution', 'exclamation': 'Exclamation.', 'intense': 'Of feelings, thoughts, etc.: strongly focused; ardent, deep, earnest, passionate.', 'dementia': 'деменция'}
SLOTS={'convent': 1, 'conventicle': 1, 'coven': 1, 'covenant': 2, 'inquisitive': 1, 'inquisitor': 1, 'attraction': 3, 'attractive': 1, 'success': 2, 'successful': 1, 'evolution': 2, 'evolutionary': 1, 'revolutionary': 1, 'exclamation': 1, 'intense': 1, 'dementia': 1}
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
 folder=n/'en-v140-postroot'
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
 child=n/'en-v140-postroot/v140-postroot-signed.json'
 require(digest(child)=='8749be969e1971b8e098608530832c2d091d8760bee93bce10d6eb528cd0a8dd','EN signed child packet drift')
 c=json.loads(child.read_bytes())
 require(c['proof_and_new_route_rows']==[r for _,r,_ in en],'EN proof packet differs from canonical rows')
 ex={(l,x['scope']):x for l,y in c['lanes'].items() for x in y}
 acc=collections.defaultdict(list);holds=collections.Counter()
 by={}
 for lane in ('less','cond'):
  fp=n/f'active-handoff-v139/{lane}'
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
 de=n/'de-v140-postroot'; deplan=de/'v140-de-flex-vert.json'
 require(digest(deplan)=='75c75318bc81e3ab52957889093458c4144ed8b1fb9dae43fde11dae2afa3659','DE source plan drift')
 dc=json.loads(deplan.read_text())
 require(dc['expected_v139_db_sha256']==c['expected_v139_db_sha256'],'source lanes not exact shared checkpoint')
 gs=n/'v107-original-cache/de-original-lexical-cache.sqlite'
 require(digest(gs)==SHA['de'],'German physical cache drift')
 g=sqlite3.connect(gs.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for l,y in dc['lanes'].items():
  proofs={x['scope']:(x,sha(b.rstrip(b"\r\n"))) for b in (de/f'{l}-routes-proof.jsonl').open('rb') if (x:=json.loads(b))}
  require(len(y)==len(proofs)==3,'DE scoped proposal cardinality mismatch')
  for x in y:
   r,h=proofs[x['scope']]
   require(h==x['proof_sha256'] and x['sense']==r['sense'] and x['lexeme']==r['lexeme'] and x['new_model']==r['new_model'] and
      x['old_model']==r['current_model'] and r['not_membership_or_frequency_change'] and (r['exact_current_gloss']==et['senses'][x['sense']][0]['gloss'] or r['current_intake_coordinate'] is not None),'DE signed scope proof mismatch')
   d=r['raw_original_entry']; hh,bb=once(g,'select sha256,body_z from raw where line=? and word=? and pos=?',(d['line'],d['word'],d['pos']))
   require(hh==d['raw_sha256']==sha(zlib.decompress(bb)),'DE archived article pin differs')
   for p in r['original_sources'].values():require(digest(de/p['file'])==p['raw_sha256'],'German published evidence body drift')
   if x['word']=='Konversation':x=dict(x,branch='frequentative verbal stem in -āre/-ārī / Latin conversari')
   acc[l].append(x)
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
