#!/usr/bin/env python3
"""Verify or query a German R7 lexeme list without legacy case folding or zero imputation."""
import argparse
import hashlib
import json
from pathlib import Path
import unicodedata as U
import zstandard as Z

PRIVATE=('interal-de-observed-frequency-v1','interal-de-observed-frequency-v1.1','interal-de-observed-frequency-v1.2')
PUBLIC='interal-de-reviewed-global-alphabetic-v1'
POS=frozenset('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN SCONJ VERB X'.split())

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def exact_ipm(n,N):
    q,r=divmod(n*10**12,N)
    q+=int(2*r>N or (2*r==N and q%2))
    return f'{q//10**6}.{q%10**6:06d}'

def inspect(p,digest=None,query=None,wantpos=None,case_suggestions=False):
    actual=sha(p)
    if digest and digest!=actual:raise ValueError('SHA-256 differs from release receipt')
    query=U.normalize('NFC',query) if query is not None else None
    seen=matches=mass=0;last=None;found=[];alts=set()
    with Z.open(p,'rt',encoding='utf-8') as f:
        h=json.loads(next(f));assert isinstance(h,list) and len(h)==2 and h[0]=='header' and isinstance(h[1],dict)
        H=h[1];kind=H['schema']; experimental=kind in PRIVATE
        if not experimental and kind!=PUBLIC:raise ValueError('not the German R7 exact-spelling export schema')
        n=H['observed_N' if experimental else 'denominator'];assert type(n) is int and n>0
        for line in f:
            x=json.loads(line)
            if experimental:
                if x[0]!='global':continue
                _,lemma,upos,count,ipm=x
            else:lemma,upos,count,ipm=x
            k=(lemma,upos)
            if not isinstance(lemma,str) or not lemma or lemma!=U.normalize('NFC',lemma) or upos not in POS or (last is not None and not last<k):
                raise ValueError(f'not a unique ordered NFC lexical key at quantitative row {seen+1}')
            if type(count) is not int or not 0<count<=n or ipm!=exact_ipm(count,n):raise ValueError(f'incorrect count or IPM at quantitative row {seen+1}')
            last=k;seen+=1;mass+=count
            if query is not None and lemma==query and (wantpos is None or upos==wantpos):
                matches+=1;found.append({'lemma':lemma,'upos':upos,'count':count,'IPM':ipm})
            if case_suggestions and query is not None and lemma!=query and lemma.lower()==query.lower():alts.add(lemma)
    if not seen or not 0<mass<=n:raise ValueError('invalid global count mass')
    r={'verified_artifact_sha256':actual,'schema':kind,'N':n,'global_rows':seen,'global_reported_counts':mass,
       'no_case_folding_or_eszett_substitution_in_lookup':True,'mechanical_file_check_not_language_accuracy':True}
    if query is not None:
        r.update({'query':query,'requested_UPOS':wantpos,'exact_observations':found,'missing_is_not_known_zero':not matches,
          'multiple_POS_observations_not_combined':matches>1,'case_suggestions_not_used_for_count':sorted(alts)})
    return r

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('file',type=Path);a.add_argument('--sha256');a.add_argument('--lemma');a.add_argument('--upos',choices=sorted(POS));a.add_argument('--case-suggestions',action='store_true');p=a.parse_args()
    print(json.dumps(inspect(p.file,p.sha256,p.lemma,p.upos,p.case_suggestions),ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
