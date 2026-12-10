#!/usr/bin/env python3
"""Compare the original publisher XML reader to its entire locked count vector.
A different CLR or archive content may still produce discrepancies. Never use
partial parity, surface observations, or model predictions as lexical IPM.
"""
import argparse,collections as C,gzip,json,subprocess,zipfile
from pathlib import Path
from replay_publisher_2016 import load_selection,select_exact,ARCHIVE
from replay_opus import published,sha,write,gz_write,need
from inspect_opus import records,BASE

def run(a):
    a.year=2016
    wanted,N=published(a)
    rows=load_selection(a.selection,a.language)
    expected_size,etag=ARCHIVE[a.language]
    need(a.raw.stat().st_size==expected_size,'locked archive size')
    etags=[x.partition(':')[2].strip() for x in a.headers.read_text(encoding='latin1').splitlines() if x.lower().startswith('etag:')]
    need(etags and etags[-1]==etag,'locked archive ETag')
    a.out.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(a.raw) as z:
        matched,missing=select_exact(rows,records(z,a.language))
    gz_write(a.out/'selection-plan.jsonl.gz',matched)
    gz_write(a.out/'missing-documents.jsonl.gz',missing)
    report=dict(year=2016,language=a.language,selected_documents=len(rows),missing_documents=len(missing),
                matched_documents=len(matched),archive_membership_verified=not missing,
                publisher_frequency_sha256=sha(a.frequency),source_archive_sha256=sha(a.raw),
                eligible_count=N,full_published_surface_count_parity_verified=False,
                actual_lexical_IPM_certified=False,sense_IPM_certified=False,production_changed=False)
    if not missing:
        plan=a.out/'plan.txt'; words=a.out/'wanted.txt'; hist=a.out/'observed.tsv'
        plan.write_text(''.join(x['name']+'\n' for x in matched),encoding='utf8')
        words.write_text(''.join(w+'\n' for w in sorted(wanted)),encoding='utf8')
        subprocess.run(['dotnet',str(a.program),str(a.raw),str(plan),str(words),str(hist),str(a.workers)],check=True)
        obs={}
        for line in hist.read_text(encoding='utf8').splitlines():
            w,n=line.rsplit('\t',1); need(w in wanted and w not in obs and int(n)>0,'unique eligible native row');obs[w]=int(n)
        docs,total,runtime=Path(str(hist)+'.meta').read_text().strip().split('\t')
        need(int(docs)==len(matched),'complete document replay')
        diff=[dict(surface=w,expected=n,replayed=obs.get(w,0),difference=obs.get(w,0)-n) for w,n in wanted.items() if obs.get(w,0)!=n]
        gz_write(a.out/'surface-parity-disagreements.jsonl.gz',diff)
        report.update(runtime=runtime,all_raw_tokens=int(total),replayed_eligible_count=sum(obs.values()),
                      mismatched_surface_rows=len(diff),absolute_count_error=sum(abs(x['difference']) for x in diff),
                      full_published_surface_count_parity_verified=not diff,
                      malformed_documents=len(Path(str(hist)+'.malformed').read_text().splitlines()),
                      state='exact_surface_parity_context_not_certified' if not diff else 'publisher_algorithm_replay_parity_failed')
        # Retain exact observed counts and source locators, not subtitle text.
        gz_write(a.out/'observed-counts.jsonl.gz',(dict(surface=w,count=n) for w,n in sorted(obs.items())))
        plan.unlink();words.unlink();hist.unlink()
    else:report['state']='publisher_documents_missing'
    write(a.out/'receipt.json',report);print('PUBLISHER_CLR_RECEIPT',json.dumps(report,ensure_ascii=False,sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--language',choices=('en','es','it'),required=True)
    for k in ('selection','frequency','raw','headers','program','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--workers',type=int,default=4);run(p.parse_args())
