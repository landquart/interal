"""Reproducible whole-R19 type routing with a separately adjudicated semantic subset, not mass lexical acceptance."""
import json,re,sqlite3,sys,gzip,hashlib,collections,urllib.parse
from pathlib import Path
from r21_screen_work import F,T,values,calc,dist,norm,L,H
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
M={
'02958343-n':('auto',['auto','Auto','auto','auto','auto','авто'],'легковой автомобиль, не автоматический режим и не судебное постановление', '154-N-165023'),
'03467517-n':('guitarra',['guitar','Gitarre','guitare','guitarra','chitarra','гитара'],'гитара как щипковый струнный инструмент', '9768-N-121434'),
'05331404-n':('prostata',['prostate','Prostata','prostate','próstata','prostata','простата'],'предстательная железа, не заболевание органа','9535-N-120447'),
'05521636-n':('vulva',['vulva','Vulva','vulve','vulva','vulva','вульва'],'наружные женские половые органы, не влагалище',''),
'07026352-n':('opera',['opera','Oper','opéra','ópera','opera','опера'],'музыкально-драматическое произведение/представление, не здание театра','4262-N-108082'),
'08362455-n':('oligarchia',['oligarchy','Oligarchie','oligarchie','oligarquía','oligarchia','олигархия'],'форма правления немногих; не сам правящий коллектив','150040-N-208601'),
'14619225-n':('atom',['atom','Atom','atome','átomo','atomo','атом'],'атом химического элемента, не переносное «крупица»','9344-N-119378'),
'06591609-n':('antologia',['anthology','Anthologie','anthologie','antología','antologia','антология'],'сборник избранных литературных произведений/отрывков, не любое собрание предметов','114053-N-124321'),
'06122178-n':('geografie',['geography','Geografie','géographie','geografía','geografia','география'],'география как наука; не местоположение и не перечень стран','1702-N-115938')}
A={'en':'PWN30:','de':'https://www.duden.de/rechtschreibung/','fr':'https://www.cnrtl.fr/definition/','es':'https://dle.rae.es/','it':'https://www.treccani.it/vocabolario/'}
def calc_form(a,b):
 x,y=norm(a),norm(b)
 # Exact distance, including rejected forms (screen helper prunes distances >2).
 p=list(range(len(y)+1))
 for c in x:
  q=[p[0]+1]
  for j,d in enumerate(y):q.append(min(q[-1]+1,p[j+1]+1,p[j]+(c!=d)))
  p=q
 d=p[-1];n=max(len(x),len(y));ok=bool(x and y) and (d==0 if min(len(x),len(y))<4 else d<=2 and 4*d<=n)
 return {'D':d,'L':n,'passed':ok}
def get_source(s,l,w,ruid):
 if l=='ru':return ('RuWordNet:'+ruid) if ruid else 'https://moldova.unfpa.org/sites/default/files/pub-pdf/cse_facilitators_manual_for_russian_rus.pdf#page=66'
 if l=='en' or s=='02958343-n' and l in ('de','it'):
  return {'en':'PWN30:','de':'OdeNet1.4-CILI-PWN30:','it':'OMW1.4-Italian-PWN30:'}[l]+s
 return A[l]+urllib.parse.quote(w)+('/' if l=='it' else '')
def build(out):
 assert digest(H/'r19-named-donors.json')=='edad65269c1038cdcb7217fc06a480110f22dc2c25f4d72ce3b7410876823bf8'
 assert digest(H/'r21-internationalismes.local.js')=='67eb3923007996eacf8355c7b7d7cc9efa11fab2383fced2c786710e46fbc15d'
 assert digest(H/'r21-method.local.mjs')=='93226d39526df319ab1f45cf74a9dea835ba061ea57279b62290e56a2034c17a'
 base=json.loads(gzip.decompress((H/'r20-pilot-results.json.gz').read_bytes())); already={(r['donor'],r['target']) for r in base['rows']}
 c=sqlite3.connect('file:'+str(H/'ruwordnet.db')+'?mode=ro',uri=True); D=json.load(open(H/'r19-named-donors.json'));target_reviews={};pairs=[]
 for s,ds in sorted(F.items()):
  f=calc(s)[0];r={'maximum_lexical_screen_languages':f[0],'screen_status':'witness_requires_independent_semantics_and_user_spelling_not_selected','best_retrieval_reference':f[2],'best_retrieval_slots':{l:{'source_slot':ix,'D':d,'L':n} for l,(d,n,ix,w) in f[3].items()},'national_target_counts':{l:len(values(s,l)) for l in L}}
  if s in M:
   a,words,scope,ruid=M[s];table={}
   for l,w in zip(L,words):
    assert w in values(s,l),(s,l,w)
    if l=='ru' and ruid:assert c.execute('select lemma from sense where id=?',(ruid,)).fetchone()==(w.upper(),)
    table[l]=dict(form=w,source=get_source(s,l,w,ruid),lexical_slot=values(s,l).index(w),semantic_scope_reviewed=True,**calc_form(a,w))
   ok=sum(v['passed'] for v in table.values());assert ok>=5
   r['adjudication']={'decision':'internationalism_procedure_passed_for_this_target_and_test_form_no_new_type2_entry_necessary','reference_form_not_normative_spelling':a,'scope':scope,'meaning_pos':'noun','languages_passed':ok,'all_languages':table,'frequency_requirement':'no_primary_IPM_gate_in_type_3_page_39','do_not_delete_family':True}
  elif s=='08705397-n':
   geo=dict(en='Algeria',de='Algerien',fr='Algérie',es='Argelia',it='Algeria',ru='Алжир')
   for l,w in geo.items():assert l=='es' or w.casefold() in [x.casefold() for x in values(s,l)]
   r['adjudication']={'decision':'proper_geographic_name_redirect_to_paragraph_85_not_general_associative_root','all_languages':geo,'spanish_source':'https://www.un.org/es/about-us/member-states/','english_scope':'PWN30:08705397-n','do_not_delete_family':True,'frequency_requirement':'not_part_of_geographic_name_rule'}
  target_reviews[s]=r
  for l,w in sorted(ds):
   original_ids=sorted({a['donor_id'] for k in ('ordinary','hybrid') for a in D[k] if a['target_synset']==s and a['donor_language']==l and a['donor_form']==w})
   pairs.append({'target':s,'source_language':l,'source_form':w,'original_source_ids':original_ids,'previous_R20':l=='la' and (w,s) in already,'current_disposition':'target_type_route_resolved' if 'adjudication' in r else ('previous_witness_reviewed' if l=='la' and (w,s) in already else 'individual_source_sense_review_outstanding')})
 assert len(F)==138 and len(pairs)==287 and sum(p['previous_R20'] for p in pairs)==24
 eye='05311054-n';r18=json.load(open(H/'r18-public-screen.json'));b=sqlite3.connect('file:'+str(H/'recovered-r17.sqlite')+'?mode=ro',uri=True)
 fk='et11:family:ocul';assert b.execute('select target from family where id=?',(fk,)).fetchone()==('глаз',);existing={l:n for l,n in b.execute('select m.language,count(*) from entry e join model m on e.model=m.id where m.family=? group by m.language',(fk,))}
 coverage={'methodology_page':24,'positive_control_family':fk,'target':eye,'registered_entries_by_language':existing,'registered_entry_count':sum(existing.values()),'ordinary_r18_rows':sum(a['target_synset']==eye for a in r18['ordinary']),'hybrid_r18_rows':sum(a['target_synset']==eye for a in r18['hybrid_broad']),'r19_named_root_present':eye in F,'conclusion':'This known research family is missed. R19 is not an exhaustive source for the ordinary-root stage. Do not equate exhaustion of 287 pairs with completion.'}
 assert coverage['registered_entry_count']==48 and len(existing)==6 and coverage['ordinary_r18_rows']==0 and not coverage['r19_named_root_present']
 result={'pairs':pairs,'target_reviews':target_reviews,'positive_control':coverage,'summary':{'target_meanings':len(F),'all_R19_pairs':len(pairs),'primary_or_derivative_normative_rows_added':0,'internationalism_targets_verified':len(M),'proper_name_targets_verified':1,'other_lexical_screen_5plus_not_adjudicated':sum(r['maximum_lexical_screen_languages']>=5 and 'adjudication' not in r for r in target_reviews.values()),'target_route_resolved_pairs':sum(p['current_disposition']=='target_type_route_resolved' for p in pairs),'newly_routed_beyond_R20_pairs':sum(not p['previous_R20'] and p['current_disposition']=='target_type_route_resolved' for p in pairs),'other_new_pairs_not_individually_adjudicated':sum(p['current_disposition']=='individual_source_sense_review_outstanding' for p in pairs)}}
 out=Path(out);out.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':')));print(result['summary'])
if __name__=='__main__':build(sys.argv[1])
