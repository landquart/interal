#!/usr/bin/env python3
"""Index every residual source limitation once; grouping is retrieval, never acceptance."""
import argparse,base64,gzip,json,re,sqlite3
from pathlib import Path
from collections import Counter,defaultdict
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES

def simple(e):
    return ' '.join((e or '').split())
def direct(z):
    tags={'affix','af','blend','clipping','prefix','compound','suffix','back-formation','bor','lbor','der','inh','confix','ety','etymon'}
    n={'also','text','nocat','gloss','t','pos','sort','id','tr','alt','lang','lit','notext','sc'}
    out=[]
    for t in z.get('etymology_templates',[]):
        a=t.get('args',{})
        if t['name'] not in tags:continue
        kv=tuple((k,v) for k,v in sorted(a.items()) if k not in n and isinstance(v,str) and v and len(v)<=110 and not v.startswith('Category:'))
        if kv:out.append((t['name'],kv))
    return sorted(set(out))
def choose(relation,k):
    name,kv=relation
    a=dict(kv)
    if name=='ety' and a.get('2','').startswith(':'):
        src=a.get('2');parts=[i for key,i in kv if key.isdigit() and int(key)>=3]
    else:
        src=name;parts=[i for key,i in kv if key.isdigit() and int(key)>=2]
    donor=src in ('bor','lbor','der','inh',':bor',':inh',':der','etymon') and len(parts)>0
    parts=[i.strip().casefold() for i in parts if i.strip() not in ('','-') and not i.startswith('Proto-')]
    # Named recipient forms are kept verbatim, not transliterated or stem-expanded.
    return (src,tuple(parts),donor)
def packet(home,queue,paths,out):
    out.mkdir(parents=True,exist_ok=True)
    typed={};bare=[]
    for q in load(queue):
        if not q['needs_first_locus']:continue
        l=q['language']
        if not q['lookup_pos']:bare.append(q);continue
        typed[l,q['word'],q['lookup_pos']]=q
    cache=defaultdict(list)
    for lang in sorted({k[0] for k in typed}):
        p=home/'national'/'sealed-source-cache'/f'{lang}-physical-rows.jsonl.gz'
        require(digest(p)==CACHES[lang],'physical source edition drift')
        for q in load(p):
            x=base64.b64decode(q['raw_base64'],validate=True)
            z=json.loads(x); k=z.get('lang_code'),z.get('word'),z.get('pos')
            if k not in typed:continue
            require(sha(x)==q['raw_sha256'],'physical source row changed')
            cache[k].append(dict(line=q['line'],raw_sha256=q['raw_sha256'],ed=q['source_sha256'],source=z))
    scope={}; anchor=defaultdict(list)
    for lane,p in paths.items():
        with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
            scope[lane]=digest(p)
            for m,sc,si,j in db.execute("""select b.model_id,m.id,m.sense_id,m.payload from binding b join membership m
                                         on b.membership_id=m.id where m.language in ('en','de','ru')"""):
                j0=json.loads(j);w=j0.get('word')
                if w and j0.get('documented_first_component'):
                    anchor[lane,m,w.casefold()].append(dict(id=sc,sense=si,word=w,gloss=j0.get('gloss'),
                               first=j0['documented_first_component'],sha256=sha(j.encode())))
    groups=defaultdict(list); stats=defaultdict(Counter); ledger=[]
    for key,q in sorted(typed.items()):
        lang,word,pos=key; sources=cache[key]
        ss=[]
        for a in sources:
            z=a['source']; rs=[(i,x) for i,x in enumerate(z.get('senses',[])) if x.get('glosses') and not x.get('form_of') and not x.get('alt_of')]
            tm=[choose(t,word) for t in direct(z)]
            ss.append(dict(line=a['line'],raw_sha256=a['raw_sha256'],source_sha256=a['ed'],exact_readings=[dict(slot=i,id=x.get('id'),glosses=x['glosses']) for i,x in rs],
                           whole_source_slots=len(z.get('senses',[])),original_pos=pos,literal_etymology=simple(z.get('etymology_text')),structured_routes=tm))
        n=sum(len(x['exact_readings']) for x in ss)
        kind='no_compatible_physical_locus_in_checked_editions' if not ss else ('dependent_or_no_autonomous_sense' if n==0 else
            ('one_independent_source_reading' if n==1 else 'multiple_physical_source_readings'))
        stats[lang][kind]+=1
        for a in q['links']:
            if a['status']!='needs_exact_documentary_work':continue
            f=a['representative_floor'];u=a['ceiling'];m=a['model']; lane=a['lane']
            for row in ss:
                for form,parts,donor in row['structured_routes']:
                    for part in parts:
                        aa=[*anchor[lane,m,part],*anchor[lane,m,part.rstrip('-')]] if part.endswith('-') else anchor[lane,m,part]
                        if not aa:continue
                        model_key=lang,m,part,form
                        y=dict(word=word,pos=pos,lane=lane,reference=a['reference'],source_line=row['line'],physical_hash=row['raw_sha256'],
                               affected_rank=a['kind'],guarded_current_F=[f,u],base_anchors=aa,available_exact_sense_count=n)
                        if y not in groups[model_key]:groups[model_key].append(y)
        ledger.append(dict(language=lang,word=word,pos=pos,source_status=kind,source_coverage=ss,links=q['links'],
                        zero_frequency_not_inferred=True,no_admission_or_role_inferred=True))
    for q in bare:
        stats[q['language']]['untyped_identity_do_not_infer_POS']+=1
        ledger.append(dict(language=q['language'],word=q['word'],pos=None,source_status='untyped_identity_do_not_infer_POS',
                           source_coverage=[],links=q['links'],zero_frequency_not_inferred=True,no_admission_or_role_inferred=True))
    paths={}
    rows=[]
    for k,v in groups.items():
        l,m,p,t=k;distinct={(a['word'],a['pos']) for a in v}
        rows.append(dict(language=l,model=m,shared_exact_lexical_locator=p,documentary_template=t,records=v,
                         head_pos_distinct=len(distinct),projections=len(v),semantic_join_still_required=True,
                         decisive_potential=sum(1 for a in v if (f:=a['guarded_current_F'][0]) is None or a['guarded_current_F'][1]>=f)))
    rows.sort(key=lambda q:(-q['head_pos_distinct'],-q['decisive_potential'],q['language'],q['model'],q['shared_exact_lexical_locator'],q['documentary_template']))
    for k,v in [('all-exact-source-limit-triage',ledger),('prioritized-shared-physical-source-groups',rows)]:
        f=out/(k+'.jsonl.gz');b=gzip.compress(''.join(canon(x)+'\n' for x in v).encode(),mtime=0);f.write_bytes(b[:9]+bytes([255])+b[10:])
        paths[k]=dict(sha256=digest(f),rows=len(v))
    result=dict(baseline_sha256=scope,input_queue_sha256=digest(queue),counts={k:dict(v) for k,v in sorted(stats.items())},
           distinct_witness_linked_group_count=len(rows),records=paths,
           classification_basis='lookup word/POS only; not unique memberships, no false certainty from missing sources')
    (out/'receipt.json').write_text(canon(result)+'\n')
    print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('home','out','queue','less','cond'):p.add_argument('--'+x,type=Path,required=True)
    a=p.parse_args();packet(a.home,a.queue,{'less':a.less,'cond':a.cond},a.out)
