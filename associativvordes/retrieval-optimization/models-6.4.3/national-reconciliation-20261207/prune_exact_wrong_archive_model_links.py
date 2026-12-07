#!/usr/bin/env python3
"""Drop only source-disproven ET11 model/sense references from working comparisons."""
import collections, hashlib, json, sqlite3, zipfile
from pathlib import Path
from reconcile_national_formation import canon, digest, require

TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
ARCHIVE_SHA='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
A='et11:membership:1129'; B='et11:membership:468'
SCOPES={
    A:('hacienda','en','et11:family:fac',{'aedifico','beatificus','gratifico','mortifico','rectifico'}),
    B:('festschrift','en','et11:family:scrib',{'ad','con'}),
    'et11:membership:8069':('negator','en','et11:family:neg',{'negatio','re'}),
    'et11:membership:10957':('сонар','ru','et11:family:son',{'sonet','sonare'}),
}
SOURCE_LOCAL={'https://ahdictionary.com/word/search.html?q=hacienda':'ahd-hacienda.html',
              'https://www.ahdictionary.com/word/search.html?q=festschrift':'ahd-festschrift.html',
              'https://www.duden.de/rechtschreibung/Schrift':'duden-Schrift.html',
              'https://logeion.org/negator':'logeion-negator.html',
              'https://en.wiktionary.org/wiki/negator':'wikt-negator.html',
              'https://oceanservice.noaa.gov/facts/sonar.html':'noaa-sonar.html',
              'https://rags.ru/documents/prod/pnst_predvaritelnyj-nacionalnyj-standart/2/pnst_19714.html':'pnst-sonar.html'}
def build_removals(archive,approved_packet,packet_hash,source_dir,lane):
    require(digest(archive)==ARCHIVE_SHA and digest(approved_packet)==packet_hash,'archive or scoped proof hash changed')
    paths={'membership':'memberships.jsonl','lexeme':'lexemes.jsonl','sense':'senses.jsonl'}
    packed=json.loads(approved_packet.read_text())
    out=collections.defaultdict(dict)
    with zipfile.ZipFile(archive) as z:
        lock=json.loads(z.read('database/SHA256SUMS.json'))
        raw={tp:z.read('database/'+fn) for tp,fn in paths.items()}
        for tp,fn in paths.items():require(hashlib.sha256(raw[tp]).hexdigest()==lock[fn],'archive inner hash')
        lines={tp:v.splitlines(keepends=True) for tp,v in raw.items()}
        for p in packed:
            scope=p['scoped_queue_relation']
            word,lang,family,allowed=SCOPES[scope]
            require(p['word']==word and p['archive_zip_sha256']==ARCHIVE_SHA,'wrong archive scope')
            r={}
            for tp,fn in paths.items():
                ev=p['exact_archival_identity'][tp]
                line=lines[tp][ev['line']-1]
                require(ev['file_sha256']==lock[fn] and hashlib.sha256(line).hexdigest()==ev['raw_sha256']
                        and json.loads(line)==ev['record'],'archive row drift')
                r[tp]=ev['record']
            require(r['membership']['id']==scope and r['membership']['family_id']==family and
                    r['membership']['sense_id']==r['sense']['id'] and
                    r['sense']['lexeme_id']==r['membership']['lexeme_id']==r['lexeme']['id'] and
                    (r['lexeme']['language'],r['lexeme']['pos'],r['lexeme']['original_spelling'])==(lang,'noun',word),
                    'not the exact archived identity')
            for src in p['proof']:
                f=source_dir/SOURCE_LOCAL[src['url']]
                require(digest(f)==src['html_sha256'],'dictionary version changed')
            for s in p['exact_lexical_hypotheses_inconsistent_with_attested_reading']:
                if s['projection']!=lane:continue
                q=s['queue_record']; model=q['model']
                require((q['family'],q['language'],q['kind'],q['reference'])==(family,lang,'prior:archive_open',scope) and
                        model.rsplit(':',1)[-1] in allowed and
                        q['possible_origins']==[dict(has_ledger=False,ordinal=0,origin_model=model,scope=scope,word=word)],
                        'not a proved exact wrong-model edge')
                require(scope not in out[model],'duplicated wrong-model edge')
                out[model][scope]=(q,p)
    require(sum(len(x) for x in out.values())==(7 if lane=='less' else 6)+2*(len(packed)-2),'wrong scoped edge count')
    return out

def apply_archive_rejections(c, approved):
    changes=[]
    c.execute('begin immediate')
    c.execute('create table stage643_exact_disproved_archive_competitor(rank_table text,model text,scope text,payload text not null,primary key(rank_table,model,scope)) without rowid')
    for t in TABS:
        for model,targets in sorted(approved.items()):
            r=json.loads(c.execute(f'select payload from {t} where model=?',(model,)).fetchone()[0])
            p=json.loads(c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,model)).fetchone()[0])
            kept=[];removed={}
            for x in r['open_prior_competitors']:
                kind,scope,upper=x
                if kind=='archive_open' and scope in targets:
                    require(scope not in removed,'duplicate prior archive shape')
                    require(not c.execute('select 1 from binding where membership_id=?',(scope,)).fetchone(),'scope active in current membership')
                    comp=[a for a in p['recorded_competitors'] if a[:3]==['prior:'+kind,scope,upper]]
                    require(len(comp)==1 and comp[0][3]==targets[scope][0]['F_upper'],'pool does not match scoped receipt')
                    removed[scope]=(x,comp[0])
                else:kept.append(x)
            require(set(removed)==set(targets),'required exact edge not present')
            newpool=[x for x in p['recorded_competitors'] if x not in [v[1] for v in removed.values()]]
            w=r['documented_representative']; pvs=r['possible_documented_representatives']
            fv=next((x['F'][0] for x in r['documented_candidates'] if x['lexeme']==w),max((x['F'][0] for x in r['documented_candidates']),default=0))
            holds=[x for x in newpool if x[-1]>=fv]
            final=('no_confirmed_candidate' if not pvs else 'documented_intervals_overlap' if not w
                   else 'coverage_recheck_required' if r['new_or_changed_model_competitor_coverage_requires_recheck']
                   else 'recorded_competitor_not_strictly_bounded' if holds else
                   'unique_in_documented_and_current_recorded_pool')
            win=w if final=='unique_in_documented_and_current_recorded_pool' else None
            require(not r[KEY] or r[KEY]==win,'strict incumbent regression')
            old=p['status']; a=r|{'open_prior_competitors':kept,KEY:win,'current_recorded_pool_status':final}
            b=p|{'recorded_competitors':newpool,'unbounded_or_overlapping_recorded_competitors':holds,
                 'strict_recorded_representative':win,'status':final}
            require(not a['global_certified'] and not b['coverage_complete'],'coverage cannot be inferred')
            c.execute('update '+t+' set payload=? where model=?',(canon(a),model))
            c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(b),t,model))
            for scope,v in sorted(removed.items()):
                c.execute('insert into stage643_exact_disproved_archive_competitor values(?,?,?,?)',
                          (t,model,scope,canon(dict(previous_rank_and_pool_rows=v,scope_proof=targets[scope][1],
                                                   no_membership_change=True,no_frequency_change=True))))
            changes.append(dict(rank=t,model=model,removed_scopes=sorted(removed),previous_status=old,status=final,
                                new_scope_limited_winner=win if old!=final else None))
    c.commit()
    return changes
