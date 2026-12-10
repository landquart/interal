"""Exact COGN, REG, MANU, SOLU domain routes and separate held semantic gates."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent
n=json.loads((e/'native.json').read_bytes())
NS='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
assert n['source_sha256']==NS
d=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);d.execute('pragma query_only=ON')
def p(t,w,args):
 x,=d.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
M='stage643:model:'
T='stage643_v181_reconciled_census'; V='stage643_v299_effective_scope_formation'
plan={
 (312894,0):('cogn:en:latin-pivot:recognitio',2859,'From de- + recognition.','Removal of a recognized item in formal accounting. The original IFRS terminology links the new noun directly to the existing recognition process, no treatment-specific advice and no adoption of unrelated re-cognize model.',['https://www.ifrs.org/content/dam/ifrs/publications/pdf-standards/english/2021/issued/part-a/conceptual-framework-for-financial-reporting.pdf#page=46']),
 (217244,0):('reg:en:latin-pivot:correctio',9946,'From in- + correction.','Failure of correction or discipline, independent original Webster. Exact native noun basis is the existing correction (correctio), not the adjective incorrect or its separate -ness formation. The related French sense of grammatical inaccuracy is not applied.',['https://1828.mshaffer.com/d/word/incorrection']),
 (275130,0):('reg:en:latin-pivot:directio',9948,'From self- + direction.','The condition of autonomous self-direction independently attested in original philosophy and educational publications. Closed family route follows the specific lexical direction donor directio; no inferences from a generic adjective definition.',['https://www.cambridge.org/core/journals/social-philosophy-and-policy/article/abs/identification-the-self-and-autonomy/CC92B67BA84398EAB8BE67EDDB04D0C8','https://files.eric.ed.gov/fulltext/ED461050.pdf#page=2']),
 (454787,0):('reg:en:latin-pivot:directus',9947,'From un- + direct.','Historical transitive mislead sense with explicit un- plus verb direct by Century Dictionary. Exact verb source traces direct to Latin directus, not to the unrelated no-direction adjective or the separate directio noun.',['https://upload.wikimedia.org/wikipedia/commons/1/1f/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt2300whituoft%29.pdf#page=93']),
 (1102530,1):('manu:en:latin-pivot:manumitto',44,'The adjective is derived from manumission + -ive','Figurative freeing or liberating as an adjective. Original Hollinshead describes institutions metaphorically permitting autonomy, while Partridge explicitly traces the adjective from manumission. Maintains manu- compound rather than assigning separate -ive to the root.',['https://archive.org/details/tourismdiasporas0000unse/page/44/mode/1up','https://ocw.ui.ac.id/pluginfile.php/1102/mod_folder/content/0/Origins%20-%20An%20Etymological%20Dictionary%20of%20Modern%20English.pdf?forcedownload=1#page=1918']),
 (1102531,0):('manu:en:latin-pivot:manumitto',44,'The noun is derived from the adjective.','Independent nominal written release, attested in original English historical society account and a separate original scholarly review. Distinguish the deed from the general act and from the metaphorical adjective.',['https://archive.org/details/wiltshirearchaeo2418godd/page/91/mode/1up','https://archive.org/details/dli.calcutta.05046/page/216/mode/1up']),
}
R=[]
for (line,k),(suffix,i,lit,why,links) in plan.items():
 m=M+suffix;a=n['articles'][str(line)];ref=a['word']+'\t'+a['pos']
 assert lit in a['etymology'];g=a['senses'][k];key=[NS,line,k,a['source_sha256'],g.get('id')]
 hits=d.execute(f'SELECT id,payload FROM {T} WHERE json_extract(payload,\'$.language\')=\'en\' AND json_extract(payload,\'$.reference\')=? AND json_extract(payload,\'$.family\')=?',(ref,'et11:family:'+suffix.split(':')[0])).fetchall()
 cid,=[cid for cid,raw in hits if key in [s.get('source') for s in json.loads(raw)['slots']]]
 x,xh=p(T,'id=?',(cid,));idx,s=next((i,s) for i,s in enumerate(x['slots']) if s['source']==key)
 assert x['reference']==ref and x['language']=='en' and key==s['source'] and s['source'][:4]==[NS,line,k,a['source_sha256']] and s['glosses']==g['glosses']
 assert s['status']=='undecided' and not s['holds'] and not s.get('model')
 assert d.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,idx)).fetchone()==(None,None),(ref,k,cid)
 scope=f'et11:membership:{i}';w,wh=p('membership','id=?',(scope,));q,qh=p('model','id=?',(m,))
 assert q['family']==w['family']==x['family'] and d.execute('SELECT model_id FROM binding WHERE membership_id=?',(scope,)).fetchone()==(m,)
 for role in x['all_prior_source_roles']:
  old,oh=p(role['table'],'model=? AND reference=? AND reading=?',(role['model'],ref,role['key']))
  assert oh==role['sha256']
 exact=dict(analysis=why,wordformation=a['etymology'],publisher_locators=links,existing_member_anchor=scope,existing_member_anchor_gloss=w.get('gloss'),
            constituent=w['documented_first_component'],only_registered_source_reading=True,other_source_roles_unchanged=x['all_prior_source_roles'])
 R.append(dict(census_id=cid,census_sha256=xh,source=key,view_slot=idx,raw_glosses=s['glosses'],family=x['family'],language='en',reference=ref,proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=exact,
  locks=[[T,'id=?',[cid],xh],['membership','id=?',[scope],wh],['model','id=?',[m],qh]],membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
print(json.dumps(dict(records=R,holds=[
 dict(reference="interrecognition\tnoun",reason="Original work attests inter-recognition with hyphen. Preserve the previously published bounded evidence for the frozen closed spelling rather than replacing or counting it twice.",locators=["https://ndl.ethernet.edu.et/bitstream/123456789/6329/1/143.%20pdf.pdf#page=124"]),
 dict(reference="absolute state\tnoun",source_slot=5,reason="The published Mettouchi study independently supports the documented Berber portion. The prior bounded reading stays unchanged; evidence does not establish uniform VSO across varieties and does not count again.",locators=["https://llacan.cnrs.fr/pers/mettouchi/pub/stuf-Absolute-Annexed-2014-00051.pdf#page=5"]),
 dict(reference='contained\tadj',reason='Independent dictionaries foreground quiet/controlled or predicative restricted; frozen spatial-only gloss has not been independently separated from participial verb. Preserve source distinctions.'),
 dict(reference='detainer\tnoun',reason='The historical lexicographers’ documented act, legal process, or detention in fact is not the literal right to hold a person/possessions. The modern translated property retention right does not establish exact full frozen wording.'),
 dict(reference='sanicle\tnoun',reason='Frozen archive says sanare, but Académie explicitly records medieval sanicula from sanus. Retain the distinct research branch, not auto-link to sanare, sanitas, or a putative registered -icula.',locators=['https://dictionnaire-academie.fr/article/A9S0375','https://ewa.saw-leipzig.de/articles/122130/en','https://darwin-online.org.uk/converted/pdf/1879_Prior_Popular_names_British_plants_A5593.pdf#page=221']),
 dict(reference='precognition\tnoun',reason='Do not duplicate D86/D146: priors distinguish both legal and psychic exact senses from late pre- + cognition; only historic candidate praecognitio, no exact registered pre- branch. Unchanged.')
]),ensure_ascii=False,sort_keys=True,indent=2))
