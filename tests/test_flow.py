"""Integration tests: one reference through M03 and M04, and a missing document that blocks."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from freight_order_demo.flow import NAMESPACE, ORG, PO, QUOTE, run
from freight_order_demo.kit import COMMIT, M04, KitError, load, verify

KIT = load()
KEY = (ORG, NAMESPACE, PO)


class RegularFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.trace = run("regular", kit=KIT)

    def test_one_reference_runs_from_quote_to_order_to_handoff(self) -> None:
        self.assertEqual(self.trace.m03_key, KEY)
        self.assertEqual(self.trace.m04_key, KEY)
        self.assertEqual(self.trace.m03_quote, QUOTE)
        self.assertEqual(self.trace.m04_quote, QUOTE)
        self.assertTrue(self.trace.same_reference)
        stages = [step.stage for step in self.trace.steps]
        self.assertEqual(stages[:3], ["Quote", "Order", "Order"])
        self.assertEqual(set(stages[3:]), {"Handoff"})

    def test_every_step_has_its_evidence_and_nothing_is_held(self) -> None:
        for step in self.trace.steps:
            with self.subTest(step=step.number):
                self.assertTrue(step.evidence)
                self.assertNotEqual(step.status, "HELD")
        self.assertEqual(self.trace.steps[0].status, "binds")
        self.assertEqual(self.trace.steps[2].status, "accepted")

    def test_the_container_is_handed_over_and_delivered(self) -> None:
        self.assertTrue(self.trace.handed_over)
        self.assertEqual(self.trace.blocked_by, "")
        handoff = [s for s in self.trace.steps if s.event.endswith("the handoff")]
        self.assertEqual([s.status for s in handoff], ["verified"])
        self.assertEqual(self.trace.steps[-1].status, "verified")


class MissingDocument(unittest.TestCase):
    def test_a_missing_customs_release_blocks_the_handoff(self) -> None:
        trace = run("missing-customs-release", kit=KIT)
        self.assertFalse(trace.handed_over)
        self.assertEqual(trace.blocked_by, "RELEASE_MISSING")
        held = [step for step in trace.steps if step.status == "HELD"]
        self.assertEqual(len(held), 1)
        self.assertTrue(held[0].event.endswith("the handoff"))
        self.assertIn("customs", held[0].evidence)
        self.assertTrue(held[0].owner)
        self.assertIn("customs release", held[0].next_step)
        self.assertTrue(trace.same_reference)

    def test_the_handoff_resumes_once_the_release_is_filed(self) -> None:
        trace = run("missing-customs-release", resolve=True, kit=KIT)
        self.assertTrue(trace.handed_over)
        self.assertEqual(trace.steps[-1].status, "handoff resumes")


class KitIntegrity(unittest.TestCase):
    def test_the_modules_match_the_published_checksums(self) -> None:
        self.assertEqual(KIT.commit, COMMIT)
        self.assertGreater(KIT.verified_files, 50)

    def test_a_changed_module_file_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "kit"
            shutil.copytree(KIT.root, copy)
            target = copy / M04 / "src" / "handoff_home" / "home.py"
            target.write_text(
                target.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8"
            )
            with self.assertRaises(KitError):
                verify(copy)


if __name__ == "__main__":
    unittest.main()
