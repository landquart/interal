"""Read the experimental family lookup at spelling and scoped-identity levels."""

import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path

from retrieval import check_pin, open_snapshot, proposal_present
from redo567.candidate_overlay import attach_candidate, load_candidate_overlay
from closure641.overlay import attach_overlay, load_overlay
from closure641.guard_overlay import attach_guard, load_guard
from raw_replay.overlay import append_candidates, load_overlay as load_raw_replay
from exact_archive import exact_route, existing_archive_paths, read_archive
from anchored_overlay import attach_anchored, open_anchored
from owner_correspondence import bind_owner_pagn, load_owner_pagn
from provisional_review import load_review
from owner_exact_reading import load_owner_exact_readings
from explicit_prose_overlay import attach_explicit_prose, load_explicit_prose
from romance_native_overlay import attach_romance, load_romance


def owner_scope_decisions(db):
    """Return exact scoped decisions, including exclusions outside the miss ledger."""
    fields = ("decision_id", "family", "language", "word", "lexeme_id", "sense_id", "status")
    for values in db.execute("""
        SELECT d.id, d.family_id, e.language, e.word, e.lexeme_id, e.sense_id, d.status
        FROM owner_decision d JOIN owner_entry e ON e.id = d.entry_id
        WHERE d.status IN ('eligible', 'excluded') ORDER BY d.id
    """):
        if not all(values):
            raise ValueError("Incomplete owner decision identity")
        yield dict(zip(fields, values))


class FamilyLookup:
    def __init__(self, snapshot, confirmed, candidates, edition=None, archived=None, decisions=(), article_local=None, supplementary=None, guarded=None, raw_replay=None, anchored=None, owner_correspondences=None, documentary_review=None, owner_exact_readings=None, explicit_prose=None, romance_native=None):
        self.snapshot = snapshot
        self.article_local = article_local
        self.supplementary = supplementary
        self.guarded = guarded
        self.raw_replay = raw_replay
        self.anchored = anchored
        self.owner_correspondences = owner_correspondences
        self.documentary_review = documentary_review
        self.owner_exact_readings = owner_exact_readings
        self.explicit_prose = explicit_prose
        self.romance_native = romance_native
        self.confirmed = defaultdict(list)
        for row in confirmed:
            key = row["family"], row["language"], row["word"]
            self.confirmed[key].append(row)
        self.decisions = defaultdict(list)
        for row in decisions:
            key = row["family"], row["language"], row["word"]
            if not row["lexeme_id"] or not row["sense_id"] or row["status"] not in ("eligible", "excluded"):
                raise ValueError("Incomplete scoped decision")
            self.decisions[key].append(row)
        self.candidates = {}
        self.edition = edition
        self.archived = None
        if archived is not None:
            self.archived = defaultdict(list)
            for row in archived:
                self.archived[row["query"], row["family"], row["language"], row["word"]].append(row)
        for row in candidates:
            key = row["query"], row["language"], row["word"]
            if row["status"] != "candidate_only" or key in self.candidates:
                raise ValueError(f"Unexpected candidate identity: {key}")
            self.candidates[key] = row

    def lookup(self, query, family, language, word, lexeme_id=None, sense_id=None):
        if (lexeme_id is None) != (sense_id is None) or lexeme_id == "" or sense_id == "":
            raise ValueError("Both lexical identity and sense identity are required")
        if family.startswith("et11:family:") and query != family.replace("et11:family:", "et11:element:", 1):
            raise ValueError("Query and family identity disagree")
        spelling = (query, language, word)
        result = {
            "legacy_spelling_candidate": proposal_present(self.snapshot, spelling),
            "additional_spelling_candidate": self.candidates.get(spelling),
            "existing_confirmed_scopes": self.confirmed.get((family, language, word), []),
        }
        if self.edition is not None:
            result["dictionary_edition_spelling_candidate"] = self.edition.get(spelling)
        if self.archived is not None:
            result["reconciled_archival_scopes"] = self.archived.get((query, family, language, word), [])
            blocked = {(r["lexeme_id"], r["sense_id"]) for r in self.decisions.get((family, language, word), [])
                       if r["status"] == "excluded"}
            result["previously_confirmed_archive_options"] = existing_archive_paths(
                r for r in result["reconciled_archival_scopes"]
                if r.get("status") != "stage02_archived_confirmation" or
                (r.get("lexeme_id"), r.get("sense_id")) not in blocked)
        result["owner_scope_decisions"] = self.decisions.get((family, language, word), [])
        if lexeme_id is not None:
            def exact(rows):
                return [r for r in rows if (r.get("lexeme_id"), r.get("sense_id")) == (lexeme_id, sense_id)]
            decisions = exact(result["owner_scope_decisions"])
            confirmed = exact(result["existing_confirmed_scopes"])
            archived = exact(result.get("reconciled_archival_scopes", []))
            statuses = {r["status"] for r in decisions}
            if len(statuses) > 1 or ("excluded" in statuses and confirmed):
                raise ValueError("Conflicting current authority for scoped identity")
            archive_status = {r["status"] for r in archived}
            if "excluded" in statuses or "later_exclusion" in archive_status:
                status = "owner_excluded"
            elif "eligible" in statuses or confirmed:
                status = "owner_eligible"
            elif len(archive_status) > 1:
                raise ValueError("Conflicting archival scope states")
            elif archive_status:
                status = next(iter(archive_status))
            else:
                status = "unresolved"
            result["scope_resolution"] = {
                "lexeme_id": lexeme_id, "sense_id": sense_id, "status": status,
                "owner_decisions": decisions, "confirmed_scopes": confirmed,
                "archival_scopes": archived,
                "previously_confirmed_archive_route": exact_route(status, archived),
            }
            exact_key=(query,family,language,word,lexeme_id,sense_id)
            if self.owner_correspondences is not None:
                result["scope_resolution"]["owner_correspondence"] = (
                    None if status=="owner_excluded" else self.owner_correspondences.get(exact_key)
                )
            if self.documentary_review is not None:
                result["scope_resolution"]["documentary_review"] = (
                    None if status=="owner_excluded" else self.documentary_review.get(exact_key)
                )
            if self.owner_exact_readings is not None:
                result["scope_resolution"]["owner_exact_reading"] = (
                    None if status == "owner_excluded" else self.owner_exact_readings.get(exact_key)
                )
        result = attach_candidate(result, self.article_local, query, language, word)
        result = attach_overlay(result, self.supplementary, query, language, word)
        result = attach_guard(result, self.guarded, query, language, word)
        result = append_candidates(result, self.raw_replay, query, language, word)
        result = attach_anchored(result, self.anchored, query, language, word)
        result = attach_explicit_prose(result, self.explicit_prose, query, language, word)
        return attach_romance(result, self.romance_native, query, language, word)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    parser.add_argument("--full-edition", action="store_true")
    parser.add_argument("--reconciled-archives", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--without-archive", action="store_true", help="Run without exact previously confirmed archive routes for diagnostic comparisons")
    parser.add_argument("--article-local", action="store_true", help="Expose pinned candidate-only article-local routes")
    parser.add_argument("--supplementary", action="store_true", help="Expose pinned candidate-only supplemental replay routes")
    parser.add_argument("--root-guarded", action="store_true", help="Expose root-guarded candidate-only routes")
    parser.add_argument("--raw-replay", type=Path, help="Expose full-source candidates from a verified replay output directory")
    parser.add_argument("--anchored-derivatives", type=Path, help="Expose full prior-scope candidate experiments")
    parser.add_argument("--explicit-prose", type=Path, help="Expose explicit native prose spelling candidates")
    parser.add_argument("--romance-native", type=Path, help="Expose guarded native ES/IT/FR edition candidates")
    parser.add_argument("--lexeme-id")
    parser.add_argument("--sense-id")
    parser.add_argument("query")
    parser.add_argument("family")
    parser.add_argument("language")
    parser.add_argument("word")
    args = parser.parse_args()
    receipt = json.loads((args.output / "receipt.json").read_text())
    confirmed = args.output / "confirmed-routes.jsonl"
    candidates = args.output / "native-candidates.jsonl.gz"
    check_pin(confirmed, receipt["output_pins"][confirmed.name])
    check_pin(candidates, receipt["candidate_archive_sha256"])
    edition = None
    if args.full_edition:
        edition_receipt = json.loads((args.output / "edition-ledger" / "receipt.json").read_text())
        metadata = edition_receipt["languages"][args.language]
        source = args.output / "edition-candidates" / f"{args.language}.jsonl.gz"
        check_pin(source, metadata["candidates_sha256"])
        with gzip.open(source, "rt", encoding="utf-8") as file:
            edition = {(r["query"], r["language"], r["word"]): r for r in map(json.loads, file)}
    article_local = load_candidate_overlay(args.output / "redo567" / "verified.zip") if args.article_local else None
    supplementary = load_overlay(args.output / "closure641" / "closure641.zip") if args.supplementary else None
    guarded = load_guard(args.output / "closure641" / "guard641.zip") if args.root_guarded else None
    raw_replay = load_raw_replay(args.raw_replay) if args.raw_replay else None
    anchored = open_anchored(args.anchored_derivatives) if args.anchored_derivatives else None
    explicit = load_explicit_prose(args.explicit_prose) if args.explicit_prose else None
    romance = load_romance(args.romance_native) if args.romance_native else None
    with open_snapshot(args.inputs) as db, confirmed.open(encoding="utf-8") as authority, \
         gzip.open(candidates, "rt", encoding="utf-8") as experimental:
        if args.reconciled_archives and args.without_archive:
            parser.error("--reconciled-archives and --without-archive are mutually exclusive")
        archived = None if args.without_archive else read_archive(args.output / "archive-ledger", db)
        owner_index = bind_owner_pagn(db, load_owner_pagn(Path(__file__).parent / "owner-pagn-decisions.json"))
        review = None if args.without_archive else load_review(Path(__file__).parent / "provisional-documentary-review.json", db)
        exact_readings = None if review is None else load_owner_exact_readings(
            Path(__file__).parent / "owner-exact-reading-decisions.json", review)
        index = FamilyLookup(db, map(json.loads, authority), map(json.loads, experimental), edition, archived, owner_scope_decisions(db), article_local, supplementary, guarded, raw_replay, anchored, owner_index, review, exact_readings, explicit, romance)
        print(json.dumps(index.lookup(args.query, args.family, args.language, args.word, args.lexeme_id, args.sense_id),
                         ensure_ascii=False, indent=2))
