#!/usr/bin/env python3
"""Verify second exact independent prefix-split source batch against approved corpora."""
import argparse,collections,functools,gzip,json,os,re,sqlite3,zipfile,zlib
from pathlib import Path
from normalize_v125_postroot_first_packets import ET,LAT,SHA,canon,digest,load,once,require,sha
EN={'v131-son-exact.jsonl':'bde25c55218a8adc478b29a0ac29b8bdbba37de9981eac1637cba1a9ca8a3b6a'}
TEXT={'dissonance':'несозвучие, диссонанс','dissonant':'диссонантный, несозвучный','resonant':'звучащий с отзвуком'}
SLOTS={}
DE={'next-trad':('6a20c4fcc9e0eaa70606ab231873cc3e00deb6e42de85a17403b20b8120c244f','fe6b2466c0acc0576d4ca9ac7e6a030c724bfcaf022937ddd52d7bd6460afa03','ec7006a40a70e9f9c1275a0a1510b3d27137a9d2957774146bf1713c5f8459ef','db690077210464cbdd735533ba6b03dc694431a1e2eca2a65eb70da7e783a88e',13)}
RU='4fcf8373d67f17321e9f5cf5de10401cd3b8dbf1d44c2f032d6ce9fbcf322409'
KEEP_RU={'реагировать','реагирование','декламировать','транскрибировать','транскрибирование','реактивный'}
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
 folder=n/'en-v131-son-and-serial'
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
 acc=collections.defaultdict(list);holds=collections.Counter()
 by={}
 for lane in ('less','cond'):
  fp=n/f'active-handoff-v130/{lane}'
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
  if r['word'] in {'resonate','consonance'}:
   require(r['old_model'].startswith('stage643:model:son:en:prefix:'),'unexpected historic -nt branch')
   holds[(r['lane'],'existing_child_or_ambiguous_inflection')]+=1
   continue
  checked=[x for x in r['independent_online_primary']if x['body_sha256']]
  require(checked,'no pinned original publisher source')
  for x in checked:
   require(digest(folder/(x['documentary_locator']+'.html'))==x['body_sha256'],'published English linguistic source drift')
  if fn=='v126-serial-sidecar.jsonl':
   require((r['lane'],r['parent_scope'],r['proposed_model'])in accepted_parent and r['classification']=='same_postroot_model_later_extension','serial parent unsupported')
   d,h=raw(r['word'],r['pos'],r['original_line'])
   require(h==r['raw_sha256'] and any(s['id']==r['exact_reading'] and not s.get('form_of') and not s.get('alt_of') for s in d['senses']),'later formative read scope differs')
   if r['word']=='correctionless':
    require(r['full_native_formation']=='correction + -less' and 'correction' in d['etymology_text'],'correctionless original donor differs')
   else:
    require(r['word']=='substantial' and r['pos']=='noun' and r['scope']=='et11:membership:11150' and et['memberships'][r['scope']][0]['status']=='working_included','semantic or POS ambiguity unresolved')
  else:
   st=r['result'];require(st.startswith('confirmed_split_model') and r['archive_pin']==ET and not r['target_exists'] and r['do_not_migrate_bare_typed_external_automatically'],'expanded fresh use')
   aa=[et[k0][i]for k0,i in (('memberships',r.get('archive_scope',r['scope'])),('senses',r['sense']),('lexemes',r['lexeme']))]
   require([x[1]for x in aa]==r['archive_rows_sha256']and aa[0][0]['status']=='working_included'and aa[1][0]['gloss']==r['gloss'],'exact EN archived identity moved')
   d,h=raw(r['word'],r['pos'],r['source_original']['line']);slots={s['id']:s for s in d['senses'] if 'id'in s}; z=[slots[i]for i in r['source_original']['slot_ids']]
   require(h==r['source_original']['sha256'] and bool(z) and all(not x.get('form_of')and not x.get('alt_of')for x in z),'EN exact source role missing')
   if st=='confirmed_split_model_exact_semantic_anchoring':
    require(len(z)==SLOTS.get(r['word'],1) and TEXT[r['word']]==r['gloss'] and bool(r['reason']),'independent translator scope misapplied')
   else:require(all(r['gloss']in x['glosses']for x in z),'unapproved English paraphrase')
  require(r['old_model']!=r['proposed_model'],'no classification change')
  acc[r['lane']].append(dict(scope=r['scope'],lexeme=r['lexeme'],sense=r['sense'],word=r['word'],language='en',old_model=r['old_model'],new_model=r['proposed_model'],
      expected_F=r['F'],proof_sha256=hh,branch=r['proposed_model'].rsplit(':',1)[-1],source_class='approved_edition_first_formative_or_exact_serial_parent'))
 ru=load(n/'ru-v131-postroot/v130-ru-postroot-exact.jsonl',RU)
 needed={}
 for r,_ in ru:
  for e in r['latin_originals']:
   require(needed.setdefault(e['id'],e)==e,'conflicting classical RU edition locus')
 with latin.open('rb') as f:
  for b in f:
   mt=re.match(br'<entryFree\b[^>]*\bid="([^"]+)"',b)
   if not mt or (x:=mt[1].decode()) not in needed:continue
   e=needed.pop(x)
   y=b.split(b'</entryFree>',1)[0]+b'</entryFree>'
   require(e['edition_sha256']==LAT and sha(y)==e['sha256'],'RU classical original identity changed')
 require(not needed,'RU classical source unresolved')
 for r,h in ru:
  q=r['prior'];lane=r['lane']
  require(r['anchors_unchanged_v130'] and r['rank_requires_exact_local_recompute'] and r['current_model_census']['model']==q['model'],'unproven RU donor branch')
  for u in r['proposed_exact_scopes']:
   if u['suggested_distinct_exact_model'] is None:holds[(lane,'ru')]+=1;continue
   if u['word'] in KEEP_RU:
    # Preserve the prefix-based base route if no independent root-adjacent
    # formative is shown. Occupation and action nouns still partition.
    holds[(lane,'ru_preserve_base')]+=1
    continue
   if u['membership'].startswith('s642:'):
    t=u['live_source_fields']['source']['published_binding'];v=u['live_source_fields']['source']['intake_identity']
    require((t['id'],t['lexeme_id'],t['sense_id'],t['word'],t['parent_word'])==(u['membership'],u['lexeme'],u['sense'],u['word'],'транскрипция')
      and v['decision_id']==t['decision_id']and not v['production'],'serial Russian 6.4.2 source scope')
   else:
    a=et['memberships'][u['membership']][0];s=et['senses'][u['sense']][0];l=et['lexemes'][u['lexeme']][0]
    require((a['status'],a['sense_id'],a['lexeme_id'],s['gloss'],l['lemma_candidate'])==('working_included',u['sense'],u['lexeme'],u['gloss'],u['word']) and bool(u['archived_formal_chain']),'archived RU scope mismatch')
   acc[lane].append(dict(scope=u['membership'],lexeme=u['lexeme'],sense=u['sense'],word=u['word'],language='ru',old_model=q['model'],new_model=u['suggested_distinct_exact_model'],
       expected_F=u['f'],expected_typed_frequency=bool(u['typed_frequency']),expected_membership_sha256=u['membership_hash'],proof_sha256=h,
       branch=u['documented_postroot_lexical_pivot'],source_class='reviewed_exact_russian_archival_donor'))
 for group,(rawpin,pin,lpin,cpin,num) in DE.items():
  dp=n/'de-v126-prefix-suffix-more'/group
  rp=dp/'raw-pins.json'
  require(digest(rp)==rawpin,'German publisher proof index drift '+group)
  for k,h in json.loads(rp.read_text()).items():
   require(digest(dp/h['file'])==h['raw_sha256'],'German original printed page changed')
  p0=dp/(group+'-normalized-v129-preimages.json')
  require(digest(p0)==pin,'German exact proposed seals drift')
  dz=json.loads(p0.read_text())
  for lane,rs in dz['lanes'].items():
   pf=dp/f'{lane}-final-proofs.jsonl'
   proofs={h:x for x,h in load(pf,lpin if lane=='less' else cpin)}
   for r in rs:
    x=proofs[r['proof_sha256']]
    require(len(rs)==num and x['lane']==lane and all(x[k]==r[k]for k in ('scope','lexeme','sense','word')) and x['authorities'],'German confirmed scope missing')
    if not x['frozen_head_candidates']:
     require(r['scope'].startswith('et11:') and et['memberships'][r['scope']][0]['status']=='working_included' and et['senses'][r['sense']][0]['gloss']==x['active_gloss'],
       'DE without frozen role requires exact independent printed source and original admitted sense')
    acc[lane].append(r)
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
