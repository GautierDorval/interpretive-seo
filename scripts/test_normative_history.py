"""Regression cases for the trusted-base comparison, independent of the network."""
import copy
import json
import subprocess
import unittest
from unittest.mock import patch

import normative_history as history


class EditionHistory(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((history.ROOT / history.DEFINITION).read_text(encoding="utf-8"))
        self.ledger = json.loads((history.ROOT / history.LEDGER).read_text(encoding="utf-8"))
        self.version = (history.ROOT / "VERSION").read_text().strip().removeprefix("v")
        self.prior = copy.deepcopy(self.ledger["versions"])
        self.journal = (history.ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    def check(self):
        history.validate(self.version, self.doc, self.ledger, self.journal,
                         self.prior, self.previous, self.previous_journal)

    def set_base(self):
        self.previous = self.version
        self.previous_journal = self.journal

    def test_same_version_changed_text_fails(self):
        self.set_base()
        self.doc["fr"]["summary"] += " Texte modifié."
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.check()

    def test_recomputed_existing_hash_fails(self):
        self.set_base()
        self.doc["en"]["summary"] += " Changed scope."
        self.ledger["versions"][self.version] = history.entry(self.doc)
        with self.assertRaisesRegex(ValueError, "disappeared or changed"):
            self.check()

    def test_cannot_remove_or_replace_published_history(self):
        self.set_base()
        for replacement in (None, history.entry(self.doc)):
            with self.subTest(replacement=bool(replacement)):
                if replacement is None:
                    self.ledger["versions"].pop("0.5.0")
                else:
                    self.ledger["versions"]["0.5.0"] = replacement
                with self.assertRaisesRegex(ValueError, "disappeared or changed"):
                    self.check()

    def test_next_edition_with_changelog(self):
        self.set_base()
        parts = list(history.version_number(self.version))
        parts[1:] = [parts[1] + 1, 0]
        self.version = ".".join(map(str, parts))
        self.doc["fr"]["summary"] += " Nouvelle portée."
        self.ledger["versions"][self.version] = history.entry(self.doc)
        with self.assertRaisesRegex(ValueError, "dated changelog"):
            self.check()
        self.journal = f"## v{self.version} — 2026-12-06\n\nRevised definition.\n\n" + self.journal
        self.check()

    def test_metadata_and_examples_are_documentary(self):
        self.set_base()
        self.doc["fr"]["metaDescription"] = "Une autre description."
        section = next(s for s in self.doc["en"]["sections"] if s.get("normativeRole") == "objects")
        section["table"]["caption"] = "Illustrations"
        self.check()

    def test_malformed_or_unavailable_base_fails(self):
        for base in ("", "0" * 40, "untrusted-branch"):
            with self.subTest(base=base), self.assertRaises(ValueError):
                history.verify(base)
        with self.assertRaises(subprocess.CalledProcessError):
            history.verify("f" * 40)

    def test_shallow_history_fails(self):
        with patch.object(history, "git", return_value="true"), self.assertRaisesRegex(ValueError, "Full Git history"):
            history.verify(history.HISTORIC)


if __name__ == "__main__":
    unittest.main()
