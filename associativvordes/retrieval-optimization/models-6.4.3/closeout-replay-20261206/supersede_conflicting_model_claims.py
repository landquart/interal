"""Preserve original source packets but deactivate exact proofs with contrary primary evidence."""
import gzip,hashlib,json,sys
from pathlib import Path
C=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
p=Path(sys.argv[1]); manifest=p/'model-packets.tsv'
spec={
  'fr-exact-formation-tail-delta.jsonl.gz':(
    'b4b4cb917a08546fbf7bd702cbc524ecafba2532f53f6a4ea4b09837cbe4de1d','et11:membership:13117',
    'carnage','Académie and TLFi trace the massacre word to Norman–Picard charnage of char, TLFi allows Provençal influence; the frozen exchange derived it directly from Latin carnaticum. The recipient formative is not established by suffix ancestry alone.',
    ['https://www.dictionnaire-academie.fr/article/A9C0855','https://www.cnrtl.fr/etymologie/carnage/nom']),
  'es-authority-conflict-followup-delta.jsonl.gz':(
    'c5a8681e2ec6861933004797e75ced2ade01d61476aa66f174a6990aac470be6','et11:membership:13045',
    'panettone','DHLE documents the Spanish loan and traces Italian panettone via diminutive panetto; Treccani analyzes Milanese panattón directly from pane. The initial productive element differs (-etto vs direct augmentative), not a basis for a unique model.',
    ['https://www.rae.es/dhle/panetone','https://www.treccani.it/vocabolario/panettone/'])
}
old=manifest.read_text().splitlines(); replace={}; sealed=[]
for name,(locked,scope,word,reason,sources) in spec.items():
    raw=b''.join(x.read_bytes() for x in sorted(p.glob(name+'.part-*')))
    assert hashlib.sha256(raw).hexdigest()==locked and locked+'\t'+name in old
    lines=[(json.loads(x),x) for x in gzip.decompress(raw).splitlines(keepends=True)]
    retired=[x for x,_ in lines if x['scope']==scope]; assert len(retired)==1 and retired[0]['word']==word
    filtered=gzip.compress(b''.join(raw for x,raw in lines if x['scope']!=scope),mtime=0)
    revision=name.replace('.jsonl.gz','-r2.jsonl.gz')
    for n,i in enumerate(range(0,len(filtered),12000)):
        (p/(revision+f'.part-{n:02d}')).write_bytes(filtered[i:i+12000])
    newhash=hashlib.sha256(filtered).hexdigest(); replace[locked+'\t'+name]=newhash+'\t'+revision
    sealed.append(dict(scope=scope,word=word,original_packet_sha256=locked,active_packet_sha256=newhash,
        status='not_uniquely_documented',prior_evidence=retired[0],counter_evidence=reason,secondary_source_urls=sources,
        changes_membership=False,changes_frequency=False,retained_for_full_index=True))
manifest.write_text(''.join(replace.get(x,x)+'\n' for x in old))
(p/'superseded-conflicting-model-claims.json.gz').write_bytes(gzip.compress((C(sealed)+'\n').encode(),mtime=0))
