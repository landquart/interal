#!/usr/bin/env python3
"""Independently verify V137 signed scoped routes and publishable receipt."""
import argparse,collections,functools,gzip,json,os,re,sqlite3,zipfile,zlib
from pathlib import Path
from normalize_v125_postroot_first_packets import ET,LAT,SHA,canon,digest,load,once,require,sha
EN={'v143-postroot-exact.jsonl':'30b579dd688e6a3af37f790494ebdf8aa552474324c3b4b18bd299b0c80d4978'}
TEXT={'commotion': 'A state of turbulent motion.', 'transaction': 'The act of conducting or carrying out (business, negotiations, plans).', 'predecessor': 'One who precedes; one who has preceded another in any state, position, office, etc.; one whom another follows or comes after, in any office or position.', 'accretion': 'Increase by natural growth, especially the gradual increase of organic bodies by the internal addition of matter; organic growth; also, the amount of such growth.', 'excursion': 'A brief recreational trip; a journey out of the usual way.', 'discourse': 'Verbal exchange, conversation.', 'confluence': 'The act of combining that occurs where two rivers meet.', 'informal': 'Not formal or ceremonious.', 'regression': 'An action of regressing, a return to a previous state.', 'congress': 'A formal gathering or assembly of persons; a conference held to discuss or decide on a specific question.', 'illumination': 'освещение', 'remembrance': 'The act of remembering; a holding in mind, or bringing to mind; recollection.', 'commemoration': 'The act of commemorating; an observance or celebration to honor the memory of some person or event.', 'premonition': 'A clairvoyant or clairaudient experience, such as a dream, which resonates with some event in the future.', 'innumerable': 'Not capable of being counted, enumerated, or numbered.', 'disposition': 'расположение, размещение (в каком-либо порядке); расстановка; положение', 'insoluble': 'That cannot be dissolved.', 'aspect': 'The way something appears when considered from a certain point of view.', 'prospect': 'The region which the eye overlooks at one time; a view; a scene; an outlook.', 'contagious': 'Easily transmitted to others.', 'resection': 'To excise part or all of a tissue or organ.'}
SLOTS={'commotion': 1, 'transaction': 1, 'predecessor': 1, 'accretion': 1, 'excursion': 1, 'discourse': 1, 'confluence': 3, 'informal': 1, 'regression': 1, 'congress': 1, 'illumination': 1, 'remembrance': 1, 'commemoration': 1, 'premonition': 1, 'innumerable': 1, 'disposition': 5, 'insoluble': 1, 'aspect': 1, 'prospect': 1, 'contagious': 1, 'resection': 1}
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
 folder=n/'en-v143-postroot'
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
 child=n/'en-v143-postroot/v143-postroot-signed-final.json'
 require(digest(child)=='18018dbba3309b5669c1dce7d56dadb128effd162321ecddb3fa86548a4c38c1','EN signed child packet drift')
 c=json.loads(child.read_bytes())
 require(c['proof_and_new_route_rows']==[r for _,r,_ in en],'EN proof packet differs from canonical rows')
 ex={(l,x['scope']):x for l,y in c['lanes'].items() for x in y}
 acc=collections.defaultdict(list);holds=collections.Counter()
 by={}
 for lane in ('less','cond'):
  fp=n/f'active-handoff-v142/{lane}'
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
 ru=n/'ru-v143-postroot'
 rr=[]
 for name,pin in [('v142-ru-recreatio-exact-3133-3136.jsonl','2bf6f893a719c84d60a0ec426f83af32f8c736728c2eeb8a2d5228ba1232573f'),
    ('v142-ru-restrictio-exact-11267-hold-11268.jsonl','7799e188d7d24722cbad2766436694c9d5a99256fc23e5e6b7c2e6068dd804ea')]:
  rs=load(ru/name,pin);require([r['lane']for r,_ in rs]==['less','cond'],'Russian lane evidence missing');rr+=rs
 lat=latin.read_bytes();printed={}
 for k in ('n40648','n41430'):
  mm=re.search(rb'<entryFree[^>]+id="'+k.encode()+rb'"[^>]*>.*?</entryFree>',lat,re.S)
  require(mm is not None,'Russian anchor lacks pinned Latin entry')
  printed[k]=sha(mm.group())
 for r,h in rr:
  l=r['lane'];kind0=r['proposed_formative'];require(kind0 in {'recreatio','restrictio'} and r['no_new_admission_or_freq_or_rank_observation'],'precise evidence type drift')
  f=n/f'active-handoff-v142/{l}'/f'{l}-model-census.jsonl.gz'
  z=r['current_model_preimage'];raw0=next(__import__('itertools').islice(gzip.open(f,'rb'),z['row']-1,z['row']))
  require(sha(raw0.rstrip(b"\r\n"))==z['sha256'] and json.loads(raw0)==z['value'],'preimage model census mismatch')
  require(r['membership_count']==len(r['exact_scopes'])==(2 if kind0=='recreatio' else 1),'wrong accepted exact scope count')
  k0='n40648'if kind0=='recreatio'else 'n41430'
  require(any(x['id']==k0 and x['entry_sha256']==printed[k0] and x['edition_sha256']==LAT for x in r['latin_originals']),'core classical physical proof mismatch')
  for x in r['exact_scopes']:
   xs=x['exact_archive_membership']['row'];s,si=x['exact_archive_membership']['row']['id'],xs['sense_id']
   require(s in {'et11:membership:3133','et11:membership:3136','et11:membership:11267'},'unproved scope')
   for k,idx in [('membership',s),('sense',si)]:
    v,w=et[k+'s'][idx];p=x['exact_archive_'+k]
    require(p['row']==v and p['row_sha256']==w,'archived RU scope proof changed')
   a,=[q for q in z['value']['documented_candidates'] if q['lexeme']==xs['lexeme_id']]
   require(a['word'] in {'рекреация','рекреационный','рестрикция'},'outside exact Russian forms')
   acc[l].append(dict(scope=s,lexeme=a['lexeme'],sense=si,word=a['word'],language='ru',old_model=r['current_model'],new_model=r['suggested_distinct_exact_model'],
    expected_F=a['F'],expected_typed_frequency=a['typed_frequency'],proof_sha256=h,branch=kind0,source_class='Scoped_original_Russian_primary_loan_and_serial_formation'))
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
