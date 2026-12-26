"""D424 bounded r21 research pilot. No changes to main, D423, scores or unscoped members.
Use xlrd and the r19 private licensed build, original 112-root table, D423 and
https://wordnetcode.princeton.edu/standoff-files/morphosemantic-links.xls .
Sources: Princeton WordNet, D423, Batsuren et al. MorphyNet (CC BY-SA 3.0),
Wiktionary via Wiktextract/Kaikki, frozen en.gz line 211456. No source text bundled.
PDF pp.25–26,29: related reading, not equivalent gloss or a numeric association.
Only a confirmed parent's same POS/meaning can anchor inheritance of its
validated spelling correspondence. Other rows fail this particular bridge
(position noun/verb; act decree/perform; flux noun/verb); not negative decisions.
FR frozen Demonette-2 file SHA 761f98f3432e058f1e59d8c97a47e7bf47d0bdea9d794d2387bfe5e5b1f302c2:
4075 same-family relations, none populated the checked concrete/semantic fields.
Neither an absent source hit nor a different gloss is grounds to remove a member.
"""
import csv,sqlite3,collections,xlrd,json,hashlib
from pathlib import Path
import os,struct
base=Path(os.environ.get('D424_WORK','/workspace/library-files/primary_restore'))
def db(p):return sqlite3.connect((base/p).resolve().as_uri()+'?mode=ro',uri=True)
t=collections.defaultdict(set)
for r in csv.DictReader((base/'target-112.tsv').open(),delimiter='\t'):t[r['PWN30_synset']].add(r['root'])
d=db('d423.sqlite');a=db('auxiliary/r19-final-licensed-private.sqlite');m=collections.defaultdict(list);matches=[]
for i,line in enumerate((base/'auxiliary/research13/morphynet/eng/eng.derivational.v1.tsv').open(),1):
 x=line.rstrip().split('\t');m[tuple(x[:2])].append(i)
xls=Path(os.environ.get('D424_MSL','/tmp/interal-r21-morphosemantic.xls')); assert hashlib.sha256(xls.read_bytes()).hexdigest()=='6fd954785e04295c62ab7dd81a802f4bc53ce90e39a1fa0e33e23cd3db99068b'
s=xlrd.open_workbook(str(xls)).sheet_by_index(0)
for i in range(1,s.nrows):
 k,v,rel,j,w,g,h=s.row_values(i);P=lambda z:('%09d'%int(z))[1:]+('-v' if ('%09d'%int(z))[0]=='2' else '-n')
 for parent,ps,child,cs,pg,cg in [(k,P(v),j,P(w),g,h),(j,P(w),k,P(v),h,g)]:
  p=parent.split('%')[0];c=child.split('%')[0]
  for root in t[ps]:
   for mid in m.get((p,c),[]):
    for r in d.execute("select id,family,gloss,correspondence_form from record_path where active and disposition='catalogue' and word=? and language='en' and family like ?",(p,'%:'+root)):
     form=r[3]
     if not form or not(p.startswith(form) and c.startswith(form)):continue
     hits=list(a.execute("select shard,child_ordinal,parent_ordinal,family from licensed_morphynet_route_local where shard like 'members/en/%' and source_row=?",(mid,)))
     if hits:matches.append([root,r[0],p,pg,r[2],c,cg,rel,form,i+1,parent,child,hits])

assert len(matches)==5 and sum(len(x[-1]) for x in matches)==30
assert len({(r[0],r[1]) for x in matches for r in x[-1]})==18
# Manually verified result applies to one word sense and one D423 family, not to every member of its surface bucket.
SUPPORTED={"d423_root":"merc","target":"trade","scope":"retail trader","source_parent":"et11:membership:7066","source_child":"en-merchandiser-en-noun-TjCpFnvB","exclude_from_this_proof_only":"en-merchandiser-en-noun-XdClDoid","princeton_xls_row":1536,"v5_address":["members/en/91.json.gz",7939,7937],"status":"research_evidence_not_D423_decision"}
assert any(x[1]==SUPPORTED["source_parent"] and x[5]=="merchandiser" and x[7]=="agent" and x[8]=="merch" and x[9]==1536 and any(list(z[:3])==SUPPORTED["v5_address"] for z in x[-1]) for x in matches)
ety={(p,j) for p,j in a.execute("select shard,ordinal from supplementary_direct_source")}; weak=set()
for p,mask in a.execute('select path,overlay from v5_evidence_shard'):
 for j,b in struct.iter_unpack('<IB',mask):
  if b&2:ety.add((p,j))
  if b&1:weak.add((p,j))
rows=list(a.execute('select shard,child_ordinal,parent_ordinal from formal_route_lookup')); children={(p,c) for p,c,pa in rows}
assert (len(ety),len(rows),len(children),len(ety&children),sum((p,c) in ety and (p,pa) in ety for p,c,pa in rows))==(15092,101785,92232,125,34)
print(json.dumps(SUPPORTED,ensure_ascii=False));print("5 sense-pair hits, 30 address occurrences, 18 distinct child addresses, 1 manually scope-verified.")
