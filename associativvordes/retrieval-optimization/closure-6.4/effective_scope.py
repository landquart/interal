#!/usr/bin/env python3
"""Read-only overlay-aware scope lookup, no changes to the immutable source catalogue.
Use exact language and spelling for locating decisions; never propagate a decision
from one sense or family to another. IDs and aliases are returned explicitly.
"""
import argparse, json, pathlib as P, sqlite3
from owner_scope import sha, require, PIN

def connect(catalog,overlay,check_pins=True):
    if check_pins:require(sha(catalog)==PIN['catalog'],'catalog pin')
    d=sqlite3.connect(overlay.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);d.row_factory=sqlite3.Row
    d.execute('attach database ? as old',(catalog.resolve().as_uri()+'?mode=ro&immutable=1',))
    if check_pins:require(json.loads(d.execute("select value from meta where key='catalog'").fetchone()[0])==PIN['catalog'],'overlay catalog binding')
    return d

def resolve_family(d,family):
    if family is None:return None
    if ':' in family:return family
    rows=d.execute("select id from family where json_extract(payload,'$.form')=?",(family,)).fetchall()
    require(len(rows)<=1,'ambiguous family')
    return rows[0][0] if rows else 'et11:family:'+family

def lookup(d,language,word,family=None):
    f=resolve_family(d,family);result=[]
    for r in d.execute('''select * from old.decision as p where language=? and lemma=? and (? is null or family=?) and not exists(select 1 from main.supersedes s where s.prior_id=p.id) order by p.id''',(language,word,f,f)):
        result.append(dict(r)|{'source':'immutable_catalog'})
    for r in d.execute('''select e.payload as entry,d.payload as decision from owner_entry e join decision d on d.entry_id=e.id where e.language=? and e.word=? and (? is null or d.family_id=?) order by d.id''',(language,word,f,f)):
        a=json.loads(r['entry']);b=json.loads(r['decision']);result.append(dict(id=b['id'],family=b['family_id'],language=a['language'],lemma=a['word'],sense=a['gloss'],lexeme_id=a['lexeme_id'],sense_id=a['sense_id'],identity_aliases=a['identity_aliases'],eligibility=b['status'],authority=a['authority'],canonical_id=b['canonical_membership_id'],working_membership=None,model_id=b['model_id'],payload=b,source='owner_overlay'))
    return result

def route(d,membership_id):
    r=d.execute('select payload from role_routing where id=?',(membership_id,)).fetchone();return json.loads(r[0]) if r else None

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('catalog',type=P.Path);p.add_argument('overlay',type=P.Path);p.add_argument('language');p.add_argument('word');p.add_argument('--family');a=p.parse_args()
    d=connect(a.catalog,a.overlay);print(json.dumps(lookup(d,a.language,a.word,a.family),ensure_ascii=False,indent=2));d.close()
