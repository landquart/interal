"""One exact scope merge for frozen SENT, SOLU, MERC, and SEC native readings."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent
n=json.loads((e/'native.json').read_bytes())
NS='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
assert n['source_SHA']==NS
d=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);d.execute('pragma query_only=ON')
def p(t,w,args):
 x,=d.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
M='stage643:model:'
T='stage643_v181_reconciled_census'; V='stage643_v297_effective_scope_formation'
SENT='sent:en:latin-pivot:sensus'
SOLU='solu:en:latin-pivot:solvens-lexicalized-adjective'
MERC='merc:en:latin-pivot:mercor'
SEC='sec:en:latin-pivot:sector'
APA='https://dictionary.apa.org/hypersensitivity'
OX='https://www.oxfordlearnersdictionaries.com/us/definition/english/'
CAM='https://dictionary.cambridge.org/dictionary/english/'
STAT='https://www.legislation.gov.uk/ukpga/1986/45/part/XV'
LEX='https://www.1828.mshaffer.com/d/word/insolvent'
plan={
 (100922,0):(SENT,838,'From hyper- + sensitivity.','Immune-response meaning, recorded separately from emotional usage by APA. Later hyper- attaches to the documented sensitivity branch inherited from sensus; no statement about a specific biological intervention.',[APA,CAM+'hypersensitivity']),
 (100922,1):(SENT,838,'From hyper- + sensitivity.','Emotional susceptibility to criticism or offence, an independently distinguished APA sense; no sense or frequency transfer from the immune reading.',[APA,CAM+'hypersensitive']),
 (195283,0):(SENT,839,'From insensitive + -ly.','An insensitive manner. Oxford independently records the adverb and its adjective, whose historical branch through sensitive is already registered.',[OX+'insensitively',CAM+'insensitive']),
 (98822,0):(SENT,835,'From sensibility + -es','Lexicalized plural feelings/capacities, explicitly differentiated by Oxford from the singular perception faculty and by Cambridge as a plural expression. Historical donor sensibilitas retains sensus; no general rule to admit productive plural forms or copy singular runtime counts.',[OX+'sensibility',CAM+'sensibilities']),
 (76651,0):(SOLU,10831,'From in- + solvent.','Timing or ability-to-pay sense documented by Webster and the legal glossary, distinguished from the balance-sheet test. Existing solvens carrier is retained under either early label Latin in + solvens or native in- + solvent.',[LEX,'https://www.law.cornell.edu/wex/insolvency']),
 (76651,1):(SOLU,10831,'From in- + solvent.','Financial balance-sheet condition, not inability simply to pay on time. Legal historical branch same in- over preformed solvens; no statute-specific treatment assumed.',[LEX,'https://www.law.cornell.edu/wex/insolvency']),
 (76651,2):(SOLU,10829,'From in- + solvent.','Estate-insufficiency use is independently explicit in the primary Insolvency Act; separate scope for the estate rather than its debtor. Do not copy morphological evidence into identical spelling in German.',[STAT,LEX]),
 (76652,0):(SOLU,10829,'From in- + solvent.','Independent nominal debtor reading in original Webster cross-reference to Johnson; conversion of formed insolvent adjective, not a solvent substance.',[LEX,'https://www.1828.mshaffer.com/d/word/non-solvent']),
 (193577,0):(MERC,7070,'From market + -er','Specialist who designs/exercises marketing campaigns, exact occupation use. Both market noun/verb donor versions already carry the historical market branch; original separate marketplace participant reading remains untouched.',['https://dictionary.cambridge.org/dictionary/english/marketer','https://www.merriam-webster.com/dictionary/marketer']),
 (146608,0):(MERC,7070,'From up- + market.','Target-market adjective for higher-income customers, separately evidenced by Cambridge; the outer up- follows established market. Do not infer standalone transitive or intransitive verb from go upmarket.',[CAM+'upmarket','https://www.collinsdictionary.com/dictionary/english/upmarket']),
 (881928,0):(SEC,10391,'From dip + sector.','Exact navigation instrument. Original Chambers independently parses it as dip + sector, National Science Museum catalog and Barlow textbook use it for the same instrument. The instrument sense of sector is not the gloss of the existing anchor, which only supplies the inherited Latin sector family-facing carrier.',['https://en.wikisource.org/wiki/Chambers%27s_Twentieth_Century_Dictionary_1908/Deteriorate_Diptera','https://collection.sciencemuseumgroup.org.uk/search/objects/object_type/dip-sector','https://www.microscopemuseum.eu/bookstelescopes/C_Barlow_1893_Elementary_mathematical_astronomy.pdf#page=91'])
}
R=[]
for (line,k),(suffix,i,lit,why,links) in plan.items():
 m=M+suffix;a=n['articles'][str(line)];ref=a['word']+'\t'+a['pos']
 assert lit in a['etymology'];t,=[z for z in a['targets'] if z['census_source_slot']==k];cid=t['census']
 x,xh=p(T,'id=?',(cid,));s=x['slots'][k];key=t['source_key']
 assert x['reference']==t['reference']==ref and x['language']=='en' and key==s['source'] and s['source'][:4]==[NS,line,k,a['source_sha256']] and s['glosses']==t['raw_glosses']
 assert s['status']=='undecided' and not s['holds'] and not s.get('model')
 assert d.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,k)).fetchone()==(None,None)
 scope=f'et11:membership:{i}';w,wh=p('membership','id=?',(scope,));q,qh=p('model','id=?',(m,))
 assert q['family']==w['family']==x['family'] and d.execute('SELECT model_id FROM binding WHERE membership_id=?',(scope,)).fetchone()==(m,)
 for role in x['all_prior_source_roles']:
  old,oh=p(role['table'],'model=? AND reference=? AND reading=?',(role['model'],ref,role['key']))
  assert oh==role['sha256']
 exact=dict(analysis=why,wordformation=a['etymology'],publisher_locators=links,existing_member_anchor=scope,existing_member_anchor_gloss=w.get('gloss'),
            constituent=w['documented_first_component'],only_registered_source_reading=True,other_source_roles_unchanged=x['all_prior_source_roles'])
 R.append(dict(census_id=cid,census_sha256=xh,source=key,view_slot=k,raw_glosses=s['glosses'],family=x['family'],language='en',reference=ref,proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=exact,
  locks=[[T,'id=?',[cid],xh],['membership','id=?',[scope],wh],['model','id=?',[m],qh]],membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
print(json.dumps(dict(records=R,holds=[
 dict(reference='sensibilities\tnoun',source_slots=[1,2],guard='The two remaining exact gratitude/instinct readings are not jointly supported by current independent sources; cannot generalize from emotional feelings.'),
 dict(reference='upmarket\tverb and downmarket\tverb',guard='Main dictionaries attest adjective/adverb; no independent verb-specific etymology or occurrence currently pinned.'),
 dict(reference='effective\tadj',guard='TLFi has direct French←Latin effectivus, not proof of borrowing of an effectus-noun derivative. Legacy bare ex candidate does not automatically settle the newly separated family-first element. Do not turn a non-identity restriction in the group-action sense into a whole gloss proof.',locators=['https://www.cnrtl.fr/etymologie/effectif','https://www.e-rara.ch/download/pdf/25719496.pdf#page=6'])
]),ensure_ascii=False,sort_keys=True,indent=2))
