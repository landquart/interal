#!/usr/bin/env python3
"""URL alias/overlap control, independent from the text-identity and shingling checks; outputs aggregates only."""
import argparse, collections, json, os, subprocess, urllib.parse
from pathlib import Path
def run(path):
    resolved=0; complete=0; distinct=collections.defaultdict(set); rawgroups=collections.defaultdict(set); missing=0; candidate_cross=collections.Counter()
    with subprocess.Popen(['zstd','-qd','-c','--',str(path)],stdout=subprocess.PIPE) as p:
        for line in p.stdout:
            d=json.loads(line);u=d.get('original_url') or d.get('url')
            if not u: missing+=1; continue
            if 'original_url' in d: resolved+=1
            q=urllib.parse.urlsplit(u); raw=(q.hostname or '',q.path.rstrip('/'),q.query,q.fragment)
            distinct[raw].add((d['genre'],d['source']))
            # Shared download URLs can refer to distinct archive members. Preserve the member for this second pass.
            origin=d.get('origin') or {}; member=origin.get('member') if isinstance(origin,dict) else None
            rawgroups[(raw, member or '')].add((d['genre'],d['source']));complete+=1
        if p.wait():raise ValueError('bad zstd stream')
    for urls,sources in rawgroups.items():
        if len(sources)>1:candidate_cross[' / '.join(sorted(g+':'+s for g,s in sources))]+=1
    return {'inspected_record_urls':complete,'records_without_url':missing,'archived_url_aliases_resolved':resolved,'unqualified_urls_shared_across_sources':sum(len(v)>1 for v in distinct.values()),'cross_source_urls_after_archive_member_resolution':sum(candidate_cross.values()),'pairs':dict(candidate_cross),'note':'Compares exact canonical host/path/query/fragment after Archive-It source resolution; OANC rows identify archive members. A unique URL is not by itself proof of unique wording.'}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('corpus');a.add_argument('output');x=a.parse_args();d=run(x.corpus);Path(x.output).write_text(json.dumps(d,indent=2,sort_keys=True)+'\n');print({k:v for k,v in d.items() if k not in ('pairs','note')})
