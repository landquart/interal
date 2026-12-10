"""Exact shared EN nominal/verb donor graph for MER, VOLU, MOV."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent
n=json.loads((e/'native.json').read_bytes())
NS='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
assert n['source_sha256']==NS
N={int(k):a for k,a in n['articles'].items()}
d=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);d.execute('pragma query_only=ON')
def p(t,w,args):
 x,=d.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
M='stage643:model:'
T='stage643_v181_reconciled_census'; V='stage643_v296_effective_scope_formation'
def donor(i,w,lit=None):
 a=N[i];assert a['word']==w and (lit is None or lit in a['etymology'])
 return dict(word=w,pos=a['pos'],line=i,sha256=a['source_sha256'],etymology=a['etymology'])
meas=donor(62243,'measurable','From Old French mesurable')
measure=donor(28251,'measure','Latin mēnsūra')
comm=donor(135163,'commensurable','from Latin com-')
able=donor(211019,'incommensurable','in- + commensurable')
cm=donor(39668,'commensurate','from Latin mēnsūra')
im=donor(53927,'immeasurable','im- + measurable')
ev=donor(24497,'evolve','from ē-')
inv=donor(42092,'involve','Latin involvere')
mc=donor(35355,'motive','Late Latin motivum')
mt=donor(94508,'motivate','From motive + -ate')
mn=donor(97848,'motivation','From motive (verb) + -ation')
md=donor(150534,'motivated')
A='stage64:confirmed-membership:d7911cd04a7b4cc2c4eb4327e4952eeba4f509208275624abcd8a536788dcd1f'
B='stage64:confirmed-membership:1adc2819fc68bf2967c6a936baed0b91526b016c5f561aba936260dbe2ebb3f5'
MER='mer:en:latin-pivot:mensura'
INV='volu:en:prefix:direction:in'
EV='volu:en:prefix:out:ex'
MOV='mov:en:latin-pivot:motivus'
OX='https://www.oxfordlearnersdictionaries.com/us/definition/english/'
CAM='https://dictionary.cambridge.org/dictionary/english/'
plans={
 (107647,0):(MER,A,'From immeasurable + -ly.',[im,meas,measure],'Exact manner that cannot be measured, not unrestricted intensifying use. Native immeasurable and historical inmesurable retain the root via mensura.',[OX+'measurable']),
 (225524,0):(MER,'et11:membership:6993','From incommensurable + -ity.',[able,comm,meas,measure],'Webster explicitly forms it from incommensurable and defines lack of common measure. Leverage Late Latin mensurabilis route, not a generic inference from sound.',['https://1828.mshaffer.com/d/word/incommensurability',OX+'incommensurable']),
 (213472,0):(MER,B,'From in- + commensurate.',[cm,measure],'Out of proportion exact contrast to matched in magnitude. Oxford explicitly traces donor to commensuratus formed after mensurare/mensura. Not the different -able noun chain.',[OX+'commensurate']),
 (195309,0):(MER,A,'From measurable + -ly.',[meas,measure],'Manner that can be measured. Cambridge dictionary and Collins attach adverb to measurable. Not the historical moderation meaning.',[CAM+'measurably','https://www.collinsdictionary.com/us/dictionary/english/measurably',OX+'measurable']),
 (195309,1):(MER,A,'From measurable + -ly.',[meas,measure],'To noticeable/measurable extent, cited separately from manner, same already formed mensura donor.',[CAM+'measurably',OX+'measurable']),
 (59273,0):(MER,A,'From un- + measurable.',[meas,measure],'Negative of measurable in capability sense. The English un- is late; no spelling-only import or degree point frequency.',[OX+'measurable']),
 (255835,0):(EV,'et11:membership:12809','From evolve + -ability.',[ev],'Capacity to evolve exactly attested in original PNAS publication. Existing evolve already contains formative ex-/ē- before ability ending; not the distinct evolutio noun branch.',['https://pmc.ncbi.nlm.nih.gov/articles/PMC33871/']),
 (90003,0):(INV,'et11:membership:12811','From involve + -ed.',[inv],'Complicated/entangled, Cambridge adjective scope and historical involve. Separate from simple inflected verb and relation senses.',[CAM+'involved']),
 (90003,1):(INV,'et11:membership:12811','From involve + -ed.',[inv],'Part-taking/adjectival participation, supported separately by Cambridge. Same formative, no merging with complicated or romantic sense.',[CAM+'involved']),
 (90003,2):(INV,'et11:membership:12811','From involve + -ed.',[inv],'Romantic involvement separately evidenced as adjective. No assignment to different noun involution.',[CAM+'involved']),
 (58986,0):(INV,'et11:membership:12811','From involve + -ment.',[inv],'Act/process of involving or taking part; source formation explicitly retains involve not involution.',[CAM+'involvement']),
 (263147,0):(INV,'et11:membership:12811','From involve + -er.',[inv],'Actor in the count noun sense, visibly used in primary book excerpt, and Merriam-Webster directly defines that role. Later agentive -er does not replace in-.',['https://www.bkconnection.com/static/youdonthaveexcerpt.pdf#page=1','https://scrabble.merriam.com/finder/involver']),
 (137457,0):(MOV,'et11:membership:746','From motivation + -al.',[mn,mc],'Aimed at motivating. Motivation from motive in both English and documented Romance parallel, preserving the already formed motivus donor.',[CAM+'motivational']),
 (164827,0):(MOV,'et11:membership:747','From un- + motivated.',[md,mt,mc],'Lacking desire, interest or impetus, exact Oxford sense. Late un- does not replace -ivus.',[OX+'unmotivated',CAM+'unmotivated']),
 (164827,1):(MOV,'et11:membership:737','From un- + motivated.',[md,mt,mc],'Without a motive or apparent reason, separately confirmed by Oxford. Both motive-based and motivated routes retain historic motivus.',[OX+'unmotivated'])
}
rows=[]
for (line,k),(suffix,i,lit,derivation,why,links) in plans.items():
 model=M+suffix; a=N[line];root=suffix.split(':',1)[0];ref=a['word']+'\t'+a['pos']
 assert lit in a['etymology'];g=a['senses'][k];key=[NS,line,k,a['source_sha256'],g.get('id')]
 hits=d.execute(f'SELECT id,payload FROM {T} WHERE json_extract(payload,\'$.language\')=\'en\' AND json_extract(payload,\'$.family\')=? AND json_extract(payload,\'$.reference\')=?',('et11:family:'+root,ref)).fetchall()
 found=[(cid,raw,x) for cid,raw in hits for x in json.loads(raw)['slots'] if x['source']==key]
 (cid,raw,s),=found
 x=json.loads(raw);xh=hashlib.sha256(raw.encode()).hexdigest()
 assert s['glosses']==g['glosses'] and s['status']=='undecided' and not s['holds'] and not s.get('model')
 idx=x['slots'].index(s)
 assert d.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,idx)).fetchone()==(None,None)
 w,wh=p('membership','id=?',(i,));m,mh=p('model','id=?',(model,))
 assert m['family']==w['family']==x['family'] and d.execute('SELECT model_id FROM binding WHERE membership_id=?',(i,)).fetchone()==(model,)
 rank={}
 for rt in ('stage643_model_rank','stage643_working_rank'):
  pp,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(rt,model))
  rank[rt]=dict(payload_SHA=ph,exact_typed=[ii for ii in pp['recorded_competitors'] if ii[1]==ref],existing_representative=pp['strict_recorded_representative'],global_certified=False)
 exact=dict(analysis=why,wordformation=a['etymology'],publisher_locators=links,already_formed_historical_donor=derivation,existing_anchor=i,first=w['documented_first_component'],source_scope_only=True,rank_receipts_unchanged=rank)
 rows.append(dict(census_id=cid,census_sha256=xh,source=key,view_slot=idx,raw_glosses=s['glosses'],family=x['family'],language='en',reference=ref,proposed_model=model,disposition='exact_formation_documented_admission_separate',proof=exact,
  locks=[[T,'id=?',[cid],xh],['membership','id=?',[i],wh],['model','id=?',[model],mh]],membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
print(json.dumps(dict(records=rows,holds=[dict(reference='promotingly\tadv',reason='Exact independent ordinary use has not been recovered; the source itself gives construction but not supporting quotation.')]),sort_keys=True,ensure_ascii=False,indent=2))
