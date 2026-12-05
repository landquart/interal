"""Reconcile the historical cache with the locked development model replay."""
from argparse import ArgumentParser
import base64
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import unicodedata
from zipfile import ZipFile

from integrate_stage643_development_ledger import NAME as LEDGER
from inventory_model_frequency_scopes import dump
from prioritize_stage643_complete_source_bundles import current_bundle
from run_stage643_development_scale_pilot import census, unpack
from run_stage643_development_scale_rank_replay import comparison, load_caps
from select_stage643_observed_representatives import obj, read
from stage643_historical_replay_locks import (
    EDITIONS, GROUPS, PRE_WAVE10_GROUPS, PRE_WAVE10_REGISTRY, REGISTRY, ROUTES,
)

HERE = Path(__file__).resolve().parent
FORMATION = "earliest_model_documentation_needed"


def normalized(word):
    return unicodedata.normalize("NFC", word.strip()).casefold()


def lookup_key(language, word):
    word = normalized(word)
    if language.startswith("la"):
        word = "".join(c for c in unicodedata.normalize("NFD", word)
                       if not unicodedata.combining(c)).replace("v", "u").replace("j", "i")
        return "la", word
    return language, word


def cache_articles(directory, lookups):
    articles = defaultdict(list)
    source_counts = {}
    for language, (source_pin, record_pin) in sorted(EDITIONS.items()):
        with ZipFile(directory / f"{language}.zip") as archive:
            receipt = json.loads(archive.read("receipt.json"))
            if (receipt["source_sha256"], receipt["record_output_sha256"], receipt["edition"]) != (
                    source_pin, record_pin, language) or not receipt["original_pin_match"]:
                raise ValueError(f"{language}: source lock mismatch")
            checksum = sha256()
            count = 0
            with archive.open("records.jsonl.gz") as member, gzip.GzipFile(fileobj=member) as stream:
                for line in stream:
                    checksum.update(line)
                    count += 1
                    row = json.loads(line)
                    key = lookup_key(row["language"], row["word"])
                    if key not in lookups:
                        continue
                    raw = base64.b64decode(row.pop("raw_base64"), validate=True)
                    if row["source_sha256"] != source_pin or sha256(raw).hexdigest() != row["raw_sha256"]:
                        raise ValueError(f"{language}: article lock mismatch")
                    article = json.loads(raw)
                    if article["word"] != row["word"] or article["lang_code"] != row["language"]:
                        raise ValueError(f"{language}: article identity mismatch")
                    articles[key].append({**row, "pos": article.get("pos"), "senses": [
                        {"slot": index, "glosses": sense.get("glosses", []),
                         "form_of": sense.get("form_of", []), "tags": sense.get("tags", [])}
                        for index, sense in enumerate(article.get("senses", []))],
                        "etymology": article.get("etymology_text"),
                        "etymology_templates": article.get("etymology_templates", [])})
            if checksum.hexdigest() != record_pin or count != receipt["counts"]["records"]:
                raise ValueError(f"{language}: incomplete cache")
            source_counts[language] = {"cache_records_read": count,
                                       "original_edition_rows_in_source_receipt": receipt["counts"]["lines"]}
    return articles, source_counts


def single_rivals(frame, caps, groups, registry, known_bindings=()):
    identities = {scope: (family, language) for scope, family, language, _, _ in frame}
    lane = {}
    for group in groups:
        for scope in group["scopes_awaiting_current_formative_proof"]:
            lane[scope] = "formation"
        for scope in group["scopes_awaiting_typed_frequency_proof"]:
            if scope in lane:
                raise ValueError("Overlapping pending formation and frequency lanes")
            lane[scope] = "typed_frequency"

    bound = {}
    incumbents = []
    for row in registry:
        model, family, language = (row["model"], row["family"], row["language"])
        working = row.get("working_representative")
        for candidate in (working, row.get("conditional_representative")):
            if candidate and candidate["scope"] in identities:
                if identities[candidate["scope"]] != (family, language):
                    raise ValueError("Incumbent scope crosses family or language")
        scopes = set(row.get("new_documented_scopes", ()))
        scopes.update(q["scope"] for q in (working, row.get("conditional_representative")) if q)
        for scope in scopes & identities.keys():
            if identities[scope] != (family, language) or bound.setdefault(scope, model) != model:
                raise ValueError("Conflicting archived binding")
        if working and working["scope"] in identities:
            incumbents.append((model, family, language, working["scope"], working["lexeme"], working["F"]))
    for row in known_bindings:
        scope = row["scope"]
        if scope in identities and row["authority"] == "exact_confirmed_archive_scope":
            model = row["documented_model"]
            if identities[scope] != (row["family"], row["language"]) or bound.setdefault(scope, model) != model:
                raise ValueError("Archived review contradicts registry or scope identity")
    _, outcomes = comparison(frame, bound, incumbents, caps)
    pools = defaultdict(list)
    for scope, family, language, _, _ in frame:
        pools[family, language].append(scope)
    current = []
    for model, family, language, incumbent, _, floor in incumbents:
        if outcomes[model][1] == 1:
            rival, = (scope for scope in pools[family, language]
                      if scope != incumbent and bound.get(scope, model) == model
                      and caps.get(scope, 100) >= floor[0])
            current.append({"model": model, "incumbent_scope": incumbent, "rival": rival,
                            "lower_F": floor[0], "rival_upper_F": caps.get(rival, 100),
                            "proof_needed": lane.get(rival, "outside_pending_lanes")})

    return sorted(current, key=lambda row: row["model"]), lane, bound


def rival_review(base, groups, registry, pre_wave10):
    frame = census(base)
    caps = load_caps(HERE)
    original_groups = unpack(pre_wave10 / "archived-group-blockers.jsonl.gz", PRE_WAVE10_GROUPS)
    original_registry = unpack(pre_wave10 / "working-model-registry.jsonl.gz", PRE_WAVE10_REGISTRY)
    original, _, _ = single_rivals(frame, caps, original_groups, original_registry)
    former_method, _, _ = single_rivals(frame, caps, groups, registry)
    binding_pin = obj(HERE, LEDGER)["source_digests"]["reviewed"]
    bindings = read(HERE, "integrated-reviewed-bindings", binding_pin)
    current, current_lanes, current_bindings = single_rivals(frame, caps, groups, registry, bindings)
    plan = json.loads((HERE / "stage643-single-rival-priorities-wave10.json").read_bytes())
    published = {(record["model"], record["incumbent_scope"], batch["scope"]): batch["proof_needed"]
                 for batch in plan["priority_queue"] for record in batch["records"]}
    reconstructed = {(row["model"], row["incumbent_scope"], row["rival"]): row["proof_needed"]
                     for row in original if row["proof_needed"] != "outside_pending_lanes"}
    if reconstructed != published or len(original) != plan["potential_comparisons"]:
        raise ValueError("Replayed comparison identities differ from wave 10")
    active = {(row["model"], row["incumbent_scope"], row["rival"]) for row in current}
    for row in original:
        row["current_documented_rival_model"] = current_bindings.get(row["rival"])
        row["rival_is_bound_to_different_model"] = (
            row["current_documented_rival_model"] not in (None, row["model"]))
        row["current_rival_lane"] = current_lanes.get(row["rival"], "outside_pending_lanes")
        row["still_same_single_rival_comparison"] = (
            row["model"], row["incumbent_scope"], row["rival"]) in active
    return current, original, len(former_method), binding_pin


def run(base, replay, pre_wave10, prior_routes, editions, out):
    groups = unpack(replay / "archived-group-blockers.jsonl.gz", GROUPS)
    registry = unpack(replay / "working-model-registry.jsonl.gz", REGISTRY)
    prior = unpack(prior_routes, ROUTES)
    pending = {scope: (group["family"], group["language"], group["old_model"])
               for group in groups if group["first_actual_blocker"] == FORMATION
               for scope in group["scopes_awaiting_current_formative_proof"]}
    current_rivals, wave10, former_method_count, binding_pin = rival_review(base, groups, registry, pre_wave10)
    rivals = Counter(row["rival"] for row in current_rivals)
    routes = []
    for row in prior:
        scopes = sorted(pending.keys() & set(row["recipient_scopes"]))
        if scopes:
            routes.append({**row, "recipient_scopes": scopes,
                           "recipient_languages": sorted({pending[scope][1] for scope in scopes}),
                           "archival_groups": sorted({pending[scope][2] for scope in scopes}),
                           "single_rival_comparisons": sum(rivals[scope] for scope in scopes)})
    routes.sort(key=lambda row: (-len(row["archival_groups"]), -len(row["recipient_languages"]),
                                -row["single_rival_comparisons"], row["route"]))
    query_keys = {lookup_key(*row["route"]) for row in routes}
    articles, counts = cache_articles(editions, query_keys)
    for row in routes:
        language, heading = row["route"]
        docs = articles[lookup_key(language, heading)]
        row["cached_article_locators"] = [
            {key: doc[key] for key in ("edition", "line", "source_sha256", "raw_sha256", "language", "word", "pos")}
            for doc in docs]
        row["exact_cache_heading"] = any(
            doc["language"] == language and normalized(doc["word"]) == normalized(heading) for doc in docs)

    out.mkdir(parents=True, exist_ok=True)
    bundles, bundle_receipt = current_bundle(HERE, groups)
    reviewed = json.loads((HERE / "stage643-shared-history-adjudication.json").read_bytes())
    prior_handoff = json.loads((HERE / "stage643-historical-cache-reuse-20261204.json").read_bytes())
    owners = prior_handoff["national_model_ownership"]
    priority_models = json.loads((HERE / "stage643-shared-history-priority-models.json").read_bytes())
    by_model = {row["model"]: set(row.get("new_documented_scopes", ())) for row in registry}
    if not all(row["scope"] in by_model[row["documented_model"]] for row in priority_models["records"]):
        raise ValueError("Priority model review has not been applied to the locked replay")
    by_route = {tuple(row["route"]): row for row in routes}
    scoped_reviews = []
    for row in reviewed:
        active = by_route[tuple(row["historical_route"])]
        if {link["scope"] for link in row["recipient_links"]} != set(active["recipient_scopes"]):
            raise ValueError("Historical adjudication references a different recipient cohort")
        for link in row["recipient_links"]:
            if pending[link["scope"]][1] != link["language"]:
                raise ValueError("Historical adjudication crosses a national review boundary")
            scoped_reviews.append({**link, "historical_route": row["historical_route"],
                                   "archive_group": pending[link["scope"]][2],
                                   "national_review_stream": owners[link["language"]]})
    links = sum(len(row["recipient_scopes"]) for row in routes)
    receipt = {
        "schema": "stage643-shared-history-locked-recheck/1",
        "archive_groups": len(groups),
        "first_blockers": dict(Counter(group["first_actual_blocker"] for group in groups)),
        "pending_formation_scopes": len(pending),
        "scope_route_requests_before_deduplication": links,
        "distinct_historical_routes": len(routes),
        "duplicate_scope_route_lookups_avoided": links - len(routes),
        "normalized_cache_keys": len(query_keys),
        "cached_editions": counts,
        "routes_with_exact_cache_heading": sum(row["exact_cache_heading"] for row in routes),
        "routes_with_cached_articles": sum(bool(row["cached_article_locators"]) for row in routes),
        "scopes_with_historical_route": len({scope for row in routes for scope in row["recipient_scopes"]}),
        "cross_language_routes": sum(len(row["recipient_languages"]) > 1 for row in routes),
        "shared_branch_analyses_reviewed": len(reviewed),
        "recipient_records_for_language_owners": len(scoped_reviews),
        "priority_working_model_bindings_replayed": priority_models["bindings"],
        "shared_branch_review_models_assigned": 0,
        "global_representatives_certified": 0,
        "production_changed": False,
        "wave10_reconstructed_comparisons": len(wave10),
        "wave10_original_lanes": dict(Counter(row["proof_needed"] for row in wave10)),
        "wave10_current_rival_lanes": dict(Counter(row["current_rival_lane"] for row in wave10)),
        "wave10_same_single_rival_comparisons_still_active": sum(
            row["still_same_single_rival_comparison"] for row in wave10),
        "wave10_rivals_proven_other_model": sum(row["rival_is_bound_to_different_model"] for row in wave10),
        "wave10_other_model_comparisons_previously_outside_pending_lanes": sum(
            row["rival_is_bound_to_different_model"] and row["proof_needed"] == "outside_pending_lanes"
            for row in wave10),
        "earlier_exact_binding_digest": binding_pin,
        "current_single_rival_comparisons_using_previous_method": former_method_count,
        "current_single_rival_comparisons": len(current_rivals),
        "current_single_rival_lanes": dict(Counter(row["proof_needed"] for row in current_rivals)),
        "whole_group_source_bundles": bundle_receipt,
        "outputs": {
            name: dump(out / f"{name}.jsonl.gz", rows)
            for name, rows in (
                ("historical-route-handoff", routes),
                ("historical-owner-review-handoff", scoped_reviews),
                ("priority-model-owner-handoff", [
                    {"scope": row["scope"], "language": row["language"],
                     "national_review_stream": owners[row["language"]],
                     "working_model": row["documented_model"],
                     "final_national_model_certified": False}
                    for row in priority_models["records"]
                ]),
                ("wave10-reconstructed-comparisons", wave10),
                ("current-single-rival-comparisons", current_rivals),
                ("current-whole-group-source-bundles", bundles),
            )
        },
    }
    (out / "receipt.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    arguments = ArgumentParser(description=__doc__)
    for name in ("base", "replay", "pre-wave10", "prior-routes", "editions", "out"):
        arguments.add_argument(f"--{name}", type=Path, required=True)
    run(**vars(arguments.parse_args()))
