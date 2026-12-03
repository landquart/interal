from contextlib import closing
import gzip
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from screen_new_membership_packet import read_rows, scan


HERE = Path(__file__).parent
STAGE642 = HERE.parent / "evidence-6.4.2"


class MembershipPacketScreen(unittest.TestCase):
    def test_documentary_and_archive_links_hold_without_transferring_membership(self):
        technical = read_rows(HERE / "stage643-development-registry-extension-rebind-queue.jsonl.gz")[0]
        native = next(
            row for row in read_rows(STAGE642 / "remaining-native-batch-decisions-240.jsonl.gz")
            if row["disposition"] == "confirmed_documentary_current_correspondence"
        )
        proposals = [
            ("en", "DENT", "unrelated-family"),
            ("en", "swan", "another-family"),
            ("fr", "inte\u0301rim", "inter"),
            (technical["language"], technical["word"], technical["family"]),
            (native["language"], native["word"], native["query"]),
            ("en", "invented-test-proposal", "unrelated-family"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base, catalog = root / "base.sqlite", root / "catalog.sqlite"
            with closing(sqlite3.connect(base)) as db, db:
                db.executescript(
                    "CREATE TABLE owner_decision(entry_id, status);"
                    "CREATE TABLE owner_entry(id, language, word);"
                )
            with closing(sqlite3.connect(catalog)) as db, db:
                db.execute("CREATE TABLE decision(language, lemma, eligibility)")
            intake, packet = root / "intake.gz", root / "proposals.gz"
            intake.write_bytes(gzip.compress(b""))
            with gzip.open(packet, "wt", encoding="utf-8") as file:
                for language, word, query in proposals:
                    file.write(json.dumps(dict(
                        language=language, word=word, query=query,
                        known_scopes=[], explicit_exclusions=[],
                    )) + "\n")
            result = scan(base, catalog, STAGE642, intake, HERE, packet)
            intake.unlink()
            with self.assertRaises(FileNotFoundError):
                scan(base, catalog, STAGE642, intake, HERE, packet)

        self.assertEqual(result["counts"], dict(checked=6, held=5, provisionally_fresh=1))
        for held, reason in zip(result["held"], (
            "prior_documentary_review", "recent_in_chat_decision", "prior_documentary_review",
            "confirmed_archive_pending_linkage", "prior_documentary_review",
        )):
            self.assertIn(reason, held["reasons"])
            self.assertEqual(set(held), {"language", "word", "query", "reasons"})
        self.assertEqual(result["held"][0]["query"], "unrelated-family")
        self.assertEqual(result["provisionally_fresh"][0]["word"], "invented-test-proposal")

