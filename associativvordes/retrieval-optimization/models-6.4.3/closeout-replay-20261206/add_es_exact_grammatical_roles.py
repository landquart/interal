"""Extend the audited derivative-only gate, retaining exact index/intake scope."""
from pathlib import Path
import collections, gzip, hashlib, json, sqlite3, sys

def digest(data):
    return hashlib.sha256(data).hexdigest()

def compile_gate(pack, replay):
    old_path = pack/"exact-inherited-role-methodology-review-v2.json.gz"
    if not old_path.exists(): old_path = pack/"exact-inherited-role-methodology-review.json.gz"
    old_raw = gzip.decompress(old_path.read_bytes())
    assert digest(old_raw) == "cd8c9ad2eed9b95ebbdf2635c564d0bee542564bc0bde9f8c6106bc46cb12f38"
    old = json.loads(old_raw)
    covered = {x["scope"] for x in old["exact_scope_reviews"]}
    files = {
        "es-rene-clitic-participle-base-role.jsonl.gz": (
            "conocido", "ordinary_grammatical_participle_no_lexical_first_formative",
            {"a7e53170"}, "ordinary_participle",
            "The exact literal ordinary reading ‘that is known’ only. -ido belongs to inflection; DLE's two lexicalized readings are not in this scope.",
            ["https://dle.rae.es/conocido", "https://temporalweb.asale.org/gtg/participio"],
        ),
        "es-owner-don-and-plural-base-role.jsonl.gz": (
            "sales", "lexical_reading_on_grammatical_plural_no_lexical_first_formative",
            {"882ac5e3", "b74ff275", "d55d2c38"}, "same_noun_grammatical_plural",
            "The exact noun plural, not verb salir. Same sal noun and regular number inflection; special same-category readings are not separate morphological derivatives. DLE 24 distinguishes bath and smelling salts as plural inflections under sal.",
            ["https://dle.rae.es/sal", "https://www.rae.es/dpd/plural"],
        ),
    }
    queue = {r["id"]: r for r in map(json.loads, gzip.open(replay/"remaining.jsonl.gz","rt"))}
    with sqlite3.connect((replay/"index.sqlite").as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for f, (word, role, prefixes, reason, note, urls) in files.items():
            raw = (pack/f).read_bytes()
            got=set()
            for e in map(json.loads,gzip.decompress(raw).splitlines()):
                scope=e["scope"]; prefix=scope.split(":")[-1][:8]
                if prefix not in prefixes: continue
                got.add(prefix)
                assert scope not in covered and e["diagnostic_role"]==role and e["preserves_membership"] and e["model_assignment"] is None
                row = queue[scope]
                assert row["authority"]=="fixed_642_intake" and not row["protected"] and row["word"]==word and row["family"]==e["family"] and row["language"]=="es"
                x = json.loads(db.execute("select payload from intake_identity where id=?",(scope,)).fetchone()[0])
                assert (x["lexeme_id"],x["sense_id"],x["family"],x["word"],x["language"]) == (e["lexeme"],e["sense"],e["family"],word,"es")
                assert e["exact_locus"] in x["source_loci"]
                assert all(not db.execute(sql,(scope,)).fetchone() for sql in ("select 1 from residual where protected=1 and id=?","select 1 from owner_model_resolution where scope=?","select 1 from binding where membership_id=?"))
                old["exact_scope_reviews"].append(dict(authority="fixed_642_intake", scope=scope, family=e["family"], language="es",
                    word=word, lexeme=e["lexeme"], sense=e["sense"], source_locus=e["exact_locus"], evidence_packet=f,
                    evidence_packet_sha256=digest(raw), pinned_role=role, preserve_membership=True, remove_derivative_competition=True,
                    direct_A_bypass_asserted=False, reason=reason, review_note=note, publisher=e["publisher"], editorial_sources=urls))
                covered.add(scope)
            assert got==prefixes
    old["schema"]="stage643-inherited-role-methodology-review/3"
    old["rank_only_eligible"]=43
    old["rolled_forward_review_v2_decompressed_sha256"]=digest(old_raw)
    old["reason_counts"] = collections.Counter(x["reason"] for x in old["exact_scope_reviews"])
    old["input_role_counts"] = collections.Counter(x["pinned_role"] for x in old["exact_scope_reviews"])
    old["deliberately_held_historical_participle"] = {
        "scope":"s642:membership:dffebc4554735699c3282518cb06c82a8b2eb48a214f187904a1d861f628fe51",
        "word":"diciente",
        "historical_active_participle":["https://lalengua.es/d/dominguez/diciente", "https://lalengua.es/d/echegaray/diciente"],
        "current_exact_reading_derivation":["https://dle.rae.es/diciente","https://dle.rae.es/dicente"],
        "action":"retain_competition_due_to_current_same_sense_derivational_analysis",
    }
    old["exact_scope_reviews"].sort(key=lambda q:q["scope"])
    return old

if __name__=="__main__":
    pack,replay,out=map(lambda p:Path(p).resolve(),sys.argv[1:])
    raw=(json.dumps(compile_gate(pack,replay),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
    out.write_bytes(gzip.compress(raw,mtime=0))
    print(digest(raw))
