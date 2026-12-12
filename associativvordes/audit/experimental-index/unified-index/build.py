#!/usr/bin/env python3
"""Assemble the two verified 6.4.3 projections into one experimental SQLite index."""
import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
from pathlib import Path

FREQ_SHA = "3afe98d32a8a2acf05d016807ae1da0cf53a370da75404618c5044956443af84"
NAT_SHA = "5edcba345193d2e78087fb70bf2b3746dd112cb5136f164e36803e633cf87eaa"
# Only these shared projection tables differ. The newer IPM projection owns
# frequency-dependent columns, source identities and calculated rankings.
FREQ_OWNED = {
    "binding", "direct_preferred_model", "ipm_lexeme", "ipm_lexeme_source",
    "ipm_replay_meta", "ipm_source", "ipm_spelling", "model",
    "stage643_current_recorded_pool", "stage643_frequency_replay",
    "stage643_ipm_rescan", "stage643_membership_ipm",
    "stage643_model_rank", "stage643_working_rank",
}
STRUCTURAL_COLUMNS = {
    "binding": "membership_id,model_id",
    "direct_preferred_model": "scope,model_id,lexeme_id",
    "model": "id,family,language",
    "ipm_lexeme": "id,language,word",
    "stage643_model_rank": "model",
    "stage643_working_rank": "model",
    "stage643_current_recorded_pool": "rank_table,model",
}
# Same columns and rows; both producers emitted slightly different CREATE text.
SCHEMA_TEXT_ONLY = {
    "stage643_original_POS_update", "stage643_complete_normalized_head_ipm",
    "stage643_archive_head_bound", "stage643_exact_external_head_ipm",
    "stage643_unique_head_ipm", "stage643_ipm_national_native_bounds_d235",
    "stage643_archive_POS_bound", "stage643_ipm_exact_national_native_merge_d187",
}
NAT_NAME = re.compile(r"stage643_v(3[3-9][0-9]|40[0-3])_(national_formation_scope_overlay|development_model_registry|national_bounded_evidence|effective_scope_formation)")

def require(test, message):
    if not test:
        raise ValueError(message)

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def qi(name):
    return '"' + name.replace('"', '""') + '"'

def ro(path):
    return path.resolve().as_uri() + "?mode=ro"

def catalog(c, schema):
    return {(ty, name): (tbl, sql) for ty, name, tbl, sql in c.execute(
        f"SELECT type,name,tbl_name,sql FROM {schema}.sqlite_schema"
    )}

def identical(c, a, b):
    # Handle possible duplicates as well as equality of sets. On pinned inputs
    # a relation with duplicates is safe only when multiplicities also match.
    cols = len(c.execute(a+" LIMIT 0").description)
    by = ",".join(str(i) for i in range(1,cols+1))
    shaped = [f"SELECT *,count(*) FROM ({s}) GROUP BY {by}" for s in (a,b)]
    for x,y in (shaped, shaped[::-1]):
        if c.execute(f"SELECT 1 FROM ({x} EXCEPT {y}) LIMIT 1").fetchone():
            return False
    return True

def check_db(c, schema):
    require(c.execute(f"PRAGMA {schema}.integrity_check").fetchall()==[("ok",)], schema+" integrity")
    require(not c.execute(f"PRAGMA {schema}.foreign_key_check").fetchone(), schema+" foreign keys")

def build(ipm_archive, nat, out, prepared=None):
    require(not out.exists(), "Output already exists; choose a fresh path")
    temporary = out.with_name(out.name + ".partial")
    require(not temporary.exists(), "Partial output already exists")
    require(ipm_archive.is_file() and ipm_archive.name.endswith(".zst"), "Retain compressed IPM source")
    require(sha(ipm_archive)=="5f04357c00358a460a65ad397df5c9e74365911f122ecac65032c927c73338cc", "Unrecognized compressed IPM source")
    require(sha(nat)==NAT_SHA, "Unrecognized national input bytes")
    try:
        if prepared:
            require(sha(prepared)==FREQ_SHA, "Prepared IPM working copy differs")
            prepared.rename(temporary)
        else:
            subprocess.run(["zstd","-dq",str(ipm_archive),"-o",str(temporary)],check=True)
            require(sha(temporary)==FREQ_SHA, "Unrecognized IPM input bytes")
        c=sqlite3.connect(temporary, uri=True)
        try:
            c.execute("ATTACH DATABASE ? AS nat", (ro(nat),))
            c.execute("PRAGMA foreign_keys=ON")
            # Source archives and physical hashes are independently verified.
            # A partial output lives beside the destination, never in the input.
            f,n = catalog(c,"main"),catalog(c,"nat")
            require(frozenset(k[1] for k in f.keys() & n.keys() if f[k]!=n[k])==SCHEMA_TEXT_ONLY,
                    "Unexpected common schema conflict")
            extra=n.keys()-f.keys()
            require(len(extra)==171 and all(t in ("table","view") and NAT_NAME.fullmatch(k) for t,k in extra),
                    "Unexpected national objects")
            for t,k in sorted(f.keys()&n.keys()):
                if t!="table":
                    continue
                q=qi(k)
                if k not in FREQ_OWNED:
                    require(identical(c,f"SELECT * FROM main.{q}",f"SELECT * FROM nat.{q}"),
                            f"Unclassified shared conflict: {k}")
                elif k in STRUCTURAL_COLUMNS:
                    cl=STRUCTURAL_COLUMNS[k]
                    require(identical(c,f"SELECT {cl} FROM main.{q}",f"SELECT {cl} FROM nat.{q}"),
                            f"Canonical identities differ: {k}")
            c.execute("BEGIN")
            c.execute("PRAGMA defer_foreign_keys=ON")
            for t,k in sorted(extra):
                c.execute(n[t,k][1])
                if t=="table":
                    q=qi(k)
                    c.execute(f"INSERT INTO main.{q} SELECT * FROM nat.{q}")
                    require(identical(c,f"SELECT * FROM main.{q}",f"SELECT * FROM nat.{q}"),
                            f"National table mismatch: {k}")
            c.execute("""CREATE TABLE interal_unified_index_provenance (
                profile TEXT PRIMARY KEY, source_commit TEXT NOT NULL, input_sqlite_sha256 TEXT NOT NULL,
                source_artifact INT NOT NULL, scope TEXT NOT NULL
            ) WITHOUT ROWID""")
            c.executemany("INSERT INTO interal_unified_index_provenance VALUES (?,?,?,?,?)", [
                ("ipm", "f355ca45665d5e42a1acb830c052c2be3fe7b2b8", FREQ_SHA, 16590960448,
                 "Validated experimental IPM, frequency bounds and representative calculations"),
                ("national", "9e0e5c8cde379d98938f00222ff68ad0eff2936b", NAT_SHA, 16568810454,
                 "D330–D403 national formation evidence; development only, not membership admission"),
            ])
            c.commit()
            scope="stage643_v403_effective_scope_formation"
            def scope_digest(schema):
                digest = hashlib.sha256()
                for row in c.execute(f"SELECT * FROM {schema}.{scope} ORDER BY census_id,source_slot"):
                    digest.update(json.dumps(row,separators=(",",":"),ensure_ascii=False).encode())
                    digest.update(b"\n")
                return digest.hexdigest()
            require(scope_digest("main")==scope_digest("nat"), "Final national projection changed")
            require(c.execute(f"SELECT count(*) FROM main.{scope}").fetchone()[0]==5831,"national scope rows")
            require(c.execute("SELECT count(*) FROM ipm_lexeme_source").fetchone()[0]==56650,"source pair count")
            require(c.execute("SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL").fetchone()[0]==116,
                    "unbounded frequencies")
            require(c.execute("SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL AND source_id LIKE '%ruwac%'").fetchone()[0]==5,
                    "five ruWaC frequencies must remain unknown")
            require(c.execute("SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL").fetchone()[0]==7082,
                    "exact source frequencies")
            check_db(c,"main")
        finally:
            c.close()
        # Verify the output works independently, with neither input attached.
        with sqlite3.connect(ro(temporary),uri=True) as db:
            require(len(db.execute("PRAGMA database_list").fetchall())==1,"unexpected attached database")
            require(db.execute(f"SELECT count(*) FROM {scope}").fetchone()[0]==5831,"standalone national view")
            require(db.execute("SELECT count(*) FROM binding").fetchone()[0]==8188,"standalone binding count")
            tables = db.execute("SELECT count(*) FROM sqlite_schema WHERE type='table'").fetchone()[0]
            print(json.dumps({"national_objects_added":len(extra),"tables":tables,
                  "scope_rows":5831,"source_pairs":56650,"unknown_upper":116,"open_ruwac":5,
                  "production_changed":False,"certified":False,"sha256":sha(temporary)},sort_keys=True))
        temporary.rename(out)
    finally:
        temporary.unlink(missing_ok=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ipm", type=Path, required=True)
    parser.add_argument("--national", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prepared-ipm-working-copy", type=Path,
                        help="A disposable, pre-decompressed copy; the pinned .zst source stays unchanged")
    a=parser.parse_args()
    build(a.ipm,a.national,a.out,a.prepared_ipm_working_copy)

if __name__=="__main__":
    main()
