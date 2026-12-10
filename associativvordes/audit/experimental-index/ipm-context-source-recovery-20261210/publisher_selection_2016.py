#!/usr/bin/env python3
"""Recover the actual document selection from the publisher's 2016 logs.
The prior first-member ZIP heuristic was not the historical selection.
Keep exact document IDs; archive and word-count parity is a separate gate.
"""
import argparse,gzip,hashlib,json,re,zipfile
from pathlib import Path
from replay_opus import J,need,sha,records,write
LOCK={
'en':('3c93fa7513d5287d23d7255a327d16500f501ce0',105732),
'es':('13c37f0250d6caecbbfb0cfd6065579cfbff30c7',76124),
'it':('6d72ece262c72b64a81b7f2ccdff29e3d59a8a5c',41862)
}
def gitsha(p):
    h=hashlib.sha1(f'blob {p.stat().st_size}\0'.encode())
    with p.open('rb') as f:
        while b:=f.read(1048576):h.update(b)
    return h.hexdigest()
def run(a):
    blob,n=LOCK[a.language];need(gitsha(a.log)==blob,'exact publisher process-log Git blob')
    prefix=f'OpenSubtitles2016/xml/{a.language}/'
    rows=[];skipped=0
    with a.log.open(encoding='utf-8-sig') as f:
        for i,line in enumerate(f,1):
            line=line.rstrip('\r\n')
            if line.startswith('Process file '):
                p=line[len('Process file '):]
                need(p.startswith(prefix) and p.endswith('.xml.gz'),'exact publisher source path')
                rel=p[len(prefix):-3]
                need(re.fullmatch(r'[^/\t\r\n]+/[^/\t\r\n]+/[^/\t\r\n]+\.xml',rel) is not None,'valid original document locator')
                rows.append(dict(relative=rel,original_log_line=i,original_path=p))
            elif line.startswith('Ignore file '):skipped+=1
    need(len(rows)==n and len({x['relative'] for x in rows})==n,'unique exact publisher selection')
    need(len({x['relative'].rpartition('/')[0] for x in rows})==n,'one document per movie directory')
    a.out.mkdir(parents=True,exist_ok=False)
    with (a.out/'publisher-selection.jsonl.gz').open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for r in rows:g.write((J(r)+'\n').encode())
    report=dict(year=2016,language=a.language,publisher_commit='525f9b560de45753a5ea01069454e72e9aa541c6',log_git_blob=blob,
                log_sha256=sha(a.log),selected_documents=n,ignored_documents=skipped,
                publisher_selection_recovered=True,selection_sha256=sha(a.out/'publisher-selection.jsonl.gz'),
                archive_membership_verified=False,full_published_surface_count_parity_verified=False,production_changed=False)
    if a.raw:
        with zipfile.ZipFile(a.raw) as z:
            rr={r['relative']:r for r in records(z,a.language)}
            plan=[dict(raw=rr[r['relative']],parsed=None,publisher_log=r) for r in rows if r['relative'] in rr]
            missing=[r for r in rows if r['relative'] not in rr]
        with (a.out/'selection-plan.jsonl.gz').open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
            for r in plan:g.write((J(r)+'\n').encode())
        write(a.out/'missing-documents.json',missing)
        report.update(archive_membership_verified=not missing,archive_matched_documents=len(plan),archive_missing_documents=len(missing),
                      selection_plan_sha256=sha(a.out/'selection-plan.jsonl.gz'),raw_archive_sha256=sha(a.raw))
    write(a.out/'receipt.json',report);print('PUBLISHER_SELECTION',J(report),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--language',choices=('en','es','it'),required=True)
    for k in ('log','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--raw',type=Path);run(p.parse_args())
