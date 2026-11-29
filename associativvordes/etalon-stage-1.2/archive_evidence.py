"""Independent inspection of archived evidence, without turning archived claims into gold labels."""
import argparse
import collections as C
import csv
import hashlib
import json
import re
import unicodedata as U
from pathlib import Path

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def norm(s): return U.normalize('NFC',s).strip()
def tsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))
def jlines(p):
    with p.open(encoding='utf-8') as f:
        return [json.loads(s) for s in f if s.strip()]
def write(p,rows):
    with p.open('w',encoding='utf-8',newline='\n') as f:
        for x in rows: f.write(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n')
def summary(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
def inspect_path(r):
    steps=json.loads(r['steps'])
    if not steps: return {'empty_path':True}
    def node(v): return (v[0],norm(v[1]))
    start=node(steps[0]['child'])==(r['language'],norm(r['word']))
    cont=all(node(a['parent'])==node(b['child']) for a,b in zip(steps,steps[1:]))
    terminal=node(steps[-1]['parent'])==(r['anchor_language'],norm(r['anchor']))
    strong={'inh','bor','der','derived_from','inherited_from','borrowed_from','learned_borrowing_from',
            'unadapted_borrowing_from','semi_learned_borrowing_from','clipping_of','back-formation_from',
            'blend_of','compound_of','cmpd+bor','der(s)'}
    weak=any(s['weak']!=0 or s['type'] not in strong for s in steps)
    located=all(isinstance(s['line'],int) and s['line']>0 for s in steps)
    return {'start_matches_exact':start,'continuous_exact':cont,'terminal_matches_exact':terminal,
            'weak_or_nondirectional_edge':weak,'record_locators_present':located,
            'directional_chain_candidate':bool(start and cont and terminal and located and not weak and r['declared_mode']=='directional'),
            'edge_count':len(steps)}
def main(raw,db,out):
    out.mkdir(parents=True,exist_ok=True)
    names=['registry_ipm_updated.tsv','removed_ipm_updated.tsv','anchored_senses_review13.tsv','historical_paths_review13.tsv','asserted_bases_review13.tsv','source_alignment_review13.tsv','provenance_summary_review13.json']
    sources={n:sha(raw/n) for n in names}
    rows={}
    active=set()
    for name in names[:2]:
        for i,r in enumerate(tsv(raw/name),1):
            rid=r['id']
            if rid in rows: raise ValueError('duplicate current row '+rid)
            rows[rid]=r
            if name==names[0]: active.add(rid)
    assert len(rows)==13240 and len(active)==8842
    families={r['source_family_id']:r for r in jlines(db/'families.jsonl')}
    assert len(families)==140
    arch=C.defaultdict(list); paths=C.defaultdict(list); bases=C.defaultdict(list)
    evidence_counts=C.Counter(); issues=[]
    def identity(r,current):
        return r['language']==current['language'] and norm(r['word'])==norm(current['word'])
    def issue(rid,code,table,row):
        issues.append({'membership_id':'et11:membership:'+rid,'code':code,'table':table,'row':row})
    for i,r in enumerate(tsv(raw/names[2]),1):
        rid=r['id']; cur=rows.get(rid)
        m=re.fullmatch(r'([a-z]+wiktionary)@([0-9a-f]{64}):([0-9]+)',r['article'])
        if m is None: issue(rid,'dictionary_article_locator_invalid',names[2],i)
        identity_ok=bool(cur and identity(r,cur))
        gloss_ok=bool(cur and norm(r['gloss'])==norm(cur['sense']))
        old_family_ok=bool(cur and r['family'] in (cur['family'],cur['old_family']))
        qualified=r['qualification']!='False' or r['check']!='exact_numbered_gloss_and_one_unqualified_anchor_passage'
        citation_ok=bool(cur and (r['article'] in cur['matching_gloss_refs'] or r['article'] in cur['same_pos_refs']))
        exact=bool(identity_ok and gloss_ok and old_family_ok and m and r['sense_index'].isdigit() and r['gloss'] and r['etymology'])
        if not exact: issue(rid,'archived_quotation_not_exactly_linked',names[2],i)
        if not citation_ok: issue(rid,'archived_quotation_reference_not_in_current_citation_fields',names[2],i)
        entry={'table':names[2],'row':i,'article':r['article'],'sense_index':r['sense_index'],
               'source_edition':m[1] if m else None,'source_version':m[2] if m else None,'article_id':m[3] if m else None,
               'identity_exact':identity_ok,'selected_gloss_exact':gloss_ok,'family_or_archived_family_match':old_family_ok,
               'current_citation_exact':citation_ok,'quoted_gloss':r['gloss'],'quoted_etymology':r['etymology'],
               'archived_anchor_passages':r['anchor_passages'],'qualified':qualified,'exact_archive_link':exact,
               'dependency_group':'wiktionary-derived','raw_source_reopened':False}
        arch[rid].append(entry)
        evidence_counts['quotation_rows']+=1
        evidence_counts['quotation_exact_link']+=exact
        evidence_counts['quotation_exact_link_unqualified']+=exact and not qualified
    for i,r in enumerate(tsv(raw/names[3]),1):
        rid=r['id']; cur=rows.get(rid)
        p=inspect_path(r)
        p.update({'table':names[3],'row':i,'dataset':r['dataset'],'scope':r['scope'],
                  'path_number':r['path_number'],'anchor':r['anchor'],'anchor_language':r['anchor_language'],
                  'declared_mode':r['declared_mode'],'historical_identity_exact':bool(cur and identity(r,cur)),
                  'historical_family_matches_current_or_old':bool(cur and r['family'] in (cur['family'],cur['old_family'])),
                  'dependency_group':'wiktionary-derived','raw_source_reopened':False})
        if not p['historical_identity_exact']: issue(rid,'archived_path_identity_changed',names[3],i)
        if not p.get('continuous_exact'): issue(rid,'archived_path_discontinuity_exact_comparison',names[3],i)
        if not p.get('start_matches_exact'): issue(rid,'archived_path_start_mismatch_exact_comparison',names[3],i)
        if not p.get('terminal_matches_exact'): issue(rid,'archived_path_terminal_mismatch_exact_comparison',names[3],i)
        paths[rid].append(p);evidence_counts['path_rows']+=1
        evidence_counts['directional_chain_candidates']+=p.get('directional_chain_candidate',False)
        evidence_counts['weak_or_nondirectional_path_rows']+=p.get('weak_or_nondirectional_edge',False)
    for i,r in enumerate(tsv(raw/names[4]),1):
        rid=r['id']; cur=rows.get(rid); parent=rows.get(r['parent_id'])
        local=bool(cur and parent and cur['family']==parent['family'] and cur['language']==parent['language'])
        exact=bool(parent and norm(parent['word'])==norm(r['asserted_base']))
        bases[rid].append({'table':names[4],'row':i,'parent_id':r['parent_id'],'asserted_base':r['asserted_base'],'parent_word_exact':exact,
                           'same_current_family_and_language':local,'archived_passages':r['supporting_passages'],'prior_audit':r['audit'],
                           'source_reopened':False})
        evidence_counts['base_rows']+=1;evidence_counts['base_exact_same_current_group']+=exact and local
        if not exact or not local: issue(rid,'archived_base_link_needs_review',names[4],i)
    result=[]; counts=C.Counter(); group=C.defaultdict(C.Counter)
    for rid,cur in sorted(rows.items(),key=lambda x:int(x[0])):
        q=arch[rid];p=paths[rid];b=bases[rid];is_active=rid in active
        q_ok=any(x['exact_archive_link'] for x in q)
        q_clear=any(x['exact_archive_link'] and not x['qualified'] for x in q)
        p_ok=any(x.get('directional_chain_candidate') and x['historical_identity_exact'] and x['historical_family_matches_current_or_old'] for x in p)
        b_ok=any(x['parent_word_exact'] and x['same_current_family_and_language'] and x['archived_passages'] for x in b)
        classes={'rows':1,'with_archived_quotation':bool(q),'with_exact_archived_quotation':q_ok,'with_exact_unqualified_quotation':q_clear,
                 'with_archived_path':bool(p),'with_directional_chain_candidate':p_ok,'with_exact_base_link':b_ok,
                 'with_quotation_and_chain':q_ok and p_ok,'without_quotation_or_chain_candidate':not(q_ok or p_ok),
                 'with_no_archived_extract':not(q or p or b)}
        counts.update({('active_' if is_active else 'archived_')+k:int(v) for k,v in classes.items()})
        group[(cur['family'],cur['language'],is_active)].update({k:int(v) for k,v in classes.items()})
        result.append({'membership_id':'et11:membership:'+rid,'family':cur['family'],'language':cur['language'],'word':cur['word'],
                       'selected_sense':cur['sense'],'source_active':is_active,'root_match_assertion':cur['root_match'],'model_assertion':cur['current_model'],
                       'archived_dictionary_quotations':q,'archived_historical_paths':p,'archived_base_links':b,
                       'scientific_label':None,'decision':'requires_linguistic_assessment_of_archived_evidence_and_original_sources',
                       'evidence_dependency_warning':'Wiktionary editions, EtymDB and Droher do not constitute independent witnesses by counting separately'})
    write(out/'archive_evidence_review.jsonl',result);write(out/'archive_evidence_issues.jsonl',issues)
    write(out/'archive_evidence_by_family_language.jsonl',[{'family':f,'language':l,'source_active':a,**dict(group[(f,l,a)])}
        for f,l,a in sorted(set(group)|{(f,l,True) for f in families for l in ['en','de','fr','es','it','ru']})])
    summary(out/'archive_evidence_report.json',{'source_hashes':sources,'source_rows':len(rows),'families':len(families),'evidence_counts':dict(evidence_counts),
        'coverage':dict(counts),'issue_counts':dict(C.Counter(x['code'] for x in issues)),'raw_dictionary_reopened':False,
        'scientific_labels_changed':0,'archive_review_scope':'exact archive identifiers, quoted selected gloss, path continuity/direction and base link; no automatic membership inference'})
    print((out/'archive_evidence_report.json').read_text())
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,required=True);p.add_argument('--database',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();main(a.raw,a.database,a.output)
