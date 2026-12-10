"""Audit exact DE donor matches independently from membership admission. Immutable."""
import sqlite3,json,hashlib,sys
from pathlib import Path
src=Path(sys.argv[1])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='4b138e86fb6c1d7ecd000f12a144363c4beb43d9eea24b4c1101072d3a98ca61'
D=sha(src)  # Outer apply enforces exact parent pins.
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
M='stage643:model:'
R=('stage643_model_rank','stage643_working_rank')
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census'
refs={
'Aktivator':('31518c4e6cdca874dea7e68cbcb74972d07d10744137b5f1ca747c9146bfb86f',1160899,3,'a421671966112b6bac837177bde43b31526c7c18c9917e3408210a83eccd339d','et11:family:ag','ag:de:iv',1565),
'Mirakelfrucht':('303aa09ec4a15c1790ea29ed17acd2002679496d949a50132126be573fb3fbfc',578819,0,'07c957a6df3be0b2f4fe051db62bcce9dc1ebeb4faa8215fffab6b68a3daf2f5','et11:family:mir','mir:de:latin-pivot:miraculum',7464),
'Datei':('7ad7a3e69aa55a455ace574f55d38749b791b266da2d25d065133698bdab37b5',70832,0,'031266c32ebb2c64aaaf99dcaa390b105bcc4d06759205494360955354e533e2','et11:family:da','da:de:latin-pivot:data',3412)}
def exact_no_admission(w):
 ans={}
 for t in ('membership','intake_identity','residual','owner_model_resolution'):
  r,q=c.execute("select sum(case when lower(json_extract(payload,'$.word'))=lower(?) then 1 else 0 end),sum(case when lower(payload) like ? then 1 else 0 end) from "+t,(w,'%\"'+w.casefold()+'\"%')).fetchone()
  assert not(r or q)
  ans[t]=[r or 0,q or 0]
 return ans
def parent(scope):
 k=f'et11:membership:{scope}'
 mid,lex,sense,lan,p0=c.execute('select b.model_id,m.lexeme_id,m.sense_id,m.language,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(k,)).fetchone()
 d=json.loads(p0)
 assert lan=='de' and d['authority']=='exact_confirmed_archive_scope' and d['documented_model']==mid
 return dict(model=mid,lexeme=lex,sense=sense,scope=k,SHA=H(p0),word=d['word'],gloss=d['gloss'],first=d['documented_first_component'])
out={}
for w,(cid,line,sl,body,fam,mdl,par) in refs.items():
 m=M+mdl;d,dh=p(T,'id=?',(cid,)); item=d['slots'][sl]
 assert d['family']==fam and d['reference']==w+'\tnoun' and item['source']==[S,line,sl,body,None] and not item.get('model') and item['status']=='undecided'
 b=parent(par);assert b['model']==m
 m0,mh=p('model','id=?',(m,))
 aliases=[(a,b0,st) for a,b0,st in c.execute("select name, tbl_name, sql from sqlite_master where type='table' and name in ('intake_identity','residual','membership','owner_model_resolution')")]
 # Preserve exact competitor scopes; none is a 6.4.2 admission merely because current rank can see it.
 ranked=[]
 for rt in R:
  z,zh=p('stage643_current_recorded_pool','rank_table=? AND model=?',(rt,m)); entry,=[t for t in z['recorded_competitors'] if t[1]==w+'\tnoun']
  ranked.append([rt,zh,entry,z['status']])
 rec=dict(exact_external_reference=d['reference'],source_reading=item['source'],census=cid,census_SHA=dh,recorded_legacy_edges=ranked,
          slot_glosses=item['glosses'],proven_existing_parent=b,existing_model_SHA=mh,no_exact_named_admission_matches=exact_no_admission(w),canonical_membership=None)
 if w=='Aktivator':
  h,hh=p('stage643_v100_exact_grad_habit_aktiv_manualis','model=? AND reference=? AND reading=?',(m,d['reference'],f'{S}:{line}:0'))
  assert h['classification']=='hold_exact_generic_aktivator_first_event_not_yet_proved' and not h['membership_admitted'] and d['slots'][0]['status']=='prior_exact_scope_hold'
  assert h['underlying_source']['physical_source_reading']['slot']['slot']==0 and 'Other three physical slots kept distinct' in h['underlying_source']['reason']
  assert b['word']=='aktivieren' and b['first']=='-iv'
  rec.update(article_proof_from_earlier_research=dict(authors='Viggo Andresen and Karl Häupl',edition='Funktions-Kieferorthopädie, Leipzig, 1936',printed_page=1,facsimile_pdf_page=7,
   prior_facsimile_SHA='0cbad007276fc0b00666ca6f8faed8f5fcae635a3d3e2c47bd08cc6a2ccd00a1',prior_recorded_extract='Treffender ist der Ausdruck Aktivator, da ja durch sie die Muskeltätigkeit und damit auch das Zirkulationssystem aktiviert wird.',
   independent_current_corroboration='https://www.deutsche-biographie.de/gnd1013083121.html', facsimile_not_locally_reextracted_here=True),
   decision='Positive documentary formation proposal for dental slot 3 only: existing -iv lineage via exact admitted aktivieren; never new whole-head membership, frequency, or clearing generic slot0.',scope_routing_proposal=m,do_not_touch_other_slots=[0,1,2],protected_generic_zero_slot_SHA=hh)
 if w=='Mirakelfrucht':
  h,hh=p('stage643_v23_shared_exact_morphology_cohorts','model=? AND reference=? AND reading=?',(m,d['reference'],'de-scoped-native:Mirakelfrucht'))
  assert h['exact_etymology_texts']=='Determinativkompositum der Substantive Mirakel und Frucht' and not h['membership_admitted']
  sc=item['conditional_formation'];pa,=sc['anchors'];assert pa['scope']==b['scope'] and pa['sha256']==b['SHA'] and sc['model']==m
  assert 'Heidekrautgewächs' in item['glosses'][0]
  rec.update(prior_formation_SHA=hh,decision='Positive formation of the attested botanical plant noun via retained German Mirakel, not a homonymous fruit material. Archived Heidekrautgewächs is an erroneous taxon field; preserve its exact raw ID and append a separately reviewed Sapotaceae gloss correction rather than silently overwrite. No admission authorized.',
   scope_routing_proposal=m,external_semantics=['https://www.boga.unibe.ch/der_garten/bluehende_pflanzenvielfalt/2023/index_ger.html','https://virtuelle-gaerten.uni-hohenheim.de/4DACTION/W_Init/HG_Taxon_de?TaxonID=1077542','https://www.duden.de/rechtschreibung/Mirakel'])
 if w=='Datei':
  z=[q[0] for q in c.execute("select id from model where language='de' and family=? order by id",(fam,))]
  assert z==[M+x for x in ('da:de:latin-pivot:data','da:de:latin-pivot:donum','da:de:latin-pivot:traditio')]
  rec.update(decision='Historical German analogical formation Daten → Datei patterned on Kartei established; do not identify the analogical clipping/replacement with an admitted inherited Latin data branch automatically. Need exact admissibility of the retained/split Dat- vs Daten and authoritative analogical model routing; no admitted Datei sense.',
    registered_family_keys=z,scope_routing_proposal=None,reference_sources=['https://ru.djvu.online/file/QuUyUs1QnWsw4','https://ids-pub.bsz-bw.de/files/7590/Henjum_Registriererei_Forscherei_und_Hypothetisiererei_2018.pdf#page=168'])
 out[w]=rec
pon='stage643:model:pon:de:prefix:together:con'; pc=parent(9154)
assert pc['word']=='komponieren' and pc['first']=='con-'
repl={}
for w in ('dekomponieren','durchkomponieren'):
 ref=w+'\tverb'
 r,raw=c.execute("select id,payload from "+T+" where json_extract(payload,'$.reference')=?", (ref,)).fetchone(); q=json.loads(raw)
 caps={}
 for rt in R:
  row,rh=p('stage643_current_recorded_pool','rank_table=? AND model=?',(rt,pon)); k,=[x for x in row['recorded_competitors'] if x[1]==ref];caps[rt]=[rh,k,row['representative_F_lower']]
 if w=='dekomponieren':
  z,=q['slots']; assert z['model']==pon
  e,eh=p('stage643_national_competitor_evidence','reference=? AND model=?',(ref,pon)) if 'model' in [u[1] for u in c.execute('pragma table_info(stage643_national_competitor_evidence)')] else (None,None)
  repl[w]=dict(census=r,census_SHA=H(raw),internal_indexes=caps,existing_first_component=pc,
   documentary_competing_immediate_routes=['German de- + komponieren (frozen dictionary)', 'Medieval Latin decomponere from Latin componere (Duden 1977, printed p.503)'],
   permissible_other_carrier_proved=False,both_routes_retain_earlier_con_event=True,
   printed_source='https://ru.djvu.online/file/QuUyUs1QnWsw4',hold_unchanged=True)
 else:
  assert not q['slots']
  repl[w]=dict(census=r,census_SHA=H(raw),internal_indexes=caps,existing_first_component=pc,
   comparative_source='https://www.duden.de/rechtschreibung/durchkomponieren', positive_national_scope='musical continuous setting',
   permissible_other_carrier_proved=False,hold_unchanged=True)
print(json.dumps(dict(schema='interal-d282-de-formation-three-exact-gates-plus-pon/1',source_sqlite_sha256=D,cases=out,PON_fallback=repl,membership_changes=0,formation_DB_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
