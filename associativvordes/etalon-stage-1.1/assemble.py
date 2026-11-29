#!/usr/bin/env python3
"""Reassemble versioned Git payloads; verify hashes before safe extraction."""
import argparse, hashlib, json, os, tarfile, tempfile
from pathlib import Path

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('repository_directory',type=Path);p.add_argument('destination',type=Path);a=p.parse_args();a.destination.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((a.repository_directory/'payload-manifest.json').read_text())
    for file in manifest['files']:
        target=a.destination/file['filename'];assert target.parent==a.destination
        temp=target.with_suffix(target.suffix+'.tmp')
        if target.exists() and digest(target)==file['sha256']:continue
        with temp.open('wb') as out:
            for part in file['parts']:
                src=a.repository_directory/part['path'];assert src.resolve().is_relative_to(a.repository_directory.resolve())
                assert digest(src)==part['sha256'],src
                out.write(src.read_bytes())
        assert digest(temp)==file['sha256'];os.replace(temp,target)
    archive=a.destination/'database.tar.xz'
    with tarfile.open(archive,'r:xz') as t:
        for m in t.getmembers():
            target=(a.destination/m.name).resolve();assert target.is_relative_to(a.destination.resolve()) and (m.isfile() or m.isdir())
        t.extractall(a.destination,filter='data')
    print('Payload SHA-256 verified; database extracted.')
if __name__=='__main__':main()
