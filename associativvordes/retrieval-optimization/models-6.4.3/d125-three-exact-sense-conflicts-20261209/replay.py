"""Generate three exact-scope source corrections without accepting imported senses."""
import json, sys, hashlib, collections
from pathlib import Path
src, dest = map(Path, sys.argv[1:])
w = json.loads(src.read_bytes())
hold = {
 (44349,5): {
 "archived_gloss":"Such that no group element acts trivially.",
 "source":"https://www2.math.upenn.edu/~wziller/math661/LectureNotesLee.pdf#page=10",
 "locator":"Definition 3.1.7",
 "finding":"A group action always has the identity acting trivially. Effective means its kernel consists only of the identity; no NONIDENTITY element acts trivially.",
 "status":"technical_gloss_correction_identified_not_applied"},
 (161824,0): {
 "archived_gloss":"Designating a proposed type of marriage (or other partnership) in which the partners plan to have no children and take on no legal obligations to one another.",
 "source":"https://en.wikisource.org/wiki/Marriage_and_Morals/Chapter_XII",
 "locator":"Bertrand Russell, Marriage and Morals, chapter XII, 1929, description of Judge Lindsey's proposal",
 "finding":"Russell describes initial rather than permanent lack of plans for children, legal establishment, and specific mutual-consent-divorce and alimony provisions, not a blanket absence of legal obligations. This usage does not establish the narrower archived gloss or rule out another proposal.",
 "status":"historical_proposal_documented_exact_archived_gloss_open"},
 (304040,0): {
 "archived_gloss":"Such a serum of person",
 "source":"https://en.wiktionary.org/w/index.php?oldid=34531559",
 "locator":"2015-10-07 noun addition, wording persists in oldid 90652338",
 "additional_sources":["https://en.wiktionary.org/w/index.php?oldid=26854434","https://en.wiktionary.org/w/index.php?oldid=90652338","https://www.merriam-webster.com/dictionary/seronegative","https://doi.org/10.1093/cid/ciab495"],
 "finding":"The source wording is malformed. Independent English usage attests a noun referring to persons; it is not evidence that the noun denotes a serum. The exact combined wording cannot be automatically reclassified.",
 "status":"person_reading_attested_archived_scope_open"},
}
rows=[]
remaining=[]
for x in w['records']:
    a=x['scope_key'][2]; k=(a[1],a[2]); expected_d122={ (527868,0), (31013,4) }
    if k not in expected_d122: remaining.append(x)
    if k in hold: 
        assert x['route']=='sense_conflict' and x['counts_as_resolved'] is False
        rows.append({"scope_key":x['scope_key'],**hold[k],"counts_as_resolved":False})
assert len(rows)==len(hold) and len({(x['scope_key'][2][1],x['scope_key'][2][2]) for x in rows})==3
assert len(remaining)==46 and collections.Counter(x['language'] for x in remaining)=={'en':39,'de':7}
dest.write_text(json.dumps({"input_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"v181_documented_unchanged":505,"v181_remaining_unchanged":46,"v181_remaining_by_language":{"en":39,"de":7,"ru":0},"canonical_mutations":0,"frequency_writes":0,"research_annotations":rows},ensure_ascii=False,indent=2,sort_keys=True)+'\n')
