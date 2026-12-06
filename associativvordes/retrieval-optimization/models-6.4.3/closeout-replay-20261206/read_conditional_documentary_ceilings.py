"""Restrict a source-backed spelling ceiling to the exact observed documentary alternatives."""
import collections
import json
import math
import sqlite3

from automatic_frequency import recalc, interval

def verify_documentary_ceilings(con: sqlite3.Connection, outside: dict, partial_models: set, revision: list):
    cfg = collections.defaultdict(dict)
    for sid, lang, payload in con.execute("select id,language,payload from ipm_source"):
        cfg[lang][sid] = json.loads(payload)["lock"]
    certified = {}
    for packet in revision:
        model, key, lang = (packet[k] for k in ("model", "key", "language"))
        if model not in partial_models or any(packet[k] for k in ("capture_added", "lexical_frequency_added", "membership_added")):
            raise ValueError(f"{model} ceiling is not a partial read-only comparison")
        q = (model, key)
        if q in certified:
            raise ValueError(f"{q} duplicate ceiling")
        candidates = [s for s in outside[model]["observed_outside_candidates"] if s["key"] == key]
        if len(candidates) != 1:
            raise ValueError(f"{q} exact spelling aggregate not found")
        obs = {(x["word"], x["pos"]) for x in candidates[0]["observations"]}
        scoped = {(x["word"], x["POS"]) for x in packet["observations"]}
        if not (obs == scoped and scoped):
            raise ValueError(f"{q} does not cover every documented spelling and POS")
        ceilings = []
        for o in packet["observations"]:
            v = o["recomputed_source_bounds"]
            if set(cfg[lang]) != set(v):
                raise ValueError(f"{q} exact approved source slots mismatch")
            _, fhi = interval(o["after_F"], 100)
            current, _ = recalc(cfg[lang], v)
            if not math.isclose(fhi, current[1], rel_tol=1e-14, abs_tol=1e-14):
                raise ValueError(f"{q} F aggregation is not reproducible")
            for sid, e in o["category_ceiling_evidence"].items():
                if e["approved_sha256"] != cfg[lang][sid]["sha256"] or e["finite_raw_lemma_aggregate_only"] is not True:
                    raise ValueError(f"{q} corpus pin drift")
                if v[sid][1] is None or v[sid][1] + 1e-12 < e["ceiling_IPM"]:
                    raise ValueError(f"{q} unsafe corpus ceiling")
            ceilings.append(current[1])
        hi = interval([0, packet["after_upper_F"]], 100)[1]
        if not math.isclose(hi, min(packet["before_upper_F"], max(ceilings)), rel_tol=1e-14, abs_tol=1e-14):
            raise ValueError(f"{q} must use the maximum over every documented spelling/POS bound")
        if hi > packet["before_upper_F"] + 1e-12:
            raise ValueError(f"{q} reported interval is not a tightening")
        certified[q] = max(ceilings)
    return certified
