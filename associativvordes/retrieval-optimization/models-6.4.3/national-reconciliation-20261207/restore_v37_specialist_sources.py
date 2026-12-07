#!/usr/bin/env python3
"""Verify or recover exact public evidence; owner Library originals stay separate."""
import argparse,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get(folder,f,src,pin,byte_range=None,existing_only=False):
    if '/' in f or '\\' in f or not src.startswith('https://'):raise ValueError((f,src))
    out=folder/f
    if out.exists() and sha(out)==pin:return(f,'verified')
    if existing_only:return(f,'owner cache required or content differs')
    fd,dst=tempfile.mkstemp(dir=folder);os.close(fd);tmp=Path(dst)
    try:
        args=['curl','-fLsS','--max-time','60','--max-filesize','45000000','-o',str(tmp)]
        if byte_range:args+=['-r',byte_range]
        subprocess.run(args+[src],check=True)
        if sha(tmp)!=pin:return(f,'public source drift; recover exact cached original')
        os.replace(tmp,out)
        return(f,'restored')
    except subprocess.CalledProcessError:
        return(f,'source temporarily inaccessible')
    finally:tmp.unlink(missing_ok=True)
def main(p):
    folder=p/'source';folder.mkdir(exist_ok=True)
    spec={(name,url,pin,None,False) for name,url,pin in json.loads((p/'source-url-manifest.json').read_bytes())}
    textjobs={}
    for q in map(json.loads,(p/'de-exact-specialist-roles.jsonl').open()):
        s,b=q['sources']
        spec.add((s['raw_file'],s['url'],s['raw_sha256'],None,False))
        spec.add((b['raw_file'],b['url'],b['raw_sha256'],None,True))
        if s['source_text_filename']!=s['raw_file']:
            textjobs[s['source_text_filename']]=(s['raw_file'],s['raw_sha256'],s['extracted_sha256'])
    for j in json.loads((p/'protected-en-valuation-primary-ledger.json').read_bytes())['source_loci']:
        old=j['name'].endswith('.ocr')
        spec.add((j['name'],j['url'],j['sha256'],'0-3999999' if old else None,not old))
    with ThreadPoolExecutor(max_workers=6) as pool:
        for x in pool.map(lambda args:get(folder,*args),sorted(spec)):print(*x,sep='\t')
    for f,(raw,rawpin,pin) in sorted(textjobs.items()):
        a=folder/raw;b=folder/f
        if not a.exists() or sha(a)!=rawpin:continue
        if b.exists() and sha(b)==pin:continue
        b0=subprocess.check_output(['pdftotext','-layout',str(a),'-'])
        if hashlib.sha256(b0).hexdigest()!=pin:raise ValueError('Poppler extraction differs for '+raw)
        t=b.with_suffix('.part');t.write_bytes(b0);os.replace(t,b)
        print(f,'reproduced',sep='\t')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('proof_dir',type=Path);main(p.parse_args().proof_dir)
