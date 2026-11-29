#!/usr/bin/env python3
"""Read previously preserved historical decision snapshot, not gold labels."""
import argparse,collections as C,hashlib,json,re,subprocess
from pathlib import Path
from split import J,H,dump,norm
SNAP='audit/associative-history-registry/snapshots/sha256-fe87153c07976f8b4ae02fffee778b5213303cd01d5f8e1f380b08f2d0882374.json'
FILES={SNAP:'250068f12a1eb0f459a616d5aa44e3f453dd19fa',
 'audit/associative-history-registry/COVERAGE.json':'e7629bee283ce9013f2dcddc925b23e691e1bb6f',
 'audit/associative-history-registry/SOURCE-OBSERVATION-REPLAY.json':'275caa17a73c178b26c95d019fc28b04eaae3134',
 'audit/associative-national-correspondences/PROTECTED-CORRESPONDENCES.json':'572c31ebf1538099767e67f3360e4a2ba4796b41',
 'audit/associative-national-correspondences/NATIONAL-CORRESPONDENCE-REGISTRY.json':'b3e512cc675049a1a649b8356beb90dc8e276915'}
REF='4a13ffe867e5b9d2a11ecc761e00179ea61625b1'
FIELDS={'family_id','family_ids','canonical_root_id','canonical_family_id','source_family_id','family_label_id','family','family_scope','root','root_id','query_alias','canonical','normative_form','element','element_id','canonical_id','family_alias'}
def extract(doc):
    # Whole lexical tokens only; preserve unknown scope and count exact
    # references by field. No substring matches, no labels inferred.
    counts=C.Counter();first={};types=C.Counter()
    def add(x,field,p):
        if not isinstance(x,str):return
        form=x
        for pre in ('family:','et11:family:','et11:element:','et11:archive-family:','surface-family:','prefix-family:'):
            if x.startswith(pre):form=x[len(pre):];break
        else:
            if x.startswith('surface:') and len(x.split(':'))==3:form=x.split(':')[-1]
            elif ':' in x:return
        if not re.fullmatch(r'[\w-]+',form,re.UNICODE):return
        k=(norm(form),field);counts[k]+=1;first.setdefault(k,p)
    def walk(x,p=()):
        types[type(x).__name__]+=1
        if isinstance(x,dict):
            for k,v in x.items():
                q=p+(k,)
                if k in FIELDS:
                    if isinstance(v,list):
                        for i,t in enumerate(v):add(t,k,q+(i,))
                    else:add(v,k,q)
                # Explicit family IDs used as map keys.
                if k.startswith('family:'):add(k,'family_map_key',q)
                if isinstance(v,(dict,list)):walk(v,q)
        elif isinstance(x,list):
            for i,v in enumerate(x):
                if isinstance(v,(dict,list)):walk(v,p+(i,))
    walk(doc)
    return counts,first,types
def main():
    a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--output',type=Path,required=True);x=a.parse_args()
    assert subprocess.check_output(['git','-C',str(x.repo),'rev-parse','HEAD'],text=True).strip()==REF
    hits=[];files=[]
    for p,blob in FILES.items():
        f=x.repo/p
        assert subprocess.check_output(['git','hash-object',str(f)],text=True).strip()==blob,p
        doc=J(f);c,first,types=extract(doc)
        for (form,field),n in sorted(c.items()):
            ptr='/'.join(str(v).replace('~','~0').replace('/','~1') for v in first[form,field])
            hits.append({'form':form,'field':field,'occurrences':n,'locator':REF+':'+p+'#/'+ptr})
        files.append({'path':p,'blob':blob,'sha256':H(f),'bytes':f.stat().st_size,'top_keys':list(doc) if isinstance(doc,dict) else None,'traversed':dict(types),'structured_reference_count':sum(c.values()),'unique_form_field_count':len(c)})
    dump(x.output,{'source_commit':REF,'files':files,'hits':hits,'scope':'Structured positive evidence and potential family references from prior historical snapshot/protected research. No inferred use of correct answers from engineering deltas. Prior source archive and unresolved authority not certified by this scan.'})
    print(json.dumps({'files':len(files),'hits':len(hits),'references':sum(r['occurrences'] for r in hits)},sort_keys=True))
if __name__=='__main__':main()
