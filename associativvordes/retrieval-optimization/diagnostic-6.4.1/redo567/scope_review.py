"""Join the frozen development census to source-level evidence without changing labels."""
import collections as C, json, pathlib as P, sys, unicodedata as U
from redo_audit import rows, sha, canon, write
PIN='37c4712a9854e097321bb824427fca6550fe28c60aad91abd31c4ee2fcd5413a'
# Exact IDs transcribed from the published archive ledger at af2b0958; all other 660
# rows are the historical-confirmation category. Revalidate against the frozen census.
GROUPS={
'existing_owner_route':'532 534 536 540 1734 3198 3205 3239 3243 3407 3440 3441 3453 3739 3740 3742 3744 3745 3749 4530 4533 4534 5292 5294 5297 5304 5639 5647 6008 6988 6989 6990 6991 6992 6993 6994 6998 7001 7002 7003 7005 7009 7015 7018 9213 9700 9708 9709 9721 9727 9729 9730 9733 9741 9742 9744 9752 9753 10004 10006 10102 10105 10108 10109 10119 10438 10440 10442 10448 11025 11026 11260 11263 11918 11925 12199 12203 12205 12207 12209 12211',
'later_exclusion':'1100 3212 3416 5740 5772 10708 10709 10729 10730 11992 12014 12029 12033',
'frequency_only_hold':'1245',
'stage11_provisional_evidence':'12936 12948 12951 12955 12962 12963 12965 12979 12998 13005 13006 13007 13008 13037 13038 13042 13043 13045 13050 13051 13052 13053 13054 13067 13069 13100 13102 13103 13107 13120 13135 13153 13159 13161 13209 13210 13218 13219 13220 13221 13227 13228 13232 13237 13239'}
PROVISIONAL={'documented_candidate':'12936 12951 12955 12965 12979 13037 13038 13042 13045 13054 13067 13069 13100 13102 13103 13107 13120 13135 13153 13209 13218 13219 13220 13221 13227 13228 13232 13237 13239 12998 13159 13210','language_identity_unresolved':'12948','reading_unresolved':'13161','wordform_or_alias':'12962 12963 13043','root_boundary_open':'13005 13006 13007 13008 13050 13051 13052 13053'}
def idmap(groups):
    out={}
    for status,s in groups.items():
        for n in s.split():
            i='et11:membership:'+n
            if i in out:raise ValueError(i)
            out[i]=status
    return out

def norm(s):return ' '.join(U.normalize('NFC',s).casefold().split())
def reading(witness,scope):
    if witness['pos']!=scope['pos']:return []
    target=norm(scope['gloss'])
    return [i for i,gs in enumerate(witness['glosses']) if target and target in [norm(g) for g in gs]]
def main(inp,redo,final,out):
    assert sha(inp/'worklist.jsonl')==PIN
    rec=json.loads((final/'receipt.json').read_text());old=json.loads((redo/'receipt.json').read_text())
    for p,h in rec['output_pins'].items():assert sha(final/p)==h,p
    for p,h in old['output_pins'].items():assert sha(redo/p)==h,p
    work={r['id']:r for r in rows(inp/'worklist.jsonl')};redone={r['id']:r for r in rows(redo/'audit-567.jsonl')}
    routes={(r['query'],r['language'],r['word']):r for r in rows(final/'candidate-routes.jsonl')}
    archive=idmap(GROUPS);provisional=idmap(PROVISIONAL);output=[];review=[]
    for r in rows(final/'all-800-reconciled.jsonl'):
        i=r['id'];w=work[i];key=(r['query'],r['language'],r['word'])
        assert all(r[k]==w[k] for k in ('id','family','query','language','word','lexeme_id','sense_id'))
        status=archive.get(i,'stage02_archived_confirmation');assert r['owner_excluded']==(status=='later_exclusion')
        oldr=redone.get(i);v=routes.get(key);ws=v['witnesses'] if v else []
        pos=[x for x in ws if x['pos']==w['pos']];matches=[{'source':x['source'],'template_slot':x['template_slot'],'sense_slots':reading(x,w),'path':x['path']} for x in pos if reading(x,w)]
        unique=[x for x in matches if len(x['sense_slots'])==1]
        if status=='later_exclusion':reason='authoritative_scoped_exclusion'
        elif status=='existing_owner_route':reason='restored_owner_route'
        elif status=='frequency_only_hold':reason='archive_membership_frequency_only_hold'
        elif status=='stage11_provisional_evidence':reason=provisional[i]
        elif not r['prior_route'] and not r['candidate_route']:reason='archived_confirmation_available_source_search_still_open'
        else:reason='archived_confirmation_available_search_route_present'
        # The archive is evidence of earlier authority; a candidate spelling never establishes a new scope.
        rr={**r,'archival_disposition':status,'disposition_reason':reason,'original_source_state':w['state'],'pos':w['pos'],'gloss':w['gloss'],'working_correspondence':w['working_correspondence'],'working_model_id':w['working_model_id'],'archive_evidence':w['archive_evidence'],'source_search_reason':oldr['reason'] if oldr else w['state'],'typed_article_witness_count':len(ws),'typed_article_pos_match':bool(pos),'literal_gloss_matches':matches,'unique_literal_gloss_witness_count':len(unique),'archived_form_literal_substring':bool(w['working_correspondence'] and norm(w['working_correspondence']) in norm(w['word'])),'membership_changed':False}
        output.append(rr)
        if r['new_nonexcluded_route']:review.append(rr)
    assert len(output)==len({r['id'] for r in output})==800 and set(archive)<=set(r['id'] for r in output)
    assert set(provisional)=={r['id'] for r in output if r['archival_disposition']=='stage11_provisional_evidence'}
    counts=C.Counter(r['archival_disposition'] for r in output);assert counts=={'stage02_archived_confirmation':660,'existing_owner_route':81,'later_exclusion':13,'frequency_only_hold':1,'stage11_provisional_evidence':45}
    assert len(review)==74 and not any(r['owner_excluded'] for r in review)
    out.mkdir(parents=True,exist_ok=True);write(out/'diagnostic-800.jsonl',output);write(out/'new-route-scope-review.jsonl',review)
    r={'schema':'stage641-scope-review/1','archive_ledger_sha256':'5a17f31b5ec924aa42f8396b123789c1fbd6fa620ec2639e044e17de6dc482b7','archive_ledger_commit':'af2b0958c0d0fb000ecf3243659edf660d76aee6','counts':dict(counts),'reasons':dict(C.Counter(r['disposition_reason'] for r in output)),'source_search_reasons':dict(C.Counter(r['source_search_reason'] for r in output)),'new_routes_reviewed':len(review),'new_routes_pos_match':sum(r['typed_article_pos_match'] for r in review),'new_routes_literal_gloss_match':sum(bool(r['literal_gloss_matches']) for r in review),'new_routes_unique_literal_gloss_witness':sum(bool(r['unique_literal_gloss_witness_count']) for r in review),'archived_form_literal_substring':sum(r['archived_form_literal_substring'] for r in review),'independent_test_used':False,'new_memberships':0,'scientific_completion':False,'production_changed':False,'output_pins':{p.name:sha(p) for p in sorted(out.glob('*.jsonl'))}}
    tmp=out/'receipt.partial';tmp.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');tmp.replace(out/'receipt.json');print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main(*map(P.Path,sys.argv[1:]))
