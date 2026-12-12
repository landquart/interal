#!/usr/bin/env python3
"""D344 → experimental NKRJa profile. The D344 archive and production are read-only."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import os
import re
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

import lexique_heads as books

from observations import (
    ASSOC, DIR, INPUTS, LABELS, NEW, OLD, PROFILE, TEXTS, TOKENS,
    canonical as dump, ipm, need, read_observations, sha,
)

ENGINE = ASSOC / "audit/stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds"
sys.path.insert(0, str(ENGINE))
from engine_adapter import RANKS, documented, recalc, score
from frequency_profile_contract import apply_metadata, has_contract, profile_metadata

BASE = "8c89e2dd56e2225c13cf1b8cca276b981e0744f64baf72e15654b1b557612905"
ARCHIVE = "66905468c70d891915255d2d66d3dd9c366e46c6d4018e770b512e91b7d95e14"
SOURCE = "78ac2738ec349b8a8fb4135aa927bc044861a35411cf70796c5a7d37e0e2ad2d"
REPAIR = DIR.parent / "ipm-source-repair-results"
LEDGER = REPAIR / "final-source-lock-audit-20261211"
D344_LOCK = REPAIR / "d344-residual-native-20261211/source-manifest-d344.json"
DE_LOCK = REPAIR / "d332-contextual-experimental-20261210/leipzig-source-lock-d332.json"
LANGS = ("de", "en", "es", "fr", "it", "ru")
POS = {"noun": "S", "verb": "V", "adj": "A", "adv": "ADV"}
INDEX_PROFILE = PROFILE + "+lexique383.1"
J = json.loads
COUNTER = collections.Counter


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump(obj) + "\n", encoding="utf-8")
    return sha(path)


def load_base(archive, path):
    need(sha(archive) == ARCHIVE, "D344 archive does not match artifact 16455603367")
    with zipfile.ZipFile(archive) as z, z.open("D344.sqlite.zst") as fin, path.open("xb") as f:
        # A ZIP member is not a seekable OS stdin. Stream directly into zstd.
        with subprocess.Popen(["zstd", "-qd", "-c"], stdin=subprocess.PIPE, stdout=f) as proc:
            while chunk := fin.read(1024 * 1024):
                proc.stdin.write(chunk)
            proc.stdin.close()
            need(proc.wait() == 0, "zstd failure")
    need(sha(path) == BASE, "SQLite input hash")


def original_scope(c):
    roster = {}
    counts = {}
    for fn, n in {"rnc": 620, "lexique383": 106, "lexik": 5, "ruwac": 5}.items():
        rows = [J(s) for s in (LEDGER / (fn + "-acquisition.jsonl")).read_text().splitlines()]
        need(len(rows) == n, "queue size: " + fn)
        counts[fn] = n
        for row in rows:
            key = row["lexeme_id"], row["source_id"]
            need(key not in roster, "duplicate source pair")
            roster[key] = row["recorded_word"]
    need(roster == {(i, s): w for i, s, w in c.execute(
        "select lexeme_id,source_id,word from ipm_lexeme_source where ipm_upper is null")}, "stale queue")
    need(len({i for i, _ in roster}) == 726, "affected lexemes")
    lock = J(D344_LOCK.read_text())
    de = J(DE_LOCK.read_text())
    lock[de["source"]] = de
    expected = {k: v["adapted_sha256"] for k, v in lock.items()}
    need(len(expected) == 23 and dict(c.execute("select id,sha256 from ipm_source where available=1")) == expected,
         "D344 experimental source lock")
    need(has_contract(c), "D333 profile contract required")
    return roster


def counts(c):
    row = lambda sql: c.execute(sql).fetchone()[0]
    return dict(
        lexemes=row("select count(*) from ipm_lexeme"),
        sources=row("select count(*) from ipm_source"),
        lexeme_source_rows=row("select count(*) from ipm_lexeme_source"),
        observed_spelling_points=row("select count(observed_ipm) from ipm_spelling"),
        spelling_observations=row("select count(*) from ipm_spelling"),
        lexeme_source_observed_spelling=row("select count(observed_spelling_ipm) from ipm_lexeme_source"),
        lexical_points=row("select count(lexical_point_ipm) from ipm_lexeme_source"),
        positive_lexical_points=row("select count(*) from ipm_lexeme_source where lexical_point_ipm>0"),
        positive_lower=row("select count(*) from ipm_lexeme_source where ipm_lower>0"),
        finite_upper=row("select count(ipm_upper) from ipm_lexeme_source"),
        unknown_upper=row("select count(*) from ipm_lexeme_source where ipm_upper is null"),
        unknown_lexemes=row("select count(distinct lexeme_id) from ipm_lexeme_source where ipm_upper is null"),
        exact_F=row("select count(*) from ipm_lexeme where F_lower=F_upper"),
        scope_links=row("select count(*) from ipm_scope"),
        membership_ipm_rows=row("select count(*) from stage643_membership_ipm"),
        memberships_covered=row("select count(distinct scope) from stage643_membership_ipm"),
        binding_rows_covered=row("select count(*) from binding"),
        current_RNC=row("select count(*) from ipm_lexeme_source where source_id='" + NEW + "'"),
    )


def protected(c):
    """Fingerprint complete immutable records, not just row counts."""
    h = hashlib.sha256()
    for tab in ("membership", "model", "ipm_scope", "lexeme", "sense", "exclusion"):
        if c.execute("select 1 from sqlite_master where type='table' and name=?", (tab,)).fetchone():
            h.update(tab.encode())
            for row in c.execute(f"select * from {tab} order by 1,2"):
                h.update((dump(tuple(row)) + "\n").encode())
    for row in c.execute("select membership_id,model_id from binding order by membership_id"):
        h.update((dump(tuple(row)) + "\n").encode())
    return h.hexdigest()


def history(c, table, selector, args=()):
    """Store the precise row image for every changed table, including embedded evidence."""
    q = f"select * from {table} where {selector} order by 1,2"
    c.executemany("insert into rnc_revision_before(table_name,row_before) values (?,?)",
                  ((table, dump(dict(r))) for r in c.execute(q, args)))


def proof_for(i, row, web, head):
    # The other source supplies *identity evidence only*, never a count, denominator or prior bound.
    # The new numerical observation is always the NKRJa preferred-analysis lemma+POS count.
    if not head.get("grammar"):
        return None
    if row["lexical_point_ipm"] is not None and not J(row["evidence"]).get("conflicts"):
        return dict(identity="D344:lexical-head-only", lexeme=i, prior_state=row["state"])
    if not web or web["lexical_point_ipm"] is None or web["word"] != row["word"]:
        return None
    ev = J(web["evidence"])
    if ev.get("conflicts"):
        return None
    for p in ev.get("proofs", []):
        if p.get("lexeme") != i or p.get("word") != row["word"]:
            continue
        d = p.get("dictionary", {})
        inv = p.get("unique_POS_dictionary_head") or p.get("dictionary_head_inventory")
        if (d.get("word") == row["word"] and d.get("homonym_marker") is False
                and d.get("etymology_count") == 1 and p.get("open_corpora", {}).get("normal_form") == row["word"]):
            tags = {POS.get(d["pos"])}
        elif inv and all(not x.get("alias") and not x.get("entry_is_form_or_alias") for x in inv):
            tags = {POS.get(x["pos"]) for x in inv if x.get("exact_target", True)}
        else:
            continue
        if tags == {head["grammar"]["pos"]}:
            return dict(identity="D344:dictionary-head-only", lexeme=i, reference=p["evidence_id"],
                        evidence_sha256=hashlib.sha256(web["evidence"].encode()).hexdigest())
    return None


def preserve_lineage(c):
    # Old evidence ledgers refer to the 2026-12-10 roster, not to the replacement.
    # Their row data stay byte-identical. Reparent their pair FK to the D344
    # identity inventory before changing live keys. Never relabel old proof as new.
    c.execute("create table rnc_parent_slot_d344(lexeme_id text references ipm_lexeme(id),source_id text,"
              "primary key(lexeme_id,source_id)) without rowid")
    c.execute("insert into rnc_parent_slot_d344 select lexeme_id,source_id from ipm_lexeme_source")
    c.execute("create table rnc_schema_history(table_name text primary key, old_sql text, rows_preserved integer)")
    for name, sql in list(c.execute("select name,sql from sqlite_master where type='table' order by name")):
        if name == "stage643_membership_ipm" or "references ipm_lexeme_source(" not in sql.lower():
            continue
        if not c.execute(f"select 1 from {name} where source_id=? limit 1", (OLD,)).fetchone():
            continue
        need(name.startswith("stage643_") and name.replace("_", "").isalnum(), "unexpected legacy table")
        need(not c.execute("select 1 from sqlite_master where tbl_name=? and type!='table' and sql is not null",
                           (name,)).fetchone(), "unexpected trigger or secondary index")
        pattern = re.compile(r"references ipm_lexeme_source\(", flags=re.I)
        rebuilt, n = pattern.subn("references rnc_parent_slot_d344(", sql)
        need(n == 1, "archive FK")
        c.execute(f"alter table {name} rename to rnc_migrating_ledger")
        c.execute(rebuilt)
        c.execute(f"insert into {name} select * from rnc_migrating_ledger")
        need(not c.execute(f"select * from rnc_migrating_ledger except select * from {name} limit 1").fetchone()
             and not c.execute(f"select * from {name} except select * from rnc_migrating_ledger limit 1").fetchone(),
             "legacy evidence drift")
        c.execute("insert into rnc_schema_history values (?,?,?)", (name, sql, c.execute(
            "select count(*) from rnc_migrating_ledger").fetchone()[0]))
        c.execute("drop table rnc_migrating_ledger")
    # Keep indexed parent lookups: changing 1,740 rows must not scan 56,650 pairs per update.
    c.execute("create index rnc_membership_slot on stage643_membership_ipm(lexeme_id,source_id)")
    c.execute("create index rnc_spelling_slot on ipm_lexeme_source(language,word,source_id)")

def migrate_slots(c, out):
    preserve_lineage(c)
    pairs = {r["lexeme_id"]: dict(r) for r in c.execute(
        "select * from ipm_lexeme_source where source_id=? order by lexeme_id", (OLD,))}
    web = {r["lexeme_id"]: dict(r) for r in c.execute(
        "select * from ipm_lexeme_source where source_id like 'ru/ruwac.%'")}
    heads, extra, source = read_observations(pairs)
    path = out / NEW
    need(write_json(path, source) == SOURCE == sha(DIR / NEW), "generated source digest")
    lock = dict(id=NEW, language="ru", category="normative", sha256=SOURCE, bytes=path.stat().st_size,
                tokens=TOKENS, texts=TEXTS, records=len(heads), target_ids=len(pairs), coverage="targeted",
                homepage="https://ruscorpora.ru/search", complete=False, sourceVersion=PROFILE,
                annotation_scope="preferred lexical heads and one exact phrase; sense allocation not certified",
                experimental=True)
    history(c, "ipm_source", "id=?", (OLD,))
    for table in ("ipm_spelling", "ipm_lexeme_source", "stage643_membership_ipm", "stage643_ipm_rescan"):
        history(c, table, "source_id=?", (OLD,))
    c.execute("insert into ipm_source values (?,?,?,?,?,?)",
              (NEW, "ru", "normative", SOURCE, 1, dump(dict(lock=lock, available=True, frequency_revision=PROFILE))))
    mapped = {}
    for w, in c.execute("select word from ipm_spelling where source_id=? order by word", (OLD,)).fetchall():
        raw = LABELS.get(w, w)
        h = heads.get(raw, extra.get(raw))
        if h is None:
            need(w == "фактить" and w not in heads, "unmapped spelling " + w)
            # External-only control. One absent response, no second absence proof.
            value, status, rows = None, "control_no_row_not_a_zero", []
        else:
            value = ipm(h["count"])
            status = "preferred_head_count" if value else "controlled_zero_preferred_head"
            rows = [dict(head=raw, count=h["count"], scope=h["scope"], batch=h["batch"],
                         zero_control=h.get("zero_control"))]
        payload = dict(IPM=[0 if value is None else value, value], state=status,
                       observed_exact_spelling_IPM=value, exact_rows=rows, variant_rows=[],
                       source_sha256=SOURCE, original_label=w)
        mapped[w] = payload
        c.execute("update ipm_spelling set source_id=?,observed_ipm=?,lower_ipm=?,upper_ipm=?,state=?,payload=? "
                  "where source_id=? and word=?", (NEW, value, *payload["IPM"], status, dump(payload), OLD, w))
    summary = COUNTER()
    for i, old in pairs.items():
        w = old["word"]
        raw = LABELS.get(w, w)
        obs = heads[raw]
        upper = obs["ipm"]
        grammar = obs.get("grammar")
        evidence = proof_for(i, old, web.get(i), obs)
        if obs["count"] == 0:
            need(obs.get("zero_control") in (22, 23), "no zero by absence alone")
            lower = upper = point = 0.0
            status = "controlled_zero_preferred_tagged_head"
        elif evidence:
            lower = upper = point = ipm(grammar["count"])
            status = "measured_POS_supported_lexical_head"
        else:
            lower, point = 0.0, None
            status = "measured_head_upper_not_a_sense"
        summary[status] += 1
        if old["ipm_upper"] is None:
            summary["restored:" + status] += 1
        scope = dict(source=NEW, source_sha256=SOURCE, word=w, lexeme=i, head=raw, count=obs["count"],
                     batch=obs["batch"], zero_control=obs.get("zero_control"), observation_scope=obs["scope"],
                     grammar=grammar, identity=evidence, shared_ids=obs["ids"], IPM=[lower, upper],
                     head_frequency_must_not_be_summed_across_ids=True, sense_IPM_certified=False)
        proof = dict(proofs=[scope], conflicts=[], sense_IPM_certified=False,
                     spelling_state=mapped[w]["state"], frequency_revision=PROFILE)
        c.execute("update ipm_lexeme_source set source_id=?,ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,"
                  "observed_spelling_ipm=?,state=?,evidence=? where source_id=? and lexeme_id=?",
                  (NEW, lower, upper, point, obs["ipm"], status, dump(proof), OLD, i))
        c.execute("update stage643_membership_ipm set source_id=?,ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,"
                  "observed_spelling_ipm=?,state=? where source_id=? and lexeme_id=?",
                  (NEW, lower, upper, point, obs["ipm"], status, OLD, i))
        c.execute("update stage643_ipm_rescan set source_id=?,payload=? where source_id=? and lexeme_id=?",
                  (NEW, dump(mapped[w]), OLD, i))
        c.execute("insert into rnc_current_head values (?,?,?,?)", (i, raw, obs["ipm"], dump(scope)))
    c.execute("delete from ipm_source where id=?", (OLD,))
    need(c.execute("select count(*) from ipm_source").fetchone()[0] == 23, "roster inflation")
    need(c.execute("select count(*) from stage643_ipm_rescan where source_id=?", (NEW,)).fetchone()[0] == 1740,
         "rescan census")
    return summary, extra

def initialize(c):
    c.row_factory = sqlite3.Row
    c.execute("pragma foreign_keys=on")
    c.execute("pragma temp_store=memory")
    c.execute("pragma cache_size=-16000")
    c.execute("begin immediate")
    c.execute("pragma defer_foreign_keys=on")
    c.execute("create table rnc_revision_before(table_name text not null,row_before text not null)")
    c.execute("create table rnc_current_head(lexeme_id text primary key references ipm_lexeme(id),"
              "query text not null,observed_ipm real not null check(observed_ipm>=0),payload text not null) without rowid")

def same(x, y):
    return all(a == b or a is not None and b is not None and abs(a - b) < 1e-10
               for a, b in zip(x, y)) and len(x) == len(y)


def profiles(c, out, roster, french):
    """Update every affected projection. Recheck all six languages from 56,650 pairs."""
    for tab, selector in (("ipm_lexeme", "language='ru' or id in (select lexeme_id from lexique383_verified_head)"),
                          ("stage643_frequency_replay", "lexeme_id in (select lexeme_id from rnc_current_head union select lexeme_id from lexique383_verified_head)"),
                          ("binding", "membership_id in (select id from membership where language='ru' or lexeme_id in (select lexeme_id from lexique383_verified_head))"),
                          ("direct_preferred_model", "lexeme_id in (select lexeme_id from rnc_current_head union select lexeme_id from lexique383_verified_head)")):
        history(c, tab, selector)
    cfg = collections.defaultdict(dict)
    sources = []
    for sid, lang, cat, digest in c.execute("select id,language,category,sha256 from ipm_source order by id"):
        src = dict(id=sid, lang=lang, category=cat, sha256=digest)
        cfg[lang][sid] = src
        sources.append(src)
    need(set(cfg) == set(LANGS) and OLD not in cfg["ru"] and NEW in cfg["ru"], "profile edition")
    new_heads = {i: J(p) for i, p in c.execute("select lexeme_id,payload from rnc_current_head")}
    files, freq, n_changes = {}, {}, 0
    using = "select source_id as id,ipm_lower lo,ipm_upper hi,lexical_point_ipm point,observed_spelling_ipm head," \
            "state status from ipm_lexeme_source where lexeme_id=? order by source_id"
    originals = {}
    for lang in LANGS:
        path = out / (lang + ".jsonl")
        n = 0
        with path.open("w", encoding="utf-8") as file:
            for i, w, lo, hi, p in c.execute(
                    "select id,word,F_lower,F_upper,payload from ipm_lexeme where language=? order by id",
                    (lang,)).fetchall():
                rows = [dict(x) for x in c.execute(using, (i,))]
                values = {x["id"]: [x["lo"], x["hi"]] for x in rows}
                f, cats = recalc(cfg[lang], values)
                meta = profile_metadata(cfg[lang], values)
                typed, weighted = meta["typed_frequency"], meta["weighted_IPM"]
                profile = J(p)
                replay = J(c.execute("select payload from stage643_frequency_replay where lexeme_id=?", (i,)).fetchone()[0])
                if lang == "ru" or i in french:
                    old_ipm, old_f = profile["weighted_IPM"], [lo, hi]
                    if lang == "ru":
                        need(i in new_heads and OLD in profile["IPM"], "mixed or absent parent")
                        source, new_row = OLD, new_heads[i]
                    else:
                        need(lang == "fr" and books.SOURCE_ID in profile["IPM"], "book evidence identity")
                        source, new_row = books.SOURCE_ID, french[i]
                        need(profile["IPM"][source] == new_row["prior_IPM"] and f[0] == lo and f[1] <= hi + 1e-10,
                             "unrelated change in book interval")
                    need(not profile.get("sense_IPM_certified"), "approved sense requires explicit handling")
                    n_changes += not same([lo, hi], f)
                    for x in (profile, replay):
                        x["source_evidence"] = [s for s in x.get("source_evidence", [])
                                                if source not in dump(s)] + [new_row]
                        x.update(F=f, source_F=f, IPM=values, frequency_revision=INDEX_PROFILE)
                        apply_metadata(x, cats, meta)
                        need(OLD not in dump(x), "legacy source in current projection")
                    c.execute("update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?", (*f, dump(profile), i))
                    c.execute("update stage643_frequency_replay set payload=? where lexeme_id=?", (dump(replay), i))
                else:
                    old_ipm, old_f = profile["weighted_IPM"], [lo, hi]
                    need(same(f, old_f), "unrelated F drift: " + i)
                    f = old_f
                for item in (profile, replay):
                    need(item["IPM"] == values and same(item["F"], f)
                         and item["weighted_IPM"] == weighted and item["typed_frequency"] == typed,
                         "IPM profile mismatch " + i)
                need(i not in freq, "duplicate lexical ID")
                freq[i] = (f, typed)
                # D344 has no approved association score. Neither a pseudo-A nor an affix P is inferred.
                need(not any(k in profile or k in replay for k in ("A", "P", "association_score")), "score input changed")
                obj = dict(id=i, lang=lang, word=w, sources=rows, ipm=weighted, F=f, A=[None, None], P=[None, None])
                file.write(dump(obj) + "\n")
                for row in rows:
                    key = (i, OLD if row["id"] == NEW else row["id"])
                    if key in roster:
                        need(roster[key] == w, "recorded word drift")
                        originals[key] = dict(lexeme_id=i, language=lang, word=w, historical_source=key[1],
                                             old_bounds=[0, None], source=row, before_IPM=old_ipm, before_F=old_f,
                                             weighted_IPM=weighted, F=f, observation=new_heads.get(i) if key[1] == OLD else None)
                n += 1
        files[lang] = dict(rows=n, sha256=sha(path))
    need(originals.keys() == roster.keys(), "missing original pair")
    manifest = dict(schema="interal-ipm-index/1", profile=INDEX_PROFILE, files=files, sources=sources)
    digest = write_json(out / "profiles.json", manifest)
    updated = collections.Counter()
    for mid, i in c.execute("select b.membership_id,m.lexeme_id from binding b "
                            "join membership m on b.membership_id=m.id where m.language='ru' or m.lexeme_id in (select lexeme_id from lexique383_verified_head) order by 1").fetchall():
        f, typed = freq[i]
        c.execute("update binding set F_lower=?,F_upper=?,typed_frequency=? where membership_id=?",
                  (*f, int(typed), mid))
        updated["binding"] += 1
    for scope, i, p in c.execute("select scope,lexeme_id,payload from direct_preferred_model order by 1").fetchall():
        if i in new_heads or i in french:
            x = J(p)
            f = freq[i][0]
            x.update(F=f, F_upper=f[1], updated_F_upper=f[1])
            c.execute("update direct_preferred_model set F_lower=?,F_upper=?,payload=? where scope=?",
                      (*f, dump(x), scope))
            updated["direct_preferred_model"] += 1
    updated["changed_F"] = n_changes
    return freq, digest, updated, originals


def ranks(c, out, freq, extra, french):
    """Scope: D344 recorded pools. No inheritance of a discarded competitor by stale F thresholds."""
    stats = {}
    book_words = {v["word"] for v in french.values()}
    with (out / "representatives.jsonl").open("w", encoding="utf-8") as log:
        for table in RANKS:
            cnt = COUNTER()
            history(c, table, "json_extract(payload,'$.language')='ru'")
            history(c, "stage643_current_recorded_pool", "rank_table=? and json_extract(payload,'$.language')='ru'",
                    (table,))
            for model, p in c.execute(f"select model,payload from {table} order by model").fetchall():
                curr = J(p)
                pool = J(c.execute("select payload from stage643_current_recorded_pool where rank_table=? and model=?",
                                   (table, model)).fetchone()[0])
                prior = curr["documented_representative"]
                old_set = curr["possible_documented_representatives"]
                strict_before = pool["strict_recorded_representative"]
                candidates = curr["documented_candidates"]
                books_changed = any(x["lexeme"] in french for x in candidates)
                if curr["language"] == "fr":
                    for _, ref, *_ in pool["recorded_competitors"]:
                        need(ref not in french and str(ref).split("\t")[0] not in book_words,
                             "new French external/internal competitor identity")
                for x in candidates:
                    f, typed = freq[x["lexeme"]]
                    if curr["language"] != "ru" and x["lexeme"] not in french:
                        need(same(x["F"], f), "other language candidate mismatch")
                    x.update(F=f, typed_frequency=typed)
                candidate_map = {x["lexeme"]: x["F"] for x in candidates}
                need(len(candidate_map) == len(candidates), "double-counted candidate")
                bounds, possible, winner = documented(candidate_map)
                # Independent branch-and-bound test: strict inequality only, ties survive.
                proof = sorted(i for i, (_, high) in candidate_map.items()
                               if all(high >= low for low, _ in candidate_map.values()))
                need(proof == possible, "dominance mismatch")
                cnt["checked"] += 1
                if books_changed:
                    # Only the recorded French bucket's upper endpoint moves; unrelated
                    # external bounds and empty-coverage safeguards are not replaced.
                    need(curr["language"] == "fr" and strict_before is None
                         and curr["new_or_changed_model_competitor_coverage_requires_recheck"]
                         and same([curr["frequency_bounds"][0]], [bounds[0]]), "French coverage drift")
                    history(c, table, "model=?", (model,))
                    history(c, "stage643_current_recorded_pool", "model=? and rank_table=?", (model, table))
                elif curr["language"] != "ru":
                    need(prior == winner and old_set == possible, "unrelated rank drift " + model)
                    continue
                floor = bounds[0]
                held = []
                revised_caps = {}
                for competitor in pool["recorded_competitors"]:
                    kind, ref, original, previous_cap = competitor
                    if books_changed:
                        pass  # The source of this unaffected recorded competitor has not changed.
                    elif kind == "external":
                        word = ref.split("\t")[0]
                        obs = extra.get(word)
                        # Unknown web + subtitle sources retain the absolute F ceiling.
                        # If the control has no row, never infer a zero for that spelling.
                        new_cap = (100.0 if not obs else
                                   min(100.0, math.nextafter((200.0 + score(ipm(obs["count"]))) / 3, math.inf)))
                        competitor[-1] = revised_caps[ref] = new_cap
                    else:
                        need(kind == "prior:outside_open", "unreviewed internal competitor")
                        competitor[-1] = 100.0
                    if competitor[-1] >= floor:
                        held.append(competitor)
                for x in curr["open_external_competitors"]:
                    if not books_changed:
                        x[-1] = revised_caps.get(x[0], 100.0)
                recheck = curr["new_or_changed_model_competitor_coverage_requires_recheck"]
                status = ("no_confirmed_candidate" if not possible else
                          "documented_intervals_overlap" if not winner else
                          "coverage_recheck_required" if recheck else
                          "recorded_competitor_not_strictly_bounded" if held else
                          "unique_in_documented_and_current_recorded_pool")
                strict = winner if status == "unique_in_documented_and_current_recorded_pool" else None
                curr.update(documented_representative=winner, possible_documented_representatives=possible,
                            frequency_bounds=bounds, global_certified=False, coverage_complete=False,
                            strict_representative_within_documented_and_recorded_residual_pool=strict,
                            current_recorded_pool_status=status)
                if curr.get("captured_representative_with_previous_coverage") not in (None, winner):
                    curr["captured_representative_with_previous_coverage"] = None
                pool.update(documented_representative=winner, possible_documented_representatives=possible,
                            representative_F_lower=floor if winner else None,
                            strict_recorded_representative=strict, status=status,
                            unbounded_or_overlapping_recorded_competitors=held,
                            coverage_complete=False, global_certified=False)
                c.execute(f"update {table} set payload=? where model=?", (dump(curr), model))
                c.execute("update stage643_current_recorded_pool set payload=? where rank_table=? and model=?",
                          (dump(pool), table, model))
                metrics = {"RU": 1, "documented_before": int(bool(prior)), "documented_after": int(bool(winner)),
                            "new_documented": int(bool(winner and not prior)), "lost_documented": int(bool(prior and not winner)),
                            "different_documented_id": int(bool(winner and prior and prior != winner)),
                            "possible_changed": int(old_set != possible), "recorded_strict_before": int(bool(strict_before)),
                            "recorded_strict_after": int(bool(strict)), "recorded_strict_changed": int(strict_before != strict)}
                if books_changed:
                    del metrics["RU"]
                    metrics = {"FR_touched":1, **{"FR_" + k:v for k,v in metrics.items()}}
                cnt.update(metrics)
                log.write(dump(dict(table=table, model=model, before=prior, after=winner, old_possible=old_set,
                                    possible=possible, old_strict=strict_before, strict=strict, floor=floor,
                                    bounds=candidate_map, competitors=pool["recorded_competitors"], status=status)) + "\n")
            need(cnt["RU"] == 460 and cnt["FR_touched"] == 56, "rank census")
            stats[table] = cnt
    return stats


def validation(c, out, roster, originals, before, image_hash):
    after = counts(c)
    for k in ("lexemes", "sources", "lexeme_source_rows", "spelling_observations", "scope_links",
              "membership_ipm_rows", "memberships_covered", "binding_rows_covered"):
        need(before[k] == after[k], "count drift " + k)
    need((after["unknown_upper"], after["unknown_lexemes"], after["current_RNC"]) == (116, 111, 1740),
         "source coverage")
    need(protected(c) == image_hash, "identity or archival evidence drift")
    need(not c.execute("select 1 from ipm_lexeme_source a left join ipm_spelling b using(language,word,source_id) "
                       "where a.observed_spelling_ipm is not b.observed_ipm limit 1").fetchone(), "head projection")
    need(not c.execute("select 1 from stage643_membership_ipm m join ipm_lexeme_source a using(lexeme_id,source_id) "
                       "where (m.source_id=? or m.source_id=? and m.lexeme_id in (select lexeme_id from lexique383_verified_head)) "
                       "and (m.ipm_lower is not a.ipm_lower or m.ipm_upper is not a.ipm_upper or "
                       "m.lexical_point_ipm is not a.lexical_point_ipm or m.observed_spelling_ipm is not a.observed_spelling_ipm "
                       "or m.state is not a.state) limit 1", (NEW,books.SOURCE_ID)).fetchone(), "membership frequency")
    need(not c.execute("select 1 from binding b join membership m on b.membership_id=m.id "
                       "join ipm_lexeme l on l.id=m.lexeme_id where b.F_lower is not l.F_lower "
                       "or b.F_upper is not l.F_upper limit 1").fetchone(), "binding projection")
    need(not c.execute("select 1 from direct_preferred_model d join ipm_lexeme l on l.id=d.lexeme_id "
                       "where l.language='ru' and (d.F_lower is not l.F_lower or d.F_upper is not l.F_upper) "
                       "limit 1").fetchone(), "preferred projection")
    remaining = {(i, s): w for i, s, w in c.execute(
        "select lexeme_id,source_id,word from ipm_lexeme_source where ipm_upper is null")}
    need(remaining == {k: v for k, v in roster.items() if k[1] != OLD}, "unexpected missing pairs")
    # Keep the whole original evidence row beside each unresolved slot. Do not copy
    # alternate corpora or historical book-table zeroes into current point IPM.
    with (out / "remaining.jsonl").open("w", encoding="utf-8") as file:
        for name, obstacle in (
            ("lexique383", "No unfiltered same-edition Cordial counts or authenticated 218-work snapshot; "
                           "older editions and modern Frantext are not equivalent."),
            ("lexik", "Dictionary-filtered Wikipedia; no complete matching token inventory and denominator. "
                      "A minimum among displayed terms cannot certify a corpus cutoff."),
            ("ruwac", "Original robust table and unfiltered web dump have incompatible document inventories. "
                      "Phrase tokenization, lemma boundaries and denominator not demonstrably identical.")):
            for line in (LEDGER / (name + "-acquisition.jsonl")).read_text().splitlines():
                r = J(line)
                need(remaining.pop((r["lexeme_id"], r["source_id"])) == r["recorded_word"], "unmatched slot")
                file.write(dump(dict(**r, blocker=obstacle, new_exact_ipm=None, new_interval=[0, None])) + "\n")
    need(not remaining, "unprocessed slots")
    with (out / "original-736.jsonl").open("w", encoding="utf-8") as f:
        for key in sorted(originals):
            f.write(dump(originals[key]) + "\n")
    return after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path, help="GitHub artifact 16455603367 (ZIP)")
    parser.add_argument("--out", required=True, type=Path, help="new generation directory")
    parser.add_argument("--dry-run", action="store_true", help="verify projections but roll back SQL")
    parser.add_argument("--expect", type=Path, help="dry-run receipt required for application")
    args = parser.parse_args()
    need(args.dry_run == (args.expect is None), "apply requires one accepted dry-run receipt")
    out = args.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    inputs = {p.name: sha(p) for p in (DIR / "observations.py", DIR / "migrate.py",
              DIR / "lexique_heads.py", books.EVIDENCE,
              ENGINE / "engine_adapter.py", ENGINE / "frequency_profile_contract.py", D344_LOCK, DE_LOCK, *INPUTS)}
    if out.exists():
        receipt = J((out / "receipt.json").read_text())
        need(receipt["inputs"] == inputs and receipt["dry_run"] == args.dry_run
             and receipt["parent"] == BASE and sha(args.archive) == ARCHIVE, "different generation")
        need(all(sha(out / name) == digest for name, digest in receipt["files"].items()), "bad resumed output")
        if args.expect:
            need(receipt["verified_dry_run"] == sha(args.expect), "wrong dry-run anchor")
        print(dump(receipt))
        return
    with tempfile.TemporaryDirectory(prefix=".rnc-build-", dir=out.parent) as temp:
        stage = Path(temp) / "generation"
        stage.mkdir()
        db = stage / "index.sqlite"
        load_base(args.archive, db)
        c = sqlite3.connect(db)
        try:
            initialize(c)
            before = counts(c)
            need(tuple(before[k] for k in ("lexemes", "sources", "lexeme_source_rows", "lexical_points",
                                          "exact_F", "current_RNC")) == (14440, 23, 56650, 6673, 1, 0), "baseline")
            snapshot = protected(c)
            roster = original_scope(c)
            slots, external = migrate_slots(c, stage)
            french = books.apply(c, stage, history)
            need(not set(french).intersection(i for i, _ in roster), "overlap with original cohort")
            slots["additional_explicit_FR_book_zero"] = len(french)
            freq, profile_digest, changed, original = profiles(c, stage, roster, french)
            ranking = ranks(c, stage, freq, external, french)
            after = validation(c, stage, roster, original, before, snapshot)
            # Original model and membership JSON are historical review products.
            # Expose recalculated F and rankings via explicitly current projections.
            c.execute("create view rnc_current_membership as select m.id,m.lexeme_id,m.sense_id,m.family,m.language,"
                      "b.model_id,l.F_lower,l.F_upper,l.payload as frequency,m.payload as historical_review "
                      "from membership m join ipm_lexeme l on l.id=m.lexeme_id "
                      "left join binding b on b.membership_id=m.id")
            c.execute("create view rnc_current_model as select r.model,r.payload as ranking,p.payload as competitor_pool "
                      "from stage643_model_rank r join stage643_current_recorded_pool p on p.model=r.model "
                      "and p.rank_table='stage643_model_rank'")
            delta = dict(schema="interal-experimental-rnc-migration/1", profile=INDEX_PROFILE, inputs=inputs,
                         parent=BASE, source_sha256=SOURCE, profile_sha256=profile_digest,
                         before=before, after=after, observed=slots, updates=changed, ranks=ranking,
                         protected_sha256=snapshot, historical_evidence_tables=c.execute(
                             "select count(*) from rnc_schema_history").fetchone()[0],
                         production_changed=False, global_certified=False, A_P="No approved inputs in D344")
            history(c, "ipm_replay_meta", "1")
            meta = dict(schema="stage643-integrated-ipm/2", counts=after, input_index_sha256=BASE,
                        receipt_sha256=write_json(stage / "migration.json", delta),
                        replay_sha256=sha(stage / "original-736.jsonl"), source_lock_sha256=profile_digest)
            c.executemany("insert or replace into ipm_replay_meta values (?,?)",
                          ((key, dump(value)) for key, value in sorted(meta.items())))
            need(not c.execute("pragma foreign_key_check").fetchone(), "foreign_key_check")
            need([x[0] for x in c.execute("pragma integrity_check")] == ["ok"], "integrity_check")
            files = {str(f.relative_to(stage)): sha(f) for f in sorted(stage.rglob("*"))
                     if f.is_file() and not f.name.startswith("index.sqlite")}
            if args.dry_run:
                c.rollback()
            else:
                dry = J(args.expect.read_text())
                need(dry["dry_run"] and dry["files"] == files and dry["inputs"] == inputs
                     and dry["parent"] == BASE, "preflight mismatch")
                c.commit()
        finally:
            c.close()
        if args.dry_run:
            need(sha(db) == BASE, "rollback differs from D344")
            db.unlink()  # only this disposable preflight copy; source archive is immutable
        else:
            files["index.sqlite"] = sha(db)
        receipt = dict(inputs=inputs, parent=BASE, archive=ARCHIVE, dry_run=args.dry_run, files=files,
                       verified_dry_run=sha(args.expect) if args.expect else None,
                       integrity_check="ok", foreign_key_check="ok")
        write_json(stage / "receipt.json", receipt)
        os.rename(stage, out)
        print(dump(receipt))


if __name__ == "__main__":
    main()
