"""Nonmutating exact V181 evidence to experimental registry bridge audit."""
import argparse, collections, hashlib, json, sqlite3, pathlib, re
import validator as v

def source(x):
    if not isinstance(x,list):return None
    if len(x)==5 and isinstance(x[0],str) and len(x[0])==64 and isinstance(x[1],int) and isinstance(x[2],int) and isinstance(x[3],str): return tuple(x[:4])
    if len(x)>=5 and x[0] in ('en','de','ru','fr','it','es') and isinstance(x[1],str) and len(x[1])==64 and isinstance(x[2],int) and isinstance(x[3],str) and isinstance(x[4],int): return x[1],x[2],x[4],x[3]
    return None

def findlocators(x):
    if isinstance(x,list):
        e=source(x)
        if e:return {e}
        return set().union(*(findlocators(y) for y in x))
    if isinstance(x,dict):
        out=set()
        ee=x.get('source_sha256'),x.get('line'),x.get('slot'),x.get('raw_sha256')
        if all(y is not None for y in ee) and source([*ee,None]):out.add(ee)
        for k,y in x.items():
            if k in ('source_loci','source_locus','exact_source_reading','intake_identity','published_binding','source'):
                out.update(findlocators(y))
        return out
    return set()

def sha(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    p=argparse.ArgumentParser()
    for arg in ('db','original','first','second','extension','out'): p.add_argument(arg)
    a=p.parse_args()
    dc=sqlite3.connect(pathlib.Path(a.db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    model_ids={r[0] for r in dc.execute('select id from model')}
    exacts=collections.defaultdict(list); byhead=collections.defaultdict(list)
    for id,f,lang,word,mp,model in dc.execute('select m.id,m.family,m.language,l.word,m.payload,b.model_id from membership m join lexical_identity l on l.id=m.lexeme_id left join binding b on b.membership_id=m.id'):
        pl=json.loads(mp)
        if lang not in ('de','en','ru'):continue
        byhead[f,lang,word].append(id)
        for s in findlocators(pl):exacts[f,lang,s].append((id,model))
    orig={v.indexkey(x): x for x in v.load(a.original)}
    old2=[x for x in v.load(a.second) if x['research_status']=='documented_model_reference']
    evidence=v.load(a.first)+old2+v.load(a.extension)
    assert len({v.indexkey(x) for x in evidence})==len(evidence)
    cc=collections.Counter()
    for x in evidence:
        o=orig[v.indexkey(x)]
        word=o['reference'].split('\t')[0]; f=o['family']; lang=o['language']; add=x.get('model_reference')
        exact=exacts[f,lang,source(o['slot']['source'])]
        if len(exact)>1: status='ambiguous_exact_membership'
        elif exact:
            if exact[0][1] == add and add: status='same_exact_binding'
            elif add and add in model_ids: status='exact_membership_review_required'
            elif add: status='missing_model_in_pinned_projection'
            else: status='exact_membership_other_disposition_requires_review'
        elif byhead[f,lang,word]:status='existing_spelling_but_no_exact_membership'
        else:status='no_exact_membership_in_pinned_projection'
        cc[lang,status]+=1
    receipt=dict(legacy_db_sha256=sha(a.db),cumulative_documentary_scopes=len(evidence),projection_counts={lang:{s:n for (l,s),n in sorted(cc.items()) if l==lang} for lang in sorted({l for l,s in cc})},db_modified=False,publish_normative_changes=False,frequencies_reassigned=0)
    pathlib.Path(a.out).write_text(json.dumps(receipt,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
