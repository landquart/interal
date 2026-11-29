#!/usr/bin/env python3
"""Retrieve exact prior successful run artifacts. No substitution by latest."""
import argparse,hashlib,json,os,tarfile,zipfile,subprocess
from pathlib import Path
from split import H
def main():
    a=argparse.ArgumentParser();a.add_argument('destination',type=Path);x=a.parse_args();d=x.destination
    lock=json.loads((Path(__file__).parent/'input-lock.json').read_text())
    d.mkdir(parents=True,exist_ok=False)
    for artifact in lock['artifacts']:
        z=d/(artifact['name']+'.zip');out=d/artifact['name'];out.mkdir()
        # curl handles authenticated redirect to the signed artifact URL, without
        # forwarding the GitHub token to another host. Never log the token.
        subprocess.run(['curl','-fsSL','--retry','3','-H','Authorization: Bearer '+os.environ['GH_TOKEN'],'-H','Accept: application/vnd.github+json','-o',str(z),'https://api.github.com/repos/landquart/interal/actions/artifacts/'+str(artifact['id'])+'/zip'],check=True)
        assert H(z)==artifact['sha256'],artifact['name']
        with zipfile.ZipFile(z) as q:
            for n in q.namelist():assert (out/n).resolve().is_relative_to(out.resolve()),n
            q.extractall(out)
        z.unlink()
    with tarfile.open(d/'source-snapshot/database.tar.xz','r:xz') as t:
        t.extractall(d,filter='data')
    for n,h in lock['files'].items():assert H(d/n)==h,n
    print('Exact checkpoint artifacts and file SHA-256 verified.')
if __name__=='__main__':main()
