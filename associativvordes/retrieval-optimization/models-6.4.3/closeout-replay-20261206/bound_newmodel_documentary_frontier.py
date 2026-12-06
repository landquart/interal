#!/usr/bin/env python3
"""Read frozen frequency sources; retain conservative spelling-only bounds and direct leads."""
import collections as C, gzip,hashlib,json,re,sqlite3,sys
from pathlib import Path
w,d,p,frq=map(Path,sys.argv[1:]);sys.path.insert(0,str(p))
from automatic_frequency import recalc,scan,observation
from replay_raw_ipm_sources import broad,norm
from build_graph import native_suffix
from bind_direct_archive_formations import derive
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):
    with gzip.open(p,'rt') as f:return list(map(json.loads,f))
def pack(p,rows):
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        for x in rows:g.write((json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
rp=d/'frontier126-receipt.json';r=json.loads(rp.read_text())
assert sha(w/'index.sqlite')==r['index_sha256']
rp=d/'frontier126-documentary-routes.jsonl.gz';assert sha(rp)==r['output_sha256']
v=[x for x in load(rp) if x['route']=='outside_archive_documentary_lead_no_membership']
want=C.defaultdict(set)
for x in v:want[x['language']].add(broad(x['word']))
db=sqlite3.connect((w/'index.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
configs=C.defaultdict(dict)
for i,l,pa in db.execute('SELECT id,language,payload FROM ipm_source'):configs[l][i]=json.loads(pa)['lock']
sources=C.defaultdict(dict); status={}
for l in sorted(want):
    for i,src in sorted(configs[l].items()):
        res,st=scan(src,frq/i,want[l],broad,None,None,True)
        sources[l][i]=res;status[i]={'status':st,'approved_sha256':src['sha256'],'word_keys':len(res),'approved_rows':src['records']}
        print(i,st,len(res),flush=True)
dct=C.defaultdict(set); multi=C.defaultdict(set)
for x in v: multi[x['language'],norm(x['word']),x['pos']].add(x['model'])
HOLD=re.compile(r'\b(possibly|probably|perhaps|forse|potrebbe|posiblemente|quizás|peut-être|probablement|or from|ou de|o del|oppure|equivalent to|surface analysis|compare|alternative|cf\.)\b',re.I)
for x in v:
    l,m,wrd=x['language'],x['model'],x['word']
    details={i:observation(src,wrd,sources[l][i].get(broad(wrd),[]),status[i]['status']=='verified_scan',norm) for i,src in sorted(configs[l].items())}
    F,cats=recalc(configs[l],{i:o['IPM'] for i,o in details.items()})
    x['pinned_corpus_spelling_envelope_details']=details
    x['conditional_F_without_positive_lexical_claim']=F
    x['strictly_dominated_even_if_same_model']=F[1]<x['verified_existing_admitted_lower_F']
    x['all_competing_new_models_with_this_headword_pos']=sorted(multi[l,norm(wrd),x['pos']]-{m})
    alt=False; class0=set()
    nonlexical_articles=0
    for a in x['articles']:
        # Each lexical candidate remains a research lead; semantic/owner and
        # exact historical-sense joins are not admitted by this screen.
        glosses=[' '.join(ss) for k,ss in a['slots']]
        obvious_clitic=all(re.search(r'^(?:compound of (?:the infinitive |the imperative |.*?past participle of )|gerund of .*? with |infinitive of .*? with )',g,re.I) for g in glosses)
        if obvious_clitic:
            nonlexical_articles+=1
            continue
        if len(a['slots'])!=1 or not a['etymology'] or HOLD.search(' '.join(a['etymology'])):
            alt=True
        for e in a['edges']:
            lane,j,dl,dw,kind,part,seed,scope=e
            if (seed=='bound_exact_local_scope' and 'suffix' in kind and dl==l):
                direct=db.execute('SELECT m.language,z.word,m.lexeme_id,m.sense_id,b.model_id FROM membership m JOIN lexical_identity z ON z.id=m.lexeme_id JOIN binding b ON b.membership_id=m.id WHERE m.id=?',(scope,)).fetchone()
                if direct and direct[0]==l and norm(direct[1])==dw and direct[4]==m:class0.add('local_exact_documented_later_suffix')
            if seed=='documented_model_named_latin_pivot' and dl=='la' and 'donor' in kind:class0.add('explicit_same_latin_model_pivot')
    x['every_captured_reading_an_inflection_with_clitic']=nonlexical_articles==len(x['articles'])
    x['strong_documentary_research_priority']=bool(class0 and not alt and not x['all_competing_new_models_with_this_headword_pos'])
    x['documentary_routes_to_review']=sorted(class0)
    x['positive_membership_or_frequency_awarded']=False
    x['stronger_branch_or_scope_review_required']=alt
counts=C.Counter(x['language'] for x in v)
def n(x):return ((-x['conditional_F_without_positive_lexical_claim'][1]),-sum(o['observed_exact_spelling_IPM'] or 0 for o in x['pinned_corpus_spelling_envelope_details'].values()),x['model'],x['word'])
strong=sorted([x for x in v if x['strong_documentary_research_priority']],key=n)
out=d/'frontier126-outside-conditional-bounds.jsonl.gz';pack(out,sorted(v,key=lambda x:(x['model'],x['word'],x['pos'])))
hits=sorted([x for x in strong if any(o['observed_exact_spelling_IPM'] is not None for o in x['pinned_corpus_spelling_envelope_details'].values())],key=lambda x:(-max(o['observed_exact_spelling_IPM'] or 0 for o in x['pinned_corpus_spelling_envelope_details'].values()),x['model'],x['word']))
def brief(x):
    return {'model':x['model'],'language':x['language'],'word':x['word'],'pos':x['pos'],'F':x['conditional_F_without_positive_lexical_claim'],
            'model_floor':x['verified_existing_admitted_lower_F'],'routes':x['documentary_routes_to_review'],
            'state_counts':dict(C.Counter(v['state'] for v in x['pinned_corpus_spelling_envelope_details'].values())),
            'positive_spelling_IPM':{k:v['observed_exact_spelling_IPM'] for k,v in x['pinned_corpus_spelling_envelope_details'].items() if v['observed_exact_spelling_IPM']},
            'sourced_articles':[(a['line'],a['raw_sha256'],a['etymology']) for a in x['articles']]}
receipt={'route_input_sha256':sha(rp),'index_sha256':r['index_sha256'],'outside_routes':len(v),'nonlexical_explicit_clitic_rows':sum(x['every_captured_reading_an_inflection_with_clitic'] for x in v),'outside_by_language':dict(counts),'pin_verified_frequency_sources':status,
    'strict_conditional_dominations':sum(x['strictly_dominated_even_if_same_model'] for x in v),
    'strict_dominations_by_language':dict(C.Counter(x['language'] for x in v if x['strictly_dominated_even_if_same_model'])),
    'outside_with_genuine_positive_saved_spelling_observation':sum(any(o['observed_exact_spelling_IPM'] for o in x['pinned_corpus_spelling_envelope_details'].values()) for x in v),
    'strong_documentary_leads':len(strong),'strong_with_positive_spelling_observation':len(hits),'positive_frequency_or_membership_claims':0,
    'closed_global_frontiers':0,'top_research_priorities':[brief(x) for x in hits[:18]],'output_sha256':sha(out)}
(d/'frontier126-spelling-receipt.json').write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
print({k:v for k,v in receipt.items() if k not in ('pin_verified_frequency_sources','top_research_priorities')})
