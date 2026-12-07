#!/usr/bin/env python3
"""Verify second exact independent prefix-split source batch against approved corpora."""
import argparse,collections,functools,gzip,json,os,re,sqlite3,zipfile,zlib
from pathlib import Path
from normalize_v125_postroot_first_packets import ET,LAT,SHA,canon,digest,load,once,require,sha
EN={'v138-postroot-exact.jsonl':'dc5474e8224762d350b9bd30f094417e9140a169bf6d14245fe6496e1755cc8a'}
TEXT={'derision':'высмеивание, насмешка, осмеяние'}
SLOTS={}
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
 folder=n/'en-v138-postroot'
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
  fp=n/f'active-handoff-v137/{lane}'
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
 ru=n/'ru-v138-postroot'
 packet=ru/'v137-ru-reg-directio.jsonl'
 require(digest(ru/'shansky.pdf')=='8468a09ee5c1d76a5724b7400a4d7e31b530bc3d4a1dedc34df863d032696f40' and
   digest(ru/'bvk.pdf')=='65687f25624aaa97f1a17bfcb49823bb039d741e7e0d64eddb6860084f4db76f','printed source editions differ')
 locked=load(packet,'a53b2927121e506df03f15638c36afbbe87731fc53837ca76dc1c0fc14068084')
 require([r['lane']for r,_ in locked]==['less','cond'],'Russian lanes incomplete')
 lat=latin.read_bytes();printed={}
 for k in ('n14111','n14116','n14128'):
  m=re.search(rb'<entryFree[^>]+id="'+k.encode()+rb'"[^>]*>.*?</entryFree>',lat,re.S)
  require(m is not None,'Russian anchor lacks pinned Latin entry')
  printed[k]=sha(m.group())
 de=n/'de-v138-postroot'; pp=de/'v138-de-intensiv-existing-child.json'
 require(digest(pp)=='dfc75e2bb36a102390739f36e8d093a85beadc73b3ab18cc18ea1d517782de0a','German signed source packet drift')
 dp=json.loads(pp.read_text()); path=n/'v107-original-cache/de-original-lexical-cache.sqlite'
 require(digest(path)==SHA['de'],'German exact original cache drift')
 td=sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for r,h in locked:
  l=r['lane'];fp=n/f'active-handoff-v137/{l}'
  a=fp/f'{l}-approved-lexeme-frequency-intervals.jsonl.gz'
  ss=fp/f'{l}-model-census.jsonl.gz'
  rr=json.loads((fp/f'{l}-receipt.json').read_text())
  f0={k['lexeme']:k for b in gzip.open(a,'rb') if (k:=json.loads(b))['language']=='ru'}
  m0={k['model']:k for b in gzip.open(ss,'rb') if (k:=json.loads(b))['language']=='ru'}
  old=r['old_common_branch']
  require(r['current_model_census']==m0[old] and not m0[old]['records_still_open'] and r['no_database_mutation'] and r['all_active_exact_scopes_proposed'],'old Russian full scope changed')
  for x in r['latin_originals']:require(printed[x['id']]==x['sha256'] and x['edition_sha256']==LAT,'classical historical route pin differs')
  require(rr['database_sha256']==dp['expected_v137_db_sha256'][l],'independent plans refer to different DB lanes')
  for x in r['proposed_exact_scopes']:
   f=f0[x['lexeme']];s=x['membership'];m=x['suggested_distinct_exact_model']
   require(f['word']==x['word'] and f['F']==x['f'] and dict(model=old,scope=s,sense=x['sense'])in f['live_scopes'] and m not in m0 and
    x['gloss']==et['senses'][x['sense']][0]['gloss'] and et['memberships'][s][0]['status']=='working_included','Russian exact form and sense scope drift')
   acc[l].append(dict(scope=s,lexeme=x['lexeme'],sense=x['sense'],word=x['word'],language='ru',old_model=old,new_model=m,
     expected_F=x['f'],expected_membership_sha256=x['membership_hash'],expected_typed_frequency=bool(x['typed_frequency']),
     proof_sha256=h,branch=x['documented_postroot_lexical_pivot'],source_class='Russian_printed_etymology_and_exact_academic_historical_recipient'))
  pr={x['active_source_scope']:(x,hh) for x,hh in load(de/f'{l}-merge-proofs.jsonl','089e65c004f9b95cb46433187aff725565e6e1cc59c0930aa96f9e635c5f57c4')}
  require(len(pr)==len(dp['lanes'][l])==5,'German compound roster differs')
  for x in dp['lanes'][l]:
   p,hh=pr[x['scope']];g=p['frozen_exact_source']
   require(hh==x['proof_sha256'] and p['active_source_sense']==x['sense'] and p['active_target_scope']==x['target_anchor_scope']=='et11:membership:11867' and
     p['active_target_sense']==x['target_anchor_sense'] and p['frequency_and_admission_unchanged'],'compound scope not the exact submitted one')
   dg,bb=once(td,'select sha256,body_z from raw where line=? and word=? and pos=?',(g['line'],g['word'],g['pos']))
   require(dg==g['raw_sha256']==sha(zlib.decompress(bb)) and any('intensiv' in t.lower() for t in g['formation']),'exact native compound raw record differs')
   for j in p['exact_historical_sources'].values():require(digest(de/j['file'])==j['raw_sha256'],'published German study source drift')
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
