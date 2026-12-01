#!/usr/bin/env python3
"""Verify all four nested source-native prefixes; measure candidate workload skew."""
import hashlib,json,math,sqlite3,sys,tempfile,zipfile
from pathlib import Path
archives,manifest=map(Path,sys.argv[1:3])
gate=json.loads(manifest.read_text()); sha=lambda b:hashlib.sha256(b).hexdigest()
a=next(a for a in gate['artifacts'] if a['scope']=='native anchors')
p=archives/f"github-actions-artifact-{a['id']}.zip"; assert sha(p.read_bytes())==a['sha256']
with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(p) as z:z.extract('anchors.sqlite',tmp)
    p=Path(tmp)/'anchors.sqlite'; g=gate['proposals']; assert sha(p.read_bytes())==g['sourceDatabasePins']['native']
    with sqlite3.connect(p) as db:
        assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
        rows=list(db.execute('select id,language,priority,selected from anchor order by priority,id'))
        assert len(rows)==g['denominator']
        assert all(sha((g['seed']+':'+i).encode())==h for i,l,h,s in rows)
        prefixes={}
        for pct,pin in g['prefixes'].items():
            k=math.ceil(len(rows)*int(pct)/100); h=sha('\n'.join(r[0] for r in rows[:k]).encode())
            assert (k,h)==(pin['units'],pin['sha256']); prefixes[pct]={'units':k,'sha256':h}
        selected={i for i,l,h,s in rows if s}
        assert selected=={r[0] for r in rows[:prefixes['1']['units']]}=={a for a, in db.execute('select anchor from completed')}
        counts=dict(db.execute('select anchor,count(*) from candidate group by anchor')); assert set(counts)<=selected
        sizes=sorted(counts.get(a,0) for a in selected)
        languages=dict(db.execute('select language,count(*) from candidate group by language')); assert set(languages)=={'en','de','fr','es','it','ru'}
        assert sum(sizes)==sum(languages.values())==9442
        assert db.execute('select count(*) from evidence where anchor not in (select anchor from completed)').fetchone()[0]==0
        evidence=dict(db.execute('select kind,count(*) from evidence group by kind')); assert sum(evidence.values())==15041
        print(json.dumps({'schema':'stage61-prefix-recheck/1','prefixes':prefixes,'anchorSourceLanguagesFull':len({l for i,l,h,s in rows}),'anchorSourceLanguagesSample':len({l for i,l,h,s in rows if s}),'candidateOccurrencesByLanguage':languages,'evidenceByType':evidence,'candidateCountPerAnchor':{'min':sizes[0],'median':sizes[len(sizes)//2],'max':sizes[-1],'zero':sizes.count(0)},'normativeRepresentativeness':None,'scientificAcceptance':False},sort_keys=True,indent=2))
