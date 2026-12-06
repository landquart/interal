#!/usr/bin/env python3
"""Apply exact previously conditional, non-owner-protected first-formation preferences.
Keep their historical alternatives as explicit conditional competition, not certificates.
No authoritative tables or frequency observations are rewritten.
"""
import argparse,sqlite3,json,gzip,hashlib,collections
from pathlib import Path

def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def readgz(p):return json.load(gzip.open(p,'rt'))
def ro(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)

def run(index,owner,neutral,queue,out):
    assert sha(index)=='5f01b94fed29da5f3ad5a8114a71c69330095d59efa69c3962bbae2b759706ea'
    assert sha(owner)=='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
    assert sha(neutral)=='eb5588e01d7b84cabbf57dab71e5387e2197f561e3eaf24ffa2e73382669f99d'
    src=ro(index);base=ro(owner); q={r['id']:r for r in map(json.loads,gzip.open(queue,'rt'))}; prev={r['scope']:r for r in readgz(neutral)['cases']}
    specs={
      3655:('stage643:model:dic:en:latin-pivot:dicto','-t-:frequentative',['dicere','dictare','*indictare','enditer','enditen','indict'],[], 'AHD explicitly traces the legal verb via enditen and *indictare, and indite via dictare; the FEW alternative does not establish a directional edge.'),
      12987:('stage643:model:pan:en:donor-french-suffix:occupational:-etier','-etier',['panis','pain/pan','panetier','paneterie','pantry'],[], 'AHD and TLFi document the French lexical chain and the first -etier formation. Medieval Latin panataria remains a possible conduit, not independently established as the first formation.'),
      4210:('stage643:model:fin:en:prefix:intensive:re','re-',['finis','Old French fin (adj.)','English fine (adj.)','fine (v.)','refine'],[['https://www.oxfordlearnersdictionaries.com/definition/english/refine','Word Origin: re- plus the verb fine, under French raffiner influence'],['https://www.etymonline.com/word/refine','Native re- plus obsolete fine verb, from fine adjective'],['https://www.dictionnaire-academie.fr/article/A9F0803','Fin adjective from finis, supreme degree']], 'Use the first documented overt lexical formative, re-, in the preferred English formation, consistent with the previously accepted French prefix analysis; the unmarked category conversion is retained in the historical path. Alternative finire/backformation and French donor routes are not silently excluded.'),
      4217:('stage643:model:fin:en:prefix:intensive:re','re-',['finis','Old French fin (adj.)','English fine (adj.)','fine (v.)','refine','refinement'],[['https://www.oxfordlearnersdictionaries.com/definition/english/refine','Word Origin'],['https://www.etymonline.com/word/refinement','Refinement from refine + -ment'],['https://www.ahdictionary.com/word/search.html?q=refinement','Exact act/result/state senses']], 'Same preferred earliest formation as refine; later -ment does not create another model.'),
      4225:('stage643:model:fin:de:prefix:direction:ad','ad-',['finis','French fin (adj.)','affiner','raffiner','raffinerie','German Raffinerie'],[['https://www.duden.de/rechtschreibung/Raffinerie','Herkunft: French raffinerie; production plant'],['https://www.cnrtl.fr/etymologie/raffinerie','Derived from raffiner + -erie'],['https://www.cnrtl.fr/etymologie/raffiner','Earlier affiner'],['https://www.cnrtl.fr/etymologie/affiner','Adjective fin']], 'The immediate French donor is explicitly identified. Follow the established French fin:ad model; conversion and finire hypotheses are retained as conditional alternatives, not erased.'),
    }
    rows=[]
    for n,(mid,comp,chain,sources,note) in specs.items():
        i=f'et11:membership:{n}';e=q[i];assert e['protected']
        r=src.execute('select payload,protected from residual where id=?',(i,)).fetchone();assert r and r[1]==0 and json.loads(r[0])['disposition']=='conditional_historical_alternatives'
        d=base.execute('select payload from archival_diagnostic where id=?',(i,)).fetchone();d=json.loads(d[0]);assert d['effective_state']=='derivative_working_only'
        assert (d['lexeme_id'],d['family_id'],d['language'],d['word'])==tuple(e[k] for k in ('lexeme','family','language','word'))
        for sql,args in [("select 1 from owner_decision o join owner_entry e on o.entry_id=e.id where o.status='excluded' and e.language=? and e.word=?",(e['language'],e['word'])),('select 1 from batch_owner_review where scope_id=?',(i,)),('select 1 from catalog_owner_decision_history where id=?',(i,))]:assert not base.execute(sql,args).fetchone(),i
        assert not src.execute('select 1 from owner_model_resolution where scope=?',(i,)).fetchone()
        assert not src.execute('select 1 from membership where id=?',(i,)).fetchone()
        p=prev.get(i,prev['et11:membership:4210']);
        if i in prev:assert p['gloss']==d['gloss'] and p['sqlite_protected'] is False
        f=src.execute("select language,word,F_lower,F_upper,json_extract(payload,'$.typed_frequency') from ipm_lexeme where id=?",(e['lexeme'],)).fetchone();assert f[:2]==(e['language'],e['word'])
        row=dict(e,scope=i,sense=d['sense_id'],authority='reviewed_neutral_preferred_formation',documented_model=mid,documented_first_component=comp,first_component_proven=False,development_only=True,membership_changed=False,frequency_transferred=False,preferred_working_only=True,prior_conditional_hypotheses=json.loads(r[0])['hypotheses'],proof={'archive_gloss':d['gloss'],'exact_authorized_scope_locus':d['locator'],'chain':chain,'prior_documentary_case':p,'new_documentary_sources':sources,'reason':note,'no_owner_protection_override':True,'alternatives_retained':True},F=list(f[2:4]))
        rows.append(row)
    out.mkdir();packet=out/'preferred-models.jsonl.gz';packet.write_bytes(gzip.compress((''.join(canon(r)+'\n' for r in rows)).encode(),mtime=0));digest=sha(packet)
    dst=sqlite3.connect(out/'index.sqlite');src.backup(dst);dst.execute('pragma foreign_keys=on');dst.execute('create table direct_preferred_model(scope text primary key,model_id text not null,lexeme_id text not null references ipm_lexeme(id),F_lower real not null,F_upper real not null,payload text not null,check(F_lower>=0 and F_upper<=100 and F_lower<=F_upper)) without rowid')
    # No bypass of previous conditional gate. Preferred model is materialized in a separate
    # research relation and used in a separate F-only scenario; ordinary binding stays certified only.
    for r in sorted(rows,key=lambda x:x['scope']):dst.execute('insert into direct_preferred_model values(?,?,?,?,?,?)',(r['scope'],r['documented_model'],r['lexeme'],*r['F'],canon(r)))
    dst.commit();assert dst.execute('pragma integrity_check').fetchone()==('ok',);assert not dst.execute('pragma foreign_key_check').fetchall()
    for (t,) in src.execute("select name from sqlite_master where type='table'"):
        assert src.execute('select count(*) from '+t).fetchone()==dst.execute('select count(*) from '+t).fetchone(),t
    dst.close();src.close();base.close();(out/'receipt.json').write_text(json.dumps({'base_sha256':sha(index),'index_sha256':sha(out/'index.sqlite'),'packet_sha256':digest,'preferred_model_count':len(rows),'confirmed_membership_changes':0,'ordinary_binding_changes':0,'owner_protection_changes':0,'scope_ids':[r['scope'] for r in rows]},indent=2)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('index',type=Path);p.add_argument('owner',type=Path);p.add_argument('neutral',type=Path);p.add_argument('queue',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.index,a.owner,a.neutral,a.queue,a.out)
