#!/usr/bin/env python3
"""Route known normative records to exact historical source anchors.
Do not infer a normative element from an anchor or transfer membership from spelling.
All matching historical IDs are kept; the donor sense and lexical type remain unverified.
"""
import collections, json, sqlite3, unicodedata, time
from full_carriers import R,O,sha,check,save

def main():
 t=time.monotonic(); inp=R/'root-origin-input.json'; spec=json.loads(inp.read_text());catalog=O/'experimental-index.sqlite';owner=json.loads((O/'owner-decisions.json').read_text());check(sha(catalog)==owner['catalog_sha256_after'],'catalog lock')
 d=sqlite3.connect(catalog.resolve().as_uri()+'?mode=ro',uri=True);rows=spec['records'];check(len(rows)==20 and len({x[0] for x in rows})==20,'root register')
 index=collections.defaultdict(list)
 for i,l,w,g in d.execute("select id,language,form,gloss from unit where source_role='historical_anchor' order by id"):
  index[l,unicodedata.normalize('NFC',w)].append((i,g))
 out=O/'registered-origin-routing.sqlite';tmp=out.with_suffix('.partial');check(not out.exists() and not tmp.exists(),'preserve prior checkpoint')
 q=sqlite3.connect(tmp);q.execute('pragma foreign_keys=on');q.executescript('''create table register(id text primary key,word text,origin_language text,origin_form text,lexical_type_status text,origin_caveat text);create table anchor_route(root_id text references register(id),source_unit text,source_gloss text,route_status text,primary key(root_id,source_unit));create table candidate_route(root_id text,source_unit text,candidate text,primary key(root_id,source_unit,candidate),foreign key(root_id,source_unit) references anchor_route(root_id,source_unit));create table meta(key text primary key,value text);''')
 summary=[]
 with q:
  for i,w,l,origin,standalone,ruling in rows:
   status='owner_excluded_internationalism' if ruling=='internationalism' else 'bound_nonstandalone' if not standalone else 'lexical_type_pending'
   caveat=spec['origin_caveats'].get(i);q.execute('insert into register values (?,?,?,?,?,?)',(i,w,l,origin,status,caveat));matches=index[l,unicodedata.normalize('NFC',origin)];nc=0
   for a,g in matches:
    q.execute('insert into anchor_route values (?,?,?,?)',(i,a,g,'exact_origin_spelling_sense_unverified'))
    # Blocked roots retain the source anchors but do not enter associative retrieval.
    if status=='lexical_type_pending':
     cc=list(d.execute('select id from candidate where unit=? order by id',(a,)));q.executemany('insert into candidate_route values (?,?,?)',((i,a,c) for c, in cc));nc+=len(cc)
   summary.append({'root_id':i,'word':w,'type_status':status,'source_anchor_count':len(matches),'candidate_routes':nc,'origin_caveat':caveat})
  q.execute('insert into meta values (?,?)',('source_blob',spec['source_blob']));q.execute('insert into meta values (?,?)',('input_sha256',sha(inp)));q.execute('insert into meta values (?,?)',('catalog_sha256',sha(catalog)))
 check(q.execute('pragma integrity_check').fetchone()==('ok',) and not q.execute('pragma foreign_key_check').fetchall(),'routing integrity');check(not q.execute("select 1 from candidate_route join register on root_id=id where lexical_type_status<>'lexical_type_pending'").fetchone(),'blocked root routed')
 counts={n:q.execute('select count(*) from '+n).fetchone()[0] for n in ('register','anchor_route','candidate_route')};q.close();d.close();tmp.replace(out)
 result={'schema':'stage64-registered-origin-routing/1','input_sha256':sha(inp),'catalog_sha256':owner['catalog_sha256_after'],'source_blob':spec['source_blob'],'counts':counts,'roots':summary,'normative_acceptance_inferred':0,'new_membership_decisions':0,'seconds':time.monotonic()-t,'sha256':sha(out),'bytes':out.stat().st_size};save(O/'registered-origin-routing-receipt.json',result);print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
