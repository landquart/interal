#!/usr/bin/env python3
"""Merge the verified but unmerged D240 source-only delta into D256.

Reconcile exact source keys and scope, and keep every later rank proof.
Neither overwrite protected historical data nor re-open resolved opponents.
"""
import argparse,collections,gzip,hashlib,importlib.util,json,math,sqlite3,sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash
import reconcile_national as rank
POOL=rank.POOL
OLD='stage643_exact_national_recorded_rosters_d256'
LEDGER='stage643_ipm_d240_verified_reconciled_d256_unified'
PARENT='1bc105f1b5b4b379a2db63588b4659326e824f9b13ecbd6cf8c7fc78b5d130ad'
UP='6eb56f1baea59c7a2cea2b00d47599cebe37f89edbac096246199fb1b85a3c10'
PATCH='7315bd29e471a9ce70f52e063d1444579fd59d7913f35a40e57db59585363516'
MANIFEST='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074'
REV='d256_unified-reconciled-verified-d240-native-evidence'
U=H.parent/'ipm-recovery-d182-wikiforms/replay.py'
spec=importlib.util.spec_from_file_location('d256_unified_upstream',U)
up=importlib.util.module_from_spec(spec);spec.loader.exec_module(up)
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):return json.loads(p.read_bytes())
def run(a):
    parent=load(a.parent);prior=load(a.upstream/'parent.json');audit0=load(a.upstream/'source-audit.json')
    f0=a.upstream/'bounds.jsonl.gz'
    need(parent['physical_sha256']==sha(a.base) and parent['logical_sha256']==PARENT,'D256 exact lock')
    need(prior['logical_sha256']==UP and prior['source_interval_updates']==5 and prior['unknown_before']==2302
         and prior['unknown_after']==2297 and prior['integrity_check']==prior['foreign_key_check']=='ok'
         and not prior['production_changed'] and not prior['global_certified'] and not prior['complete'],'D240 replay receipt')
    need(sha(f0)==audit0['correction_sha256']==PATCH and sha(a.manifest)==MANIFEST,'D240 exact packet and approved manifest')
    manifest=load(a.manifest)
    with gzip.open(f0,'rt',encoding='utf-8') as f:rows=[json.loads(line) for line in f]
    need(len(rows)==len({(z['lexeme'],z['source']) for z in rows})==5 and collections.Counter(z['language'] for z in rows)=={'es':3,'fr':2},'exact original proof census')
    with ro(a.base) as c:
        need(logical_hash(c,{POOL,*RANKS,OLD})==PARENT,'D256 logical state')
        before=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        # Exact per-row prior locks are decisive; do not assume unchanged aggregate census.
        points_before=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        for z in rows:
            i,s=z['lexeme'],z['source'];m=manifest[s]
            r=c.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm,state,language,word,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
            need(r is not None and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']) and not json.loads(r[-1]).get('conflicts'),'unchanged canonical source row')
            need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(s,)).fetchone()==(z['approved_sha256'],) and z['approved_sha256']==m['adapted_sha256'] and z['original_sha256']==m['sha256'],'source identity')
            pr=z['proof'];lo,hi,pt=z['new']
            need(up.proper_scope(c,i,z['language'],z['word'])==pr['scope_identity'] and pr['source_native_recorded_scope_only'] and not pr['sense_IPM_certified']
                 and lo==r[0] and math.isfinite(hi) and hi>=lo and pt is None and r[1] is None,'identical scope and nonpoint interval')
    a.out.mkdir(parents=True,exist_ok=False)
    patch=a.out/'bounds.jsonl.gz';rows.sort(key=lambda z:(z['lexeme'],z['source']))
    expected={}
    for z in rows:
        z['proof']['upstream_replay']=dict(checkpoint='D240',artifact=16385775713,logical_sha256=UP,patch_sha256=PATCH)
        expected[z['lexeme'],z['source']]=z
    with patch.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as f:
        for z in rows:f.write((J(z)+'\n').encode())
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=MANIFEST,correction_sha256=sha(patch),corrections=5,
               sources={s:dict(changed=n) for s,n in sorted(collections.Counter(z['source'] for z in rows).items())},
               upstream_artifact=16385775713,upstream_patch_sha256=PATCH,upstream_logical_sha256=UP,complete=False)
    ap=a.out/'source-audit.json';ap.write_text(J(audit)+'\n')
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==MANIFEST,'audit lock')
    def rc(z,r,cfg,m,au,db):
        need(z==expected[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word'])
             and not json.loads(r[-1]).get('conflicts') and cfg[z['source']]['sha256']==z['approved_sha256']
             and up.proper_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'],'exact prior and scope')
    dst=a.out/'D256-unified.sqlite'
    rr=apply(a.base,patch,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==before-5 and rr['corrected_pairs']==5 and rr['source_points']==points_before and rr['legacy_F_recomputed_without_source_changes']==0,'source-only regression')
    rank.LEDGER=LEDGER;rank.LANG={'es','fr'}
    stats,mirrors,legacy,digest=rank.reconcile_rank_scope(a.base,dst,{z['lexeme'] for z in rows})
    with ro(dst) as c:
        c.execute('ATTACH DATABASE ? AS orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
        totals={t:c.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
        need(totals==parent['scoped_winner_totals'],'retain every D256 scoped representative')
        for t in RANKS:
            need(c.execute(f"""SELECT 1 FROM main.{t} n JOIN orig.{t} o USING(model)
              WHERE json_extract(o.payload,'$.language') IN ('en','de','ru','it') AND n.payload<>o.payload LIMIT 1""").fetchone() is None,'unrelated-language rank changed')
        need(c.execute(f'SELECT 1 FROM (SELECT * FROM main.{OLD} EXCEPT SELECT * FROM orig.{OLD}) LIMIT 1').fetchone() is None,'D256 proof preserved')
        remaining=[dict(language=l,source=s,unknown=n) for l,s,n in c.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
        need(sum(z['unknown'] for z in remaining)==before-5,'remaining census')
    res=dict(checkpoint='D256-unified',physical_sha256=sha(dst),logical_sha256=digest,source_interval_updates=5,
        unknown_before=before,unknown_after=before-5,source_pairs=rr['source_pairs'],source_points=rr['source_points'],
        scoped_winner_totals=totals,rank_status=stats,model_mirrors=mirrors,legacy_mirrors=legacy,
        restored_pairs=[{k:z[k] for k in ('lexeme','word','language','source','new')} for z in rows],
        remaining=remaining,integrity_check='ok',foreign_key_check='ok',global_certified=False,complete=False,production_changed=False)
    for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(res)+'\n')
    print('D256-unified_SUMMARY',J(res),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','upstream','manifest','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
