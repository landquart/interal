"""Rejoin exact historical JUR, PAN, and GRAD readings; no admission or rank edits."""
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
T='stage643_v181_reconciled_census'; V='stage643_v298_effective_scope_formation'
JUR='jur:en:latin-pivot:iuro'
PAN='pan:en:latin-pivot:companio'
GRAD='grad:en:prefix:down:de'
AND='https://www.anglo-norman.net/entry/jur%C3%A9_1'
ND='https://wehd.com/50/Jurat1.html'
WEB='https://truthbook.com/urantia-book-viewer-core/1924-Websters-Dictionary-Edition/LETTER-J.pdf#page=22'
AHD='https://www.ahdictionary.com/word/search.html?q='
plan={
 (52101,2):(JUR,5718,'from Latin iūrō','Exact older juror substantival use, independent original Webster and NED distinguish it from the certificate. Anglo-Norman sworn person ultimately retains established iuro.',[AND,ND,WEB]),
 (52101,4):(JUR,5718,'As a medieval office, via French jurat','Channel Islands magistrate, the historical lifetime appointment is explicit in the 1911 original; not a claim about present-day eligibility, term, or statutory rules. Anglo-Norman and Middle Latin iuratus connect to established iuro.',[AND,WEB,'https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Jurat']),
 (52101,5):(JUR,5718,'As a medieval office, via French jurat','Bordeaux and other towns exact municipal officer; actual historic French word is attested in the first Académie edition and in the original Anglo-Norman documentary corpus.',[AND,ND,'https://www.dictionnaire-academie.fr/article/A1J0067-09']),
 (52101,6):(JUR,5718,'from Latin iūrō','Sworn company/corporation member charged with observance of its statutes, separately listed in the original NED. Same sworn-person branch, not legal affidavit certificate.',[ND,AHD+'jurat']),
 (161824,1):(PAN,12983,'From companion + -ate','Companion-like friendliness, American Heritage directly defines the independent adjective. Later adjective -ate retains already formed companion.',[AHD+'companionate','https://dictionary.cambridge.org/dictionary/english/companionable']),
 (161824,2):(PAN,12981,'From companion + -ate','Lexicalized relational meaning emphasizing companionship. APA independently describes the relational compound in the intimacy/commitment sense, distinct from an older specific childless marital proposal.',[AHD+'companionate','https://dictionary.apa.org/companionate-love','https://dictionary.apa.org/companionate-marriage']),
 (303312,0):(PAN,12980,'From inter- + company.','Inter-company dealings or arrangements, the exact adjective in Cambridge Business. Existing company already contains the historical com-/pan carrier; late inter- does not replace it.',['https://dictionary.cambridge.org/dictionary/english/intercompany']),
 (153386,0):(GRAD,4941,'From bio- + degrade.','Ordinary environmental breakdown verb; exact original dictionary definition and native composition through established degrade. No new proof for unrelated engineering or biological activities.',['https://www.dictionary.com/browse/biodegrade']),
 (195758,0):(GRAD,4941,'From degrade + -able.','Chemical/biological degradation capability; technical polymers terminology independently attested and specified, preserving the existing degrade formative. Not a blanket equivalence between degradable and biodegradable.',['https://www.pt.bme.hu/publikaciok/1247_open_Biohulladek2020-december_muanyagok_oldalparonkent.pdf#page=3']),
 (195758,1):(GRAD,4941,'From degrade + -able.','Quantum-information technical adjective; Caruso independently gives a specific channel use and the separate degradation map. Same native word formation; no chemical or biological meaning is carried over.',['https://ricerca.sns.it/retrieve/handle/11384/85840/77409/Caruso_Filippo.pdf#page=57'])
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
 dict(reference='jurat\tnoun',source_slot=0,guard='Independent historical sources say the certificate attests when and where affidavit was sworn. Not necessarily itself a sworn statement. Preserve this distinction in frozen wording.',locators=[WEB,'https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Jurat']),
 dict(reference='companionate\tadj',source_slot=0,guard='The original childless-marriage proposal is real, but it does not prove a lack of ALL legal obligations in the frozen gloss. Historically a legally recognized marriage was envisaged.',locators=['https://ilj.law.indiana.edu/articles/75/75_3_DiFonzo.pdf#page=58','https://germanhistorydocs.org/weimar-germany-1918-1933/lola-landau-the-companionate-marriage-1929']),
 dict(reference='companionway\tnoun',source_slot=0,guard='Exact nautical scope confirmed; older Dutch kompanje, French compagne and reconstructed compānia plausible alternate carrier, not proved via the admitted human-companion model. Same general root does not set the model.',locators=[AHD+'companionways'])
]),ensure_ascii=False,sort_keys=True,indent=2))
