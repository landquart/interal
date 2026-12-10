"""Resolve exact native meanings inside previously verified ST model branches."""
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
M='stage643:model:st:en:latin-pivot:'; T='stage643_v181_reconciled_census'; V='stage643_v295_effective_scope_formation'
publication=dict(title='The Integrated Forecasting of Transportation and Land Use',author='Stephen H. Putman',publisher='US Department of Transportation',year=1978,book_page=130,pdf_page=142,full_pdf_sha256='670a68f249d4eacdc164bc99bbbfb96bd035fa679868da098a34ed812aad9d02')
plans={
 (306097,0):('stabilis',11135,'From bi- + stability.','Two stable configurations, the condition of being bistable; both the nominal parent and the adjective in the gloss use older stabilis. No animal-shelter sense.',['https://www.pnas.org/content/pnas/113/35/9722.full.pdf#page=2']),
 (300686,0):('stabilis',11134,'From bi- + stable.','Flip-flop as the substantive electronic sense independently labeled by Collins. Greek bi- prefix applies to already formed stable; the institutional terminology confirms two-state device meaning. No transfer from the adjective to its frequency.',['https://www.collinsdictionary.com/us/dictionary/english/bistable','https://www.btb.termiumplus.gc.ca/tpv2alpha/alpha-eng.html?fchrcrdnm=7&i=&index=frw&lang=eng&sg_kp_wet=1934518&srchtxt=BISTABLE']),
 (93498,0):('stabilis',11135,'From meta- + stability.','Technical longer-lived non-equilibrium state; IUPAC establishes the phase sense and separately an excited-state use. The outer meta- is later than the attested stability carrier.',['https://goldbook.iupac.org/terms/view/M03871','https://goldbook.iupac.org/terms/view/M03876']),
 (135776,0):('stabilis',11136,'From photo- + stabilize.','Exact transitive plastics verb meaning light-degradation reduction, independently used in original polymer research; no inference to photography or all photostabilization processes.',['https://www.sciencedirect.com/science/article/pii/S0141391098001827']),
 (56611,1):('instans',11145,'From instant + -ly.','Urgently/pressingly, independently recorded by 1828 and 1913 Webster with historical use. For the donor, distinguish earlier urgent adjective instant from modern temporal adjective. Same carrier instans; immediately scope not changed.',['https://1828.mshaffer.com/d/word/instantly','https://1828.mshaffer.com/d/word/instant','https://www.studylight.org/dictionaries/eng/hdb/i/instant.html']),
 (519863,2):('status',11137,'From meso- + state.','Exact geography/planning reading. Putman names the intermediate descriptive level and explicitly relates it to aggregated microstates; state already in use for a system condition. The 1885 physiological analogy is not covered.',['https://rosap.ntl.bts.gov/view/dot/60988/dot_60988_DS1.pdf#page=142']),
 (187941,0):('status',11137,'From state + room.','The formal palace room of state/display. Collins explicitly traces it to the pomp/dignity reading of state; Royal Collection Trust confirms the separate institutional spelling State Rooms. Not the ship/rail lodging sense, nor same sense as neutral state condition.',['https://www.collinsdictionary.com/dictionary/english/stateroom','https://www.rct.uk/visit/buckingham-palace/highlights-of-buckingham-palace'])
}
rows=[]
for (line,k),(suffix,i,lit,why,links) in plans.items():
 model=M+suffix; a=n['articles'][str(line)]
 assert lit in a['etymology']
 target,=[z for z in a['targets'] if z['census_source_slot']==k];cid=target['census']
 x,xh=p(T,'id=?',(cid,));s=x['slots'][k];key=target['source_key'];ref=a['word']+'\t'+a['pos']
 assert x['reference']==target['reference']==ref and x['language']=='en' and x['family']=='et11:family:st'
 assert key==s['source'] and s['source'][:4]==[NS,line,k,a['source_sha256']] and s['glosses']==target['raw_glosses']
 assert s['status']=='undecided' and not s['holds'] and not s.get('model')
 assert d.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,k)).fetchone()==(None,None)
 scope=f'et11:membership:{i}';w,wh=p('membership','id=?',(scope,));m,mh=p('model','id=?',(model,))
 assert w['documented_model']==model and m['family']==x['family'] and d.execute('SELECT model_id FROM binding WHERE membership_id=?',(scope,)).fetchone()==(model,)
 rank={}
 for rt in ('stage643_model_rank','stage643_working_rank'):
  pp,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(rt,model))
  rank[rt]=dict(payload_SHA=ph,exact_typed=[ii for ii in pp['recorded_competitors'] if ii[1]==ref],existing_representative=pp['strict_recorded_representative'],global_certified=False)
 exact=dict(analysis=why,wordformation=a['etymology'],publisher_locators=links,existing_member_anchor=scope,existing_member_anchor_gloss=w['gloss'],
            constituent=w['documented_first_component'],only_registered_source_reading=True,old_typed_rank_receipts=rank)
 if line==519863:exact['independently_retrieved_geography_scan']=publication
 rows.append(dict(census_id=cid,census_sha256=xh,source=key,view_slot=k,raw_glosses=s['glosses'],family=x['family'],language='en',reference=ref,proposed_model=model,disposition='exact_formation_documented_admission_separate',proof=exact,
  locks=[[T,'id=?',[cid],xh],['membership','id=?',[scope],wh],['model','id=?',[model],mh]],membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
declare=[{'scope_id':n['articles'][str(line)]['targets'][-1]['source_key'],'reason':why} for line,why in (
 (1084146,'Independent spelling and institutional use are leads but the frozen synonym-only gloss does not establish a separately evaluated sense here. No new model assignment.'),
 (519863,'Physiology specialized source uses a naming analogy; the 1885 passage does not itself settle which base formed the term. Geography is not a negative decision for this slot.'))]
print(json.dumps(dict(records=rows,holds=declare),sort_keys=True,ensure_ascii=False,indent=2))
