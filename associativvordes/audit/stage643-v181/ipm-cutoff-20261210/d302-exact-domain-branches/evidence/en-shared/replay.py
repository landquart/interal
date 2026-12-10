"""Exact regional and domain scopes in already existing HETERO, PAT, VAL, SCRIB and CURR formations."""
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
T='stage643_v181_reconciled_census'; V='stage643_v301_effective_scope_formation'
AHD='https://www.ahdictionary.com/word/search.html?q='
plan={
 (47732,1):('hetero:en:native-compound:onym',5323,'From heteronym + -ous.','Relational paired vocabulary, not merely two homographs. Cambridge explicitly defines the sibling and parent/child relationship in this term; native archive and original nominal base retain the onoma formative.',['https://dictionary.cambridge.org/us/dictionary/english/heteronymous?topic=terminology-and-vocabulary']),
 (47732,2):('hetero:en:native-compound:onym',5323,'From heteronym + -ous.','Exact independent medical label for opposing aspects of the visual fields. Same earlier onoma component in a lexicalized technical phrase; no transfer of ordinary linguistic reference or frequency, no diagnostic guidance.',['https://www.ncbi.nlm.nih.gov/medgen/856582','https://www.orthoptics.org.uk/wp-content/uploads/2025/02/BIOS-Dictionary-of-Common-Orthoptic-December-2024.pdf#page=29']),
 (48667,0):('pat:en:latin-pivot:passivus',8583,'+ passive','No revealed or felt emotion, original Webster explicitly separates from passive. Original Century and American Heritage both identify im-/in- plus earlier passive in a historical suffering sense, retaining passivus. No semantic identity with a passive action.',['https://truthbook.com/urantia-book-viewer-core/1924-Websters-Dictionary-Edition/LETTER-P.pdf#page=36',AHD+'impassive']),
 (48667,1):('pat:en:latin-pivot:passivus',8583,'+ passive','Motionless/still in a distinct adjective sense, separately printed in American Heritage. Same formed historical passive constituent, not the noun passion or a later derivative.',[AHD+'impassive']),
 (224186,0):('scrib:en:latin-pivot:transcriptio',483,'From transcription + -al.','The original New English Dictionary identifies the exact derivative transcriptional from transcription. Collins separately documents the modern scientific sense of transcription; the outer -al does not replace the first documented Latin transcriptio carrier. No scientific procedure or protocol is claimed.',['https://wehd.com/96/Transcription.html','https://www.collinsdictionary.com/dictionary/english/transcription','https://www.dictionary.com/browse/transcriptional']),
 (59265,1):('val:en:latin-pivot:ualidus',12345,'from Latin invalidus','Historical incapacitated adjective, distinct from invalid legal/factual evaluation and use for a person. American Heritage and Latin corpora attest the exact incapacitated branch containing preformed validus. Historical terminology only.',[AHD+'invalid','https://logeion.org/invalidus']),
 (59265,2):('val:en:latin-pivot:ualidus',12345,'from Latin invalidus','Historical attributive descriptor intended for use by a person described with the corresponding noun; separately explicit in American Heritage. Holds same Latin irregular-looking donor through validus, not invalid legal argument.',[AHD+'invalid','https://logeion.org/invalidus'])
}
R=[]
for (line,k),(suffix,i,lit,why,links) in plan.items():
 m=M+suffix;a=n['articles'][str(line)];ref=a['word']+'\t'+a['pos']
 assert lit in a['etymology'];t,=[z for z in a['targets'] if z['census_source_slot']==k];cid=t['census']
 x,xh=p(T,'id=?',(cid,));key=t['source_key'];idx,s=next((i,s) for i,s in enumerate(x['slots']) if s['source']==key)
 assert x['reference']==t['reference']==ref and x['language']=='en' and key==s['source'] and s['source'][:4]==[NS,line,key[2],a['source_sha256']] and s['glosses']==t['raw_glosses']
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
 dict(reference='backdate\tnoun',reason='UK original public-law use confirms a noun of the backdating process/award, not necessarily the specific earlier assigned date itself across the frozen gloss. Do not copy verb frequency or change the meaning.',locators=['https://cpag.org.uk/welfare-rights/bulletins-articles/welfare-rights-bulletin/articles/too-late-backdate']),
 dict(reference='undercurrent\tverb',reason='Webster original has the under-flow NOUN. No independent exact finite verb is established, so this is not a same-head reuse of the noun.',locators=['https://www.1828.mshaffer.com/d/word/undercurrent']),
 dict(reference='undated\tadj',reason='The fashion negation is not the botanical unda false match, nor the ordinary no-date field. No independent fixed not-out-of-fashion reading has been pinned.')
]),ensure_ascii=False,sort_keys=True,indent=2))
