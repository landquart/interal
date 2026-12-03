"""Reproduce the exact FR vert historical-model packet, without reading evaluation labels."""
from hashlib import sha256
from pathlib import Path
import gzip, json, re, subprocess, zipfile

ROOT = Path(__file__).resolve().parents[1]
HEAD = "22f6ca9f42f0aa767d9aa996abe39d841bfc007f"
TREE = "associativvordes/retrieval-optimization/models-6.4.3/"
TRIAGE = "stage643-earliest-formation-blocker-source-triage.jsonl.gz"
TRIAGE_PIN = "481a7c9a017294233b3b4358902c59b45b3ca34b89c5d56bfea50c0e8bee6c11"
GROUP = "et11:model:fb94189056c126b2bbc752ba50044f200fbbde73f8171d5246d71352b56bcfd0"
NATIVE = ROOT / "interal641/kaikki/fr.gz"
NATIVE_PIN = "224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"
ARCHIVE = ROOT / "interal641/data/Interal/Interal_etalon_stage_1_1.zip"
ARCHIVE_PIN = "1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72"
LS = ROOT / "review-inputs/stage641-native-sources/lewis-short.xml"
LS_PIN = "933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
GAF = "https://digital-gaffiot.sourceforge.net/D.html"
ACA = "https://www.dictionnaire-academie.fr/article/A9D2849"
CNRTL = "https://www.cnrtl.fr/"
CASES = {
    "12510": ("divertir", "verb", 25460, "Détourner de ce qui préoccupe, fatigue, ennuie en amusant, en récréant.", "to amuse; to entertain",
              ["divertere", "vertere"], [ACA, "https://www.dictionnaire-academie.fr/article/A8D1741", CNRTL+"etymologie/divertir"],
              "Académie 8e gives the literal archived gloss; 9e (amuse to take someone's mind off grief) agrees with the exact archived transitive reading, not distract with no entertainment."),
    "12511": ("diversion", "noun", 2844, "Action de détourner quelqu’un de ce qui le préoccupe, le chagrine.", "diversion",
              ["diversio", "divertere", "vertere"], ["https://www.dictionnaire-academie.fr/article/A8D1739", CNRTL+"definition/diversion", CNRTL+"etymologie/diversion", GAF],
              "Académie 8e tome 1 p.409 has the exact literal archived gloss; TLFi B.1 and B.2 corroborate. Native slot 0's English gloss alone is underspecified; original exact FR reading and TLFi disambiguate from military diversion, pastime and entertainment. Gaffiot printed diversio (diverto)."),
    "12514": ("divers", "adj", 8677, "различный", "various; varying",
              ["diversus", "divertere", "vertere"], [CNRTL+"definition/divers", CNRTL+"etymologie/divers"],
              "TLFi I.A.2.b different, distinct (historical etymology sense 1 différent); adjective, not indefinite quantifier, pronoun, or miscellaneous-category noun."),
    "12515": ("diversité", "noun", 93790, "Diversidad", "diversity",
              ["diversitas", "diversus", "divertere", "vertere"], [CNRTL+"definition/diversit%C3%A9", CNRTL+"etymologie/diversit%C3%A9", GAF],
              "TLFi A general state of variety, without assigning separately specialised representation-policy senses. Latin diversitas independently named by TLFi and Lewis and Short; the nominal ending is later.")
}
LATIN = {
 "n14551": ("dī-verto", "92be6f9f74ea0a2e8741d35c8058eb0933caf8b976ed9afa4ca05503afa90a53"),
 "n14549": ("dīversus", "1fcfef36564898e2fbfa670e7f69b67e4d20bb3f97b3fcfe212a86fea7c730fb"),
 "n14547": ("dīversĭtas", "7d713b8bb5d3d4798f36b4231dcfb89057a685535333f60e0daba14546afa30f"),
 "n50654": ("verto", "82492e5fb5e74c497495689d0f3a688f62cb524eb52de70c59a185cdc1f6b8dc"),
}
def digest(s):
    return sha256(s).hexdigest()

def file_digest(p):
    with p.open("rb") as f:
        h = sha256()
        for b in iter(lambda: f.read(1048576), b""):
            h.update(b)
        return h.hexdigest()

def run():
    assert (file_digest(NATIVE), file_digest(ARCHIVE), file_digest(LS)) == (NATIVE_PIN, ARCHIVE_PIN, LS_PIN)
    data = gzip.decompress(subprocess.check_output(["git", "-C", str(ROOT/"interal641/repo"), "show", f"{HEAD}:{TREE}{TRIAGE}"]))
    assert digest(data) == TRIAGE_PIN
    frontier = [r for l in data.splitlines() if GROUP.encode() in l for r in [json.loads(l)]]
    assert len(frontier) == 1
    frontier = frontier[0]
    assert not frontier["contains_uninspected_non_development_scope"]
    bounds = {s["scope"].split(":")[-1]: s for s in frontier["pending_development_readings"]}
    assert set(bounds) == set(CASES)
    nums = {s[2] for s in CASES.values()}
    native = {}
    with gzip.open(NATIVE,"rb") as f:
        for i,b in enumerate(f,1):
            if i in nums: native[i] = (json.loads(b), digest(b))
            if i == max(nums): break
    src = {}
    with zipfile.ZipFile(ARCHIVE) as z:
        pins = json.loads(z.read("database/SHA256SUMS.json"))
        contents = z.read("database/source_rows.jsonl")
        assert digest(contents) == pins["source_rows.jsonl"]
        ids = {f"et11:membership:{k}".encode() for k in CASES}
        for i,b in enumerate(contents.splitlines(),1):
            if not any(a in b for a in ids): continue
            r = json.loads(b)
            if r["membership_id"].encode() in ids: src[r["membership_id"].split(":")[-1]] = (i, digest(b), r["raw"])
    lb = LS.read_bytes()
    for entry,(word,h) in LATIN.items():
        p = lb.index(f'id="{entry}"'.encode())
        a = lb.rfind(b"<entryFree",0,p)
        b = lb.index(b"</entryFree>",p) + 12
        assert digest(lb[a:b]) == h and word.encode() in lb[a:b]
    out = []
    for no,(word,pos,line,archivegloss,ngloss,chain,refs,reason) in CASES.items():
        oldline,oldhash,old = src[no]
        par, articlehash = native[line]
        assert (old["word"],old["pos"],old["sense"],old["family"],old["language"],old["current_status"]) == (word,pos,archivegloss,"vert","fr","confirmed")
        assert (par["word"],par["pos"],par["lang_code"],ngloss) == (word,pos,"fr",par["senses"][0]["glosses"][0])
        assert [[NATIVE_PIN,line,articlehash],[i for i in range(len(par["senses"]))]] in bounds[no]["native_article_pointers"]
        out.append(dict(scope=f"et11:membership:{no}", lexeme=f"et11:lexeme:{no}", sense=f"et11:sense:{no}", family="et11:family:vert",language="fr",word=word,POS=pos,
            archived_gloss=archivegloss,archive_locus=[ARCHIVE_PIN,"database/source_rows.jsonl",oldline,oldhash],
            native_locus=[NATIVE_PIN,line,0,articlehash],native_gloss=ngloss,formative_chain=chain,editorial_sources=refs,reading_gate=reason,
            documented_first_component="dis-", documented_model="stage643:model:vert:fr:prefix:away:dis",archival_group=GROUP,authority="exact_confirmed_archive_scope",
            development_only=True,membership_changed=False,frequency_transferred=False,production_changed=False))
    return dict(schema="eight-stream-3-exact-historical-model/1",head=HEAD,development_frontier_sha256=TRIAGE_PIN,
        latin_source_sha256=LS_PIN,latin_loci=LATIN,positive_scope_count=len(out),archive_group_count=1,
        de_dedupe_note="This packet asserts only the four specifically listed French scopes of the archival group. No translation or frequency evidence is carried.",
        negative_controls=["diversion: military, pastime and entertainment readings","divers: indefinite quantifier, pronoun and noun","diversité: specialised social representation senses"],
        editorial_verification_boundary="French editorial history and sample senses reviewed manually. Replay checks exact source identity, edition digests, archived/current lemmas and gloss anchors, and historical entry bytes; not an automated parse of publisher HTML.",
        records=out,production_changed=False,frequency_transferred=False,representatives_selected=0)
if __name__ == "__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2,sort_keys=True))
