#!/usr/bin/env python3
"""Regenerate the API inputs for pinned revision verification."""
import argparse, concurrent.futures, json, pathlib, urllib.parse, urllib.request
p=argparse.ArgumentParser()
p.add_argument('manifest',type=pathlib.Path)
p.add_argument('destination',type=pathlib.Path)
a=p.parse_args()
a.destination.mkdir(parents=True,exist_ok=True)
def fetch(case):
    q=urllib.parse.urlencode(dict(action='query',prop='revisions',rvprop='ids|timestamp|content',
        rvslots='main',revids='|'.join(str(r[0]) for r in case['revisions']),format='json',formatversion=2))
    req=urllib.request.Request('https://en.wiktionary.org/w/api.php?'+q,
        headers={'User-Agent':'Interal-documentary-replay/1.0'})
    with urllib.request.urlopen(req,timeout=25) as x: raw=x.read()
    rows=[r['revid'] for page in json.loads(raw)['query']['pages'] for r in page.get('revisions',[])]
    if set(rows)!={r[0] for r in case['revisions']} or len(rows)!=len(case['revisions']):
        raise ValueError('incomplete revision response')
    (a.destination/(case['reference']+'-txt0.json')).write_bytes(raw)
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    list(pool.map(fetch,[c for c in json.loads(a.manifest.read_text()) if 'revisions' in c]))
