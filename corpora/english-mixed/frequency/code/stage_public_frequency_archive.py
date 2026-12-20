#!/usr/bin/env python3
"""Stage a tested experimental frequency archive as safe Git-sized binary parts."""
import argparse,hashlib,json,shutil,zipfile
from pathlib import Path
import export_stage8 as definition
import stage1_build as base

def run(root,output):
    r=json.loads((root/'release-receipt.json').read_bytes()); check=json.loads((root/'release-zip-check.json').read_bytes())
    if not r['mechanical_gate'] or r['prototype_changes_production']:raise ValueError('Not a tested read-only experimental deliverable')
    archive=root/check['name']; content=set(r['files_sha256']); allowed=set(definition.LISTS)|set(definition.SAFE_QA)|{'qa/'+x for x in definition.EXTRA_QA.values()}
    if not content<=allowed or not set(definition.LISTS)<=content:raise ValueError('Unexpected packaged data location')
    if base.strong(archive)!=check['sha256'] or archive.stat().st_size!=check['bytes']:raise ValueError('Unverified package archive')
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!=content|{'release-receipt.json','SHA256SUMS'}:raise ValueError('bad archive integrity or set')
        for n in content:
            with z.open(n) as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=r['files_sha256'][n]:raise ValueError('mismatched hash in actual archive: '+n)
    output.mkdir(exist_ok=True,parents=True);parts=[];limit=512*1024;h=hashlib.sha256()
    qa=output/'qa';qa.mkdir(exist_ok=True,parents=True)
    for n in ('release-receipt.json','release-zip-check.json','RELEASE_RU.md'):
        shutil.copyfile(root/n,output/n)
    # Copy only public aggregate QA and never the source corpus, clean shards, adjudication packets or annotations.
    for n in sorted(content):
        if not n.startswith('qa/'):continue
        dest=output/n;dest.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(root/n,dest)
    pieces=output/'archive';pieces.mkdir(exist_ok=True)
    with archive.open('rb') as f:
        n=0
        while True:
            b=f.read(limit)
            if not b:break
            n+=1;k=pieces/f'part-{n:04d}.bin';k.write_bytes(b)
            parts.append({'path':str(k.relative_to(output)),'bytes':len(b),'sha256':base.HASH(b)})
    for n,p in enumerate(parts,1):
        q=output/p['path'];d=q.read_bytes()
        if base.HASH(d)!=p['sha256'] or len(d)!=p['bytes']:raise ValueError('staged part read-back failed')
        h.update(d)
    if h.hexdigest()!=check['sha256'] or sum(p['bytes'] for p in parts)!=check['bytes']:raise ValueError('reassembly mismatch')
    m={'filename':archive.name,'sha256':check['sha256'],'bytes':check['bytes'],'parts':parts,'byte_reassembly_confirmed':True,
       'release_status':r['linguistic_gate'],'scope':'Aggregate frequencies and auditable QA only. No raw texts or user-private contexts.',
       'reassembly':'Concatenate parts in listed order, then check archive SHA256 before opening; byte units and per-part digests are recorded.'}
    base.put_json(output/'manifest.json',m)
    (output/'REASSEMBLY.md').write_text('# Reassemble the checked English mixed frequency archive\n\nFrom this directory:\n\n\x60\x60\x60sh\ncat archive/part-*.bin > '+archive.name+'\nprintf \x27'+check['sha256']+'  '+archive.name+'\\n\x27 | sha256sum -c -\n\x60\x60\x60\n\nThe archive contains aggregate results and QA. It is an experimental evaluation output, not a production deployment.\n')
    print(base.dump({'parts':len(parts),'archive_bytes':check['bytes'],'archive_sha256':check['sha256'],'release_status':r['linguistic_gate']}),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('stage8',type=Path);a.add_argument('staging',type=Path);x=a.parse_args();run(x.stage8,x.staging)

