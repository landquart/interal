#!/usr/bin/env python3
"""Future membership intake only; compare exact outside upper conditional to a real typed incumbent."""
import collections as C, gzip, hashlib, json, sqlite3, sys, unicodedata, zipfile
from pathlib import Path
R,S,P=map(Path,sys.argv[1:])
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
FILES={
 'overlaps':(P/'campaign107-replay149-scope-audit.jsonl.gz','775db256ad800fc62263999736d55095e241ad15b60f91a43b673ff8b7c1c2f0'),
 'index':(R/'index.sqlite','e2eca735f057f5fcc14e8a7a2dd7ed07dff1917937d08e2e04094f8e4fd150c0'),
 'rank':(R/'rank/model-audit.jsonl.gz','ce91f691048054790be6bd829d8021e27ef4302d15256fafc0571aa42faeb14f'),
 'four_lanes':(S/'frontier131-four-lane-outside-routes.jsonl.gz','23db59a10688d6154d1018332b5fa0d57f31f2770ba7783bfbf9091c06c2a4b9'),
 'frozen_archive':(S/'gh-15334035661.zip','8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1')
}
for k,(p,d) in FILES.items():
    if sha(p)!=d:raise ValueError(f'Lock mismatch: {k}')
def read(k):
    with gzip.open(FILES[k][0],'rt') as f:yield from map(json.loads,f)
def key(r):
    return tuple(unicodedata.normalize('NFC',r[k]) for k in ('language','family','model','word','pos'))
pos={'N':'noun','V':'verb','A':'adj','J':'adj','R':'adv','NOUN':'noun','VERB':'verb','ADJ':'adj','ADV':'adv','noun':'noun','verb':'verb','adj':'adj','adv':'adv'}
work={key(r):r for r in read('overlaps')}
cur=sqlite3.connect(FILES['index'][0].resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
typed=C.defaultdict(list); bases={}; base_pos={}
q='SELECT b.model_id,m.id,m.language,x.word,b.F_lower,b.F_upper,b.typed_frequency,m.lexeme_id,m.sense_id,m.family FROM membership m JOIN lexical_identity x ON x.id=m.lexeme_id JOIN binding b ON b.membership_id=m.id'
for m,s,l,w,lo,up,t,x,si,f in cur.execute(q):
    bases[s]=(m,l,w,x,si,f)
    if t and lo>0:typed[m].append((lo,up,w,s,x,si))
for s,pay in cur.execute('SELECT id,payload FROM intake_identity'):
    d=json.loads(pay)
    if d.get('pos'):base_pos[s]=d['pos']
with zipfile.ZipFile(FILES['frozen_archive'][0]) as z:
    for folder in ('development','internal_validation'):
        with z.open(f'projections/{folder}/source_rows.jsonl') as f:
            for a in map(json.loads,f):
                r=a['raw']; s=a['membership_id']
                if s in bases and bases[s][1:3]==(r['language'],r['word']) and pos.get(r['pos']):
                    base_pos.setdefault(s,pos[r['pos']])
ranks={r['model']:r for r in read('rank')}
routed={}; screened=C.Counter()
for k,x in work.items():
    l,f,m,w,p=k
    if not typed.get(m):
        screened['no_positive_typed_finite_incumbent']+=1
        continue
    a=ranks[m]; ow=[c for name,c in a['outside_open'] if name==w+'\t'+p]
    if len(ow)!=1:
        screened['no_unique_current_exact_outside_open_numeric_bound']+=1
        continue
    lo,up,iw,si,xi,ssi=sorted(typed[m],key=lambda t:(-t[0],t[1],t[2],t[3]))[0]
    if not 0<lo<ow[0]<100:
        screened['upper_not_strictly_greater_or_vacuous']+=1
        continue
    assert a['finite_F'][0]>=lo
    if ow[0]<=a['finite_F'][0]:
        screened['cannot_overtake_current_model_floor']+=1
        continue
    screened['typed_incumbent_overtaking_not_ruled_out']+=1
    routed[k]={'current_lexical_incumbent':{'word':iw,'scope':si,'lexeme':xi,'sense':ssi,'F':[lo,up]},
        'upper_minus_incumbent_lower':ow[0]-lo,'outside_headword_POS_upper':ow[0],
        'upper_overtakes_entire_incumbent_envelope':ow[0]>up,'current_model_finite_F':a['finite_F'],
        'admitted_finite_leader':a['admitted_finite_winner'],'possible_finite_family_top5':a['finite_top_five']['possible_top5']}
articles=C.defaultdict(list)
for r in read('four_lanes'):
    k=key(r)
    if k not in routed:continue
    for a in r['articles']:
        d=(r['source_pin'],a['line'],a['article_raw_sha256'])
        expected={(l['source_sha256'],l['line'],l['raw_sha256']) for lane in work[k]['documentary_lanes'] for l in lane['source_loci']}
        if d in expected:articles[k].append(dict(a,source_sha256=r['source_pin']))
out=[]
for k,v in routed.items():
    x=work[k]; l,f,m,w,p=k; a=articles[k]; assert a
    direct={}
    for d in a:
        for i,bl,bw,edge,aff,target in d['edges']:
            if edge not in ('modern_affix_suffix','suffix') or not target.startswith('exact_model_member:'):continue
            si=target.partition(':')[2]
            if si in bases and (m,l,bw)==bases[si][:3] and all(not e.startswith('Borrowed from ') for e in d['etymologies']):
                direct[(si,bw,aff)]={'base_scope':si,'base_headword':bw,'base_POS':base_pos.get(si),'later_suffix':aff}
    corroboration=set()
    for b in x['morphology_witnesses']:
        loc=b['locator']; si=loc.get('anchor_scope')
        if not(si and loc.get('member_endpoint')=='source' and loc.get('target_lemma')==w and pos.get(loc.get('target_POS'))==p):continue
        if loc.get('source_lemma')!=bases[si][2] or pos.get(loc.get('source_POS'))!=base_pos.get(si) or not any(t[0]==si for t in direct):continue
        corroboration.add(b['source'])
    independent_wordnet='UDer:en-WordNet' in corroboration
    single=all(len(a['slots'])==1 for a in articles[k])
    direct_clear=bool(direct) and independent_wordnet
    coarsened=[{q:t for q,t in d.items() if q!='etymologies'}|{'direct_formation_statement':[text.split('\n')[-1] for text in d['etymologies']]} for d in a]
    out.append(dict(v,language=l,family=f,model=m,word=w,pos=p,documentary_review=coarsened,
          single_attested_recipient_slot=single,confirmed_base_only_direct_edges=list(direct.values()),
          strict_POS_direction_morphology_sources=sorted(corroboration),
          separately_sourced_WordNet_morphology=independent_wordnet,
          clear_direct_dictionary_and_separate_morphology=direct_clear,
          candidate_IPM_or_positive_frequency_established=False,
          admission='separate_future_6_4_2_membership_intake_not_authorized_in_6_4_3',
          frozen_scope_witness={'campaign_order':x['campaign_order'],'campaign_row_sha256':x['campaign_row_sha256']},
          membership_or_binding_changed=False))
out.sort(key=lambda t:(not t['clear_direct_dictionary_and_separate_morphology'],not t['single_attested_recipient_slot'],
                       not t['upper_overtakes_entire_incumbent_envelope'],-t['upper_minus_incumbent_lower'],t['word'],t['model']))
assert len(out)==18
file=P/'campaign107-replay149-next-membership-top10.json'
payload={'schema':'stage643.future_separate_membership_campaign.top10.v1','screened':dict(screened),'never_applied':True,
 'impact_note':'Conditional headword/POS upper vs typed incumbent interval only; not a positive observation, incumbent replacement, or certified rank.',
 'input_sha256':{k:v[1] for k,v in FILES.items()},'priority_rows':out[:10],
 'eligible_not_shortlisted':[{'word':r['word'],'model':r['model'],'cap':r['outside_headword_POS_upper'],
                             'reason':'Lower under exact documentary-locus/slot and outward POS-directed source precedence.'} for r in out[10:]]}
file.write_text(json.dumps(payload,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(sha(file),file.stat().st_size,dict(screened))
for r in out:
 print(r['word'],r['current_lexical_incumbent']['word'],*map(lambda n:round(n,6),[*r['current_lexical_incumbent']['F'],r['outside_headword_POS_upper']]),r['single_attested_recipient_slot'],r['strict_POS_direction_morphology_sources'])
