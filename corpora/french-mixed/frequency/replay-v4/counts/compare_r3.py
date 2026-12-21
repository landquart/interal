"""Noncorrective delta invariants across original V4/R3 and exactly same V4/R4."""
import sqlite3,json,sys
from pathlib import Path
C=sqlite3.connect(f'file:{sys.argv[1]}?mode=ro',uri=True)
C.execute('ATTACH DATABASE ? AS r4',(f'file:{sys.argv[2]}?mode=ro',))
assert C.execute("SELECT COUNT(*) FROM main.block").fetchone()==(1425,)
assert C.execute("SELECT COUNT(*) FROM r4.block").fetchone()==(1425,)
assert C.execute("SELECT COUNT(*) FROM main.block b JOIN r4.block x USING(idx) WHERE b.sha<>x.sha OR b.docs<>x.docs OR b.source_words<>x.source_words OR b.N<>x.N OR b.counted>x.counted OR x.unknown>b.unknown").fetchone()==(0,)
assert C.execute("SELECT COUNT(*) FROM main.denominator a JOIN r4.denominator b USING(src,genre) WHERE a.N<>b.N OR a.docs<>b.docs OR a.source_words<>b.source_words OR a.unknown<b.unknown").fetchone()==(0,)
assert C.execute("SELECT COUNT(*) FROM main.counts a LEFT JOIN r4.counts b USING(src,genre,lemma,pos) WHERE a.n>COALESCE(b.n,0)").fetchone()==(0,)
assert C.execute("SELECT COUNT(*) FROM r4.uncertain a LEFT JOIN main.uncertain b USING(src,genre,lemma,pos) WHERE a.n>COALESCE(b.n,0)").fetchone()==(0,)
before,after,N=C.execute('SELECT SUM(a.counted),SUM(b.counted),SUM(b.N) FROM main.block a JOIN r4.block b USING(idx)').fetchone()
sources={x:n for x,n in C.execute("SELECT CASE WHEN rule LIKE 'new_r4:%' THEN 'r4_context' ELSE 'au_aux_source_attested' END,SUM(n) FROM r4.evidence WHERE rule LIKE 'new_r4:%' OR rule LIKE 'mwt_written:%' GROUP BY 1")}
assert after-before==sum(sources.values())
print(json.dumps(dict(V4_R3_unchanged=True,paired_blocks=1425,N=N,confirmed_R3=before,confirmed_R4=after,new_confirmed=after-before,by_reason=sources),indent=2))
