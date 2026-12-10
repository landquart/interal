#!/usr/bin/env python3
"""Contrast all recorded Russian head readings, without DB or frequency writes."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip,hashlib,json,re,sqlite3,sys,unicodedata

P='stage643:model:pon:ru:'
OLD=P+'prefix:together:con'
FAM='et11:family:pon'
LO='композитор'
PAIR=(('et11:membership:9222',P+'latin-pivot:componens','компонент','present_participial_-nt-'),
      ('et11:membership:9223',P+'latin-pivot:compositio','композиция','action_or_result_noun_-tio'))
ARCH_SCOPE='et11:membership:9231'
LEX='et11:lexeme:9231'
F=55.65300519442191
EDGE=['external',LO,F,F]
RANKS=('stage643_model_rank','stage643_working_rank')
A=('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition')
PIN=(('aef5af12b0082804c37498a17e7a149859196d436849075a27fb80411a4b064f','c8d81a6d8ffd5d611cb2c812848d608fa6c6c1bac9712a516e0a514c69cf5ab4'),
     ('8d07012ec1c586ac22234e8d4a7a038dcab5007650abaef95d84c66868cb9432','72d807d9450ec64fb2c152a8017e0346919897dbc6a1d675681da35b08f3d292'),
     ('8d07012ec1c586ac22234e8d4a7a038dcab5007650abaef95d84c66868cb9432','72d807d9450ec64fb2c152a8017e0346919897dbc6a1d675681da35b08f3d292'))
MODELS=(P+'latin-pivot:positio',P+'prefix:apart:dis',P+'prefix:forward:pro',P+'prefix:out:ex',
        P+'latin-pivot:componens',P+'latin-pivot:compositio',P+'latin-pivot:opponens',P+'latin-pivot:oppositio')
OWNER='c6f55b11213d70f43d395ba240a2b0ca52037cc38fba4c75a6b0e2c6d0b67db2'
LIT='a9b41636e741ddb834a2bb80de6c1773b12769864a9e43b963de7a111c08f062'
SRC=(('86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e',443260,8049,'23de09fbfdc2b40541aefca6e090b029e94229a1f5ea927b6f2f8a85a295f7a5',
      [['composer (author of music)']]),
     ('98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',2737018,184180,'2a8a112c5dfa795de3fa1efa3f585f1c9f4cb8751f429b5d9bb01f5f128f2706',
      [['сочинитель музыки'],['спец. составитель шахматных или шашечных задач и этюдов']]))
EDITORIAL={
 'latin_agent':{'lemma':'compositor','formative':'agent_-tor','direct_donor':'compono','url':'https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n9658/'},
 'latin_action_result':{'lemma':'compositio','formative':'action_or_result_-tio','direct_donor':'compono','url':'https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n9655/'},
 'latin_participial_base':{'lemma':'componens','formative':'present_participle_-nt','direct_donor':'compono','url':'https://thrax.mpiwg-berlin.mpg.de/mpiwg-mpdl-cms-web/lt/GetDictionaryEntries?language=lat&outputFormat=html&outputType=dictFull&outputType=morphCompact&query=componere&queryDisplay=componere'},
 'russian_historical':{'url':'https://rus-yaz.niv.ru/doc/etymological-dictionary/fc/slovar-202-10.htm','document':'Vasmer, Etymological Dictionary, композитор','transport':'Polish kompozytor via Italian compositore, ultimately Latin compositor'},
 'italian_editorial':{'url':'https://www.treccani.it/vocabolario/compositore/','document':'Treccani, compositore','transport':'compositore from Latin compositor, a derivative of componere'},
 'polish_editorial':{'url':'https://wsjp.pl/haslo/podglad/42853/kompozytor','document':'WSJP PAN, kompozytor','transport':'kompozytor from Latin compositor'},
 'russian_recipient_both_senses':{'url':'https://st.storeland.ru/7/2297/805/memories.pdf#page=36','edition_catalog':'https://rusneb.ru/catalog/000201_000064_BJVVV1027028/','document':'Lehin & Petrov 1952, 7th ed., entry reproduced in chess memoir p.36','both_senses_one_etymology':'Latin compositor: author of music; author of chess/checkers problems or studies','citation_status':'historical dictionary entry as quoted in the linked memoir, not directly opened original page'},
}
def ck(x,msg):
 if not x:raise ValueError(msg)
def h(x):return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
def q(c,x,ar=()):return c.execute(x,ar).fetchall()
def cell(c,t,wh,ar):
 r=q(c,f'SELECT payload FROM {t} WHERE {wh}',ar)
 ck(len(r)==1,f'not_one_exact_row:{t}')
 return r[0][0]
def norm(s):return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(ch)).strip()
def db(path):return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def source(inp):
 path,spec=inp
 pin,n,loc,linehash,slots=spec
 with Path(path).open('rb') as f:ck(hashlib.file_digest(f,'sha256').hexdigest()==pin,'frozen native dictionary SHA')
 # Read and normalize the actual top-level head of every original record;
 # only if the schema puts word first may we bypass decoding other fields.
 first=re.compile(rb'^\s*\{\s*"word"\s*:\s*("(?:[^"\\]|\\.)*")')
 matches=[];others={}
 for i,b in enumerate(gzip.open(path,'rb'),1):
  a=first.match(b)
  if a:
   if norm(json.loads(a.group(1)))!=LO:continue
   j=json.loads(b)
  else:j=json.loads(b)
  if norm(j.get('word',''))!=LO:continue
  if j.get('lang_code')!='ru':
   k=str(j.get('lang_code'));others[k]=others.get(k,0)+1;continue
  matches.append((i,h(b.rstrip(b'\r\n')),j))
 ck(i==n and len(matches)==1 and matches[0][:2]==(loc,linehash),'original full bare head homonym census')
 _,_,j=matches[0]
 ck(j['word']==LO and j['pos']=='noun' and not j.get('etymology_number') and
    [s.get('glosses') for s in j['senses']]==slots and all(not(s.get('alt_of') or s.get('form_of')) for s in j['senses']),
    'extra Russian POS/homonym/reading')
 etym=j.get('etymology_texts') or [j.get('etymology_text')]
 ck(len(etym)==1 and etym[0] and 'compositor' in etym[0] and 'compositio ' not in etym[0]
    and 'componens' not in etym[0] and ('componere' in etym[0] if loc==184180 else 'Borrowed from Latin' in etym[0]),'exact common native donor')
 return dict(source_sha256=pin,rows=n,line=loc,line_sha256=linehash,pos='noun',head=LO,etymology=etym[0],
             non_russian_head_rows_not_joined=others,documented_readings=[dict(slot=k,gloss=s,contrast='Latin agent -tor, not -tio or -nt') for k,s in enumerate(slots)])
def compile(c,census):
 ck([(z['source_sha256'],z['rows'],z['line'],z['line_sha256']) for z in census]==[x[:4] for x in SRC],'both exact documented source views required')
 for z, inpin in zip(census,SRC,strict=True):
  ck(z['head']==LO and z['pos']=='noun' and 'compositor' in z['etymology'] and
     [u['gloss'] for u in z['documented_readings']]==inpin[4] and
     [u['slot'] for u in z['documented_readings']]==list(range(len(inpin[4]))),
     'source head, shared etymology or sense inventory changed')
 owner=cell(c,'stage643_owner_postroot_model_split','legacy_model=?',(OLD,))
 ck(h(owner)==OWNER,'owner_event_checksum')
 d=json.loads(owner);outside=d['unassigned_old_external']
 x=outside['archived_exclusion_decision']
 ck(d['authority']=='user_direct_correction' and d['authoritative_owner_rule']=='shared_prefix_not_sufficient_when_root_adjacent_formative_differs'
    and d['no_broad_prefix_alias'] and d['exact_scope_lookup']=={s:m for s,m,_,_ in PAIR}
    and {'et11:membership:'+k for k in d['original_membership_payloads']}==d['exact_scope_lookup'].keys() and outside['status']=='retain_unassigned_bare_comparator_no_cross_branch_transfer'
    and outside['rank_global_or_recorded_certificate_not_inferred'] and outside['exact_agent_proof']['donor']=='compositor'
    and outside['exact_agent_proof']['no_new_membership'] and outside['bare_original_comparator']['current_F_upper']==F
    and outside['bare_original_comparator']['ref']==LO and outside['bare_original_comparator']['admissibility_not_inferred']
    and outside['bare_original_comparator']['unmerged_rank_identity'] and
    x['row']['membership_id']==ARCH_SCOPE and x['row']['exclusion_class']=='provisional_form_screen'
    and x['row']['working_decision']=='excluded_from_working_register','exact owner + provisional exclusion policy')
 literal=cell(c,'stage643_v29_russian_scoped_literal_evidence','model=? AND ordinal=0 AND source_line=8049 AND sense_slot=0',(OLD,))
 j=json.loads(literal)
 ck(h(literal)==LIT and j['word']==LO and j['rank_context']==EDGE and not j['membership_admitted'] and
    not j['rank_mutated'] and not j['frequency_changed'] and j['source']['raw_sha256']==census[0]['line_sha256'],'pinned literal sense joins exact original comparison only')
 ck(set(m for m, in q(c,'SELECT id FROM model WHERE family=? AND language=?',(FAM,'ru')))==set(MODELS),'exact current RU PON model registry drift')
 ck(not q(c,'SELECT id FROM model WHERE id=?',(OLD,)) and not q(c,'SELECT membership_id FROM binding WHERE model_id=?',(OLD,)),'retired legacy parent reappeared')
 ck(q(c,'SELECT kind,id,lexeme_id FROM ipm_scope WHERE lexeme_id=?',(LEX,))==[('archive',ARCH_SCOPE,LEX)] and
    not q(c,'SELECT id FROM membership WHERE id=? OR lexeme_id=?',(ARCH_SCOPE,LEX)) and
    not q(c,'SELECT scope FROM suspended_experimental_binding WHERE scope=?',(ARCH_SCOPE,)) and
    not q(c,'SELECT id FROM lexical_identity WHERE language=? AND word=?',('ru',LO)),'archived composer no longer a frozen unaffiliated head')
 ck(q(c,'SELECT id,F_lower,F_upper FROM ipm_lexeme WHERE language=? AND word=?',('ru',LO))==[(LEX,0.,F)],'bare-head interval drift')
 for t in ('stage643_owner_postroot_batch_model_split','stage643_owner_postroot_batch_model_split_history'):
  ck(not q(c,f'SELECT payload FROM {t} WHERE legacy_model=?',(OLD,)),'newer owner event on original parent')
 sp=q(c,'SELECT source_id,lower_ipm,upper_ipm,state,payload FROM ipm_spelling WHERE language=? AND word=? ORDER BY source_id',('ru',LO))
 ck(len(sp)==3 and all(a==0 and state=='spelling_aggregate_not_lexeme' and json.loads(z)['IPM']==[a,b] and
    not json.loads(z)['variant_rows'] for _,a,b,state,z in sp),'archived source observation drift')
 rows=[];locked={}
 for i,t in enumerate(RANKS):
  ck(not q(c,f'SELECT model FROM {t} WHERE model=?',(OLD,)) and not q(c,'SELECT model FROM stage643_current_recorded_pool WHERE rank_table=? AND model=?',(t,OLD)),'retired rank reappeared')
  pin={}
  for table,a in zip(A,PIN,strict=True):
   raw=cell(c,table,'rank_table=? AND model=?',(t,OLD));o=json.loads(raw)
   ck(h(raw)==a[i] and o['recorded_competitors']==[EDGE] and not o['global_certified'],'original full single-rival archive roster')
   pin[table]=h(raw)
  ar,ap=map(json.loads,d['original_rank'][t])
  ck(ap['recorded_competitors']==[EDGE] and ar['open_external_competitors']==[[LO,F]] and not ar['open_internal_competitors'] and not ar['open_prior_competitors'] and
     {a['lexeme'] for a in ar['documented_candidates']}=={s.replace(':membership:',':lexeme:') for s,m,_,_ in PAIR},'original owner-event full roster drift')
  for s,m,word,form in PAIR:
   for tab in ('residual','direct_model_review','direct_preferred_model','stage643_v181_reconciled_census','stage643_v181_exact_donor_and_scope_proofs','stage643_v181_comparison_routes'):
    ck(not q(c,f'SELECT 1 FROM {tab} WHERE instr(payload,?)>0 LIMIT 1',('"'+m+'"',)),f'live_held_or_potential_scope:{tab}')
   ck(not q(c,'SELECT model_id FROM suspended_experimental_binding WHERE model_id IN (?,?)',(OLD,m)),'suspended legacy or child scope')
   b=q(c,"""SELECT m.id,m.lexeme_id,m.sense_id,i.word,b.F_lower,b.F_upper,b.typed_frequency FROM binding b
      JOIN membership m ON m.id=b.membership_id JOIN lexical_identity i ON i.id=m.lexeme_id WHERE b.model_id=?""",(m,))
   lex=s.replace(':membership:',':lexeme:');sense=s.replace(':membership:',':sense:')
   ck(len(b)==1 and b[0][:4]==(s,lex,sense,word),'child exact binding identity')
   _,_,_,_,lo,hi,typed=b[0]
   md=cell(c,'model','id=?',(m,));mrow=json.loads(md)
   ck(mrow['first_postroot_formative']==form and mrow['historical_superseded_model']==OLD and
      not mrow['proof']['open_competitors'] and not mrow.get('unassigned_intake_competitors'),'child root-adjacent formative identity')
   rawr=cell(c,t,'model=?',(m,));rawp=cell(c,'stage643_current_recorded_pool','rank_table=? AND model=?',(t,m))
   r,p=json.loads(rawr),json.loads(rawp)
   ck(r['new_or_changed_model_competitor_coverage_requires_recheck'] and
      r['strict_representative_within_documented_and_recorded_residual_pool'] is None and p['strict_recorded_representative'] is None
      and not any(r[k] for k in ('open_internal_competitors','open_external_competitors','open_prior_competitors','coverage_complete','global_certified'))
      and not any(p[k] for k in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors','coverage_complete','global_certified'))
      and p['status']=='coverage_recheck_required' and r['documented_representative']==p['documented_representative']==lex
      and r['possible_documented_representatives']==p['possible_documented_representatives']==[lex] and
      r['documented_candidates']==[dict(F=[lo,hi],lexeme=lex,word=word,typed_frequency=bool(typed))]
      and r['frequency_bounds']==[lo,hi] and p['representative_F_lower']==lo and 0<lo<=hi<=100,'child exact current scoped rank')
   rows.append(dict(rank_table=t,model=m,winner=lex,F=[lo,hi],maximum_possible_F=None,exact_scope=s,
      original_archived_edge=EDGE,archived_edge_disposition='documented_ineligible_for_this_exact_root_adjacent_formative_only',
      edge_kept_unassigned=True,edge_frequency_unchanged=True,archive_pins=pin,
      owner_event_sha256=OWNER,negative_route_formative=form,rank_payload_sha256=h(rawr),
      current_recorded_pool_sha256=h(rawp),model_payload_sha256=h(md)))
 ck(len(rows)==4,'two exact models x two rank projections')
 return dict(models=rows,recorded_native_bare_head_census=census,current_pon_ru_registry=list(MODELS),literal_v29_payload_sha256=LIT,
             archived_scope_decision=x,unchanged_archived_bare_frequency=[dict(source=s,lower=a,upper=b,state=d,payload_sha256=h(z)) for s,a,b,d,z in sp],
             editorial_sources=EDITORIAL,no_global_exclusion=True,global_certified=False,
             scope='exact Russian bare-head archive eligibility for two named successors only; preserved under -tor documentary contention outside both subsets')
if __name__=='__main__':
    ck(len(sys.argv) in (4,5),'usage: compile.py INPUT.sqlite RU-SUBSET.gz RU-NATIVE.gz [PROOF.json]')
    with ProcessPoolExecutor(2) as pool:census=list(pool.map(source,zip(sys.argv[2:4],SRC,strict=True)))
    with db(sys.argv[1]) as c:
        c.execute('PRAGMA query_only=ON'); result=compile(c,census)
    s=json.dumps(result,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2)+'\n'
    if len(sys.argv)==5:
        with Path(sys.argv[4]).open('x') as out:out.write(s)
    else:print(s,end='')
