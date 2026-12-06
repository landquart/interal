#!/usr/bin/env python3
"""Census of protected EN/DE/RU rows plus non-applied source-exact scenarios."""
import collections,gzip,hashlib,json,sqlite3,sys
from pathlib import Path
w,d,p,en,owner=map(Path,sys.argv[1:])
def load(p):
    with gzip.open(p,'rt') as f: return list(map(json.loads,f))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def js(p):return json.loads(p.read_bytes())
def I(n):return f'et11:membership:{n}'
def lock(p,h):assert sha(p)==h,(p,h,sha(p))
enpin='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
locks={
 w/'remaining.jsonl.gz':'de25dea1549d7115cbf948f8b5783314648baac7589bdf3657c7562d85ce1b0a',
 w/'index.sqlite':'f2ea3cf8ac90477d32941bd722106fc96ffe1ee16814c5f07861d903cc15f44b',
 owner:'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1',
 d/'owner6495/index.sqlite':'d1ed30d8945b064d2f6ce25c4de66bb0a7ab4f3c9294877fdfb6d64fd994bbaf',
 p/'stage643-national-consolidated-review-ledger.json':'6d8136f491496a78422e71a5aa14e59f5e67527c5ad2f4b88cced16358cd2ec2',
 p/'closeout-replay-20261206/protected-aliases-1.json':'1f41ba1542b5358e7848843a88cea13122008ef38c6e5cedc1e27d7e9976fb18',
 p/'closeout-replay-20261206/reviewed-latin-model-aliases-1.json':'b31d2ceb2dba9b3a51dac42bd9e342f53385911cf19d9d18ae5e74b414d74ae6',
 d/'rebase99-staging/article-cache.jsonl.gz':'c8f88189c6a7a1e8ca819e85f08803f03ca824897d3bc7aaedc1e0a7c40a4108',
 en:enpin}
for k,v in locks.items():lock(k,v)
c,b,h=map(db,[w/'index.sqlite',owner,d/'owner6495/index.sqlite'])
q={r['id']:r for r in load(w/'remaining.jsonl.gz') if r['language'] in {'en','de','ru'}}
assert all(r['protected'] for r in q.values())
assert collections.Counter(r['language'] for r in q.values())=={'en':28,'de':6,'ru':2}
assert c.execute('SELECT * FROM residual ORDER BY id').fetchall()==h.execute('SELECT * FROM residual ORDER BY id').fetchall()
pinned={r['id']:r for r in js(p/'stage643-national-consolidated-review-ledger.json')['dispositions']}
rows={i:(json.loads(s),f) for i,s,f in c.execute('SELECT * FROM residual')}
assert pinned=={i:x for i,(x,flag) in rows.items()} and rows.keys()==q.keys()
aliases={r['archive_scope']:r for r in js(p/'closeout-replay-20261206/protected-aliases-1.json')['matched_protected_aliases']}
very=js(p/'closeout-replay-20261206/reviewed-latin-model-aliases-1.json')['protected_evidence_not_applied'][0]
assert very['archive_scope']==I(12425) and very['unchanged']
def identity(i):
    if i.startswith('s642:'):
        y=json.loads(c.execute('SELECT payload FROM intake_identity WHERE id=?',(i,)).fetchone()[0]); assert not y['production']
        return y
    y=json.loads(b.execute('SELECT payload FROM archival_diagnostic WHERE id=?',(i,)).fetchone()[0])
    return dict(y, family=y['family_id'])
def binding(i):
    return c.execute('SELECT m.lexeme_id,m.sense_id,m.family,m.language,b.model_id,json_extract(m.payload,\'$.documented_first_component\'), l.word FROM membership m JOIN binding b ON b.membership_id=m.id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.id=?',(i,)).fetchone()
for i,r in aliases.items():
    expected=tuple(r[k] for k in ('lexeme','sense','family','language','model'))
    assert binding(r['canonical_binding'])[:5]==expected
    resol=c.execute('SELECT canonical_binding,status FROM owner_model_resolution WHERE scope=?',(r['canonical_owner_scope'],)).fetchone()
    assert resol==(r['canonical_binding'],'documented')
def negative(r):
    return b.execute("select d.id,d.status from owner_decision d join owner_entry e on e.id=d.entry_id where e.language=? and e.word=? and d.status='excluded'",(r['language'],r['word'])).fetchall()
parent_alias=aliases[I(9708)];parent=binding(parent_alias['canonical_binding'])
assert parent[4]=='stage643:model:quis:en:latin-pivot:quaestio' and parent[-1]=='questionnaire'
assert identity(I(9708))['gloss'].startswith('A form containing a list of questions')
kids={}
for i,r in q.items():
    if r['word'] not in {'postquestionnaire','prequestionnaire','heteroquestionnaire'}:continue
    ix=identity(i); assert r['lexeme']==ix['lexeme_id'] and r['word']==ix['word'] and ix['family']==r['family']==parent[2] and ix['language']==r['language']==parent[3] and not negative(r)
    assert ix['pos']=='noun' and not binding(i) and len(ix['source_loci'])==1 and ix['source_loci'][0][:2]==['en',enpin]
    kids[ix['source_loci'][0][2]]=(i,r,ix)
assert len(kids)==3
scenarios={}
with gzip.open(en,'rb') as stream:
    for ln,raw in enumerate(stream,1):
        if ln not in kids:continue
        i,r,ix=kids[ln]
        loc=ix['source_loci'][0];assert hashlib.sha256(raw).hexdigest()==loc[3]
        a=json.loads(raw);wrd=a['word'];pref=wrd.removesuffix('questionnaire');s=a['senses'][loc[4]]
        assert (a['lang_code'],wrd,a['pos'])==('en',r['word'],'noun') and not s.get('form_of') and not s.get('alt_of')
        assert a['etymology_text']==f'From {pref}- + questionnaire.' and len(a['etymology_templates'])==1
        assert a['etymology_templates'][0]['args']=={'1':'en','2':pref,'3':'questionnaire'}
        fq=c.execute('SELECT F_lower,F_upper FROM ipm_lexeme WHERE id=?',(ix['lexeme_id'],)).fetchone()
        assert fq==(0.0,100.0)
        scenarios[i]={'kind':'exact_documentary_scenario_not_applied','source_locus':loc,'normalized_model_if_authorized':parent[4],
            'existing_first_component':parent[5],'canonical_owner_parent':parent_alias['canonical_binding'],
            'formation_edge':a['etymology_text'],'gloss':s['glosses'][0],'F':list(fq),
            'ranking_effect':'Existing model only, no added model key. No strict dominance over this [0,100] candidate can be proved; no current certified representative.'}
        if len(scenarios)==3:break
assert len(scenarios)==3
a=next(r for r in load(d/'rebase99-staging/article-cache.jsonl.gz') if (r['edition'],r['language'],r['line'])==('en','en',368590))
assert a['word']=='sensory' and a['slots'][0]['glosses']==[identity(I(828))['gloss']] and a['text'][0].endswith('From sense + -ory.')
scenarios[I(828)]={'kind':'new_conditional_alternatives_not_applied','exact_archived_source_locus':[a['edition'],a['source_sha256'],a['line'],a['raw_sha256'],0],
    'options':[
        {'reading':'English sense + adjectival -ory','impact_if_resolved':'Potential membership in the existing sensus family model; needs a scope-specific choice over competing routes.'},
        {'reading':'Latin sensorius from sentire (Collins); the exact first productive step is not established by this short etymology','source':'https://www.collinsdictionary.com/dictionary/english/sensory'},
        {'reading':'English sensor + -y in the distinct French edition commentary (not an exact archived sense citation); weaker, not admitted as established history','source':'frwiktionary:3919257'}],
    'F_upper':q[I(828)]['F_upper'],'ranking_effect':'Candidate may still change representatives; no strict domination or global certification claimed.'}
assert not binding(I(822)) and identity(I(822))['status']=='excluded_from_working_register'
report=[]
for i in sorted(q):
    r=q[i];locked,flag=rows[i];assert not binding(i)
    category=(
        'previous_canonical_owner_alias' if i in aliases else
        'previous_non_applied_exact_scenario' if i==I(12425) else
        'prior_archive_exclusion_not_reopened' if i==I(822) else
        scenarios[i]['kind'] if i in scenarios else
        'prior_negative_scope_uncertain_do_not_reopen' if i==I(11844) else
        'previous_source_documented_'+locked['disposition'])
    x={'scope':i,'word':r['word'],'language':r['language'],'family':r['family'],'classification':category,
       'queue_protected':True,'sqlite_protected_flag':flag,'prior_disposition':locked['disposition']}
    if i in aliases:x['existing_canonical_alias']=aliases[i]
    if i==I(12425):x['existing_scenario']=very
    if i in scenarios:x['scenario']=scenarios[i]
    if locked.get('hypotheses') and i!=I(11844): x['previously_documented_hypotheses']=locked['hypotheses'];x['previous_documentation_count']=len(locked['sources'])
    if i==I(11844):x['hold_explanation']='Prior owner refusal concerns anatomical tendon and its cross-language scope is not safely established; no fresh evaluation or relabelling.'
    report.append(x)
print(json.dumps({'scope_count':len(q),'ordinary_count':0,'catalog_changes':0,'new_certificates':0,'protected_residuals_identical_to_original':True,
    'scope_counts_by_language':dict(collections.Counter(r['language'] for r in report)),
    'dispositions':dict(collections.Counter(r['prior_disposition'] for r in report)),
    'coverage':dict(collections.Counter(r['classification'] for r in report)),
    'source_locks':{(x.parent.name+'/'+x.name if x.name=='index.sqlite' else x.name):y for x,y in locks.items()},'scopes':report},ensure_ascii=False,indent=2,sort_keys=True))
