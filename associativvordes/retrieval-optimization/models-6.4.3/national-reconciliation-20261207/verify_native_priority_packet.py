#!/usr/bin/env python3
"""Verify frozen native-document notes and exact worklist origins, with no pruning."""
import argparse, base64, hashlib, json, sqlite3
from pathlib import Path
from build_pinned_national_source_cache import SOURCE_PINS
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon, digest, require

def audit(root,cache,packet):
    records=json.loads(packet.read_text()); ready={}
    for l in ['de','ru']:
        m=json.loads((cache/f'{l}-manifest.json').read_text())
        s=cache/f'{l}-physical-rows.jsonl.gz'
        require(digest(s)==m['output_sha256'] and m['dictionary_sha256']==SOURCE_PINS[l],'sealed native cache differs')
        ready[l]={x['line']:x for x in load(s)}
    queues={}
    for lane in ['less','cond']:
        queues[lane]={hashlib.sha256(canon(x).encode()).hexdigest():x for x in
                      load(root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz')}
    out=[]
    for r in records:
        l,w=r['language'],r['word']
        verified=[]
        for head in r.get('frozen_head',[]):
            match=ready[l][head['line']]
            raw=base64.b64decode(match['raw_base64'],validate=True)
            j=json.loads(raw)
            require(j['word']==w and j['pos']==head['pos'] and j['lang_code']==l and
                    hashlib.sha256(raw).hexdigest()==head['sha256']==match['raw_sha256'],'native physical identity')
            require([v.get('glosses',[]) for v in j['senses']]==[v.get('glosses',[]) for v in head['senses']],'sense content differs')
            verified.append(dict(line=head['line'],raw_sha256=head['sha256']))
        links=[]
        for loc in r['worklist_links']:
            q=queues[loc['lane']][loc['record_sha256']]
            require((q['family'],q['language'],q['model'],q['reference'],q['kind'])==
                    (loc['family'],l,loc['model'],loc['reference'],loc['kind']) and
                    loc['origin'] in q['possible_origins'] and loc['origin']['word']==w,'not exact candidate evidence')
            links.append(loc)
        if 'membership' in r:
            for lane in ['less','cond']:
                db=root/'current'/lane/'index.sqlite'
                with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as c:
                    row=c.execute('select m.sense_id,m.lexeme_id,b.model_id,m.payload from membership m join binding b on m.id=b.membership_id where m.id=?',
                                  (r['membership'],)).fetchone()
                    require(row and row[:3]==(r['sense'],r['lexeme'],r['model']) and
                            hashlib.sha256(row[-1].encode()).hexdigest()==r['membership_payload_sha256'][lane],
                            'documented native witness not exact')
        out.append(dict(word=w,language=l,notes_status=r['status'],verified_source=verified,verified_worklist_links=links,scope_wholesale_closed=False))
    return dict(packet_sha256=digest(packet),proof_notes=out,membership_changed=False,ranking_changed=False)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--packet',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.write_text(canon(audit(a.root,a.cache,a.packet))+'\n')
