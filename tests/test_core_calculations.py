import unittest
from unittest.mock import patch

from modules import ai_assessment
from modules.ai_assessment import (
    compute_criterion_score,
    detect_contradictions,
    normalize_reference_answers,
    split_into_sentences,
)


class _FakeConfig:
    id2label = {0: "contradiction", 1: "entailment", 2: "neutral"}


class _FakeInnerModel:
    config = _FakeConfig()


class _FakeNLIModel:
    model = _FakeInnerModel()

    def __init__(self, scores):
        self._scores = scores

    def predict(self, pairs, apply_softmax=True):
        return self._scores


class CoreCalculationTests(unittest.TestCase):
    def test_compute_criterion_score_bounds_and_weights(self):
        sem, comb, marks = compute_criterion_score(0.10, None, None, 10.0)
        self.assertEqual((sem, comb, marks), (0.0, 0.0, 0.0))

        sem, comb, marks = compute_criterion_score(0.90, 1.0, 1.0, 10.0)
        self.assertEqual((sem, comb, marks), (1.0, 1.0, 10.0))

        sem, comb, marks = compute_criterion_score(0.50, 0.8, None, 10.0)
        self.assertAlmostEqual(sem, 0.5)
        self.assertAlmostEqual(comb, 0.605)
        self.assertEqual(marks, 6.05)

        _, comb_ref, marks_ref = compute_criterion_score(0.50, 0.8, 0.5, 10.0)
        self.assertAlmostEqual(comb_ref, 0.584)
        self.assertEqual(marks_ref, 5.84)

    def test_compute_criterion_score_out_of_range_and_zero_marks(self):
        with self.assertRaises(ValueError):
            compute_criterion_score(0.5, 0.5, 0.5, 0)
        with self.assertRaises(ValueError):
            compute_criterion_score(0.5, 0.5, 0.5, -2.0)

        # Out-of-range component scores are safely clamped into [0, 1]
        sem, comb, marks = compute_criterion_score(2.5, 1.8, -0.5, 5.0)
        self.assertEqual(sem, 1.0)
        self.assertAlmostEqual(comb, 0.80)
        self.assertEqual(marks, 4.0)

    def test_sentence_split_and_reference_normalization(self):
        self.assertEqual(split_into_sentences(""), [])
        self.assertEqual(split_into_sentences("  "), [])
        self.assertEqual(split_into_sentences("A. B! C?"), ["A.", "B!", "C?"])
        self.assertEqual(
            normalize_reference_answers([(1, " Ans 1 "), "Ans 2", (2, ""), None]),
            ["Ans 1", "Ans 2"],
        )

    def test_detect_contradictions_threshold_and_false_positives(self):
        fake_nli = _FakeNLIModel([
            [0.85, 0.10, 0.05],  # Clear contradiction
            [0.40, 0.50, 0.10],  # Below threshold
            [0.72, 0.75, 0.05],  # Not dominant label -> false positive prevented
        ])
        found = detect_contradictions(
            ["RAM is non-volatile.", "RAM is fast.", "RAM is temporary."],
            "RAM is volatile primary memory.",
            fake_nli,
        )
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["sentence"], "RAM is non-volatile.")
        self.assertEqual(found[0]["confidence"], 0.85)

        # Vague/short statement skipped
        self.assertEqual(
            detect_contradictions(["RAM is fast."], "Clarity", fake_nli),
            [],
        )
        # Missing model handled gracefully
        self.assertEqual(
            detect_contradictions(["RAM is fast."], "RAM is volatile primary memory.", None),
            [],
        )

    def test_load_nli_model_failure_handled_gracefully(self):
        ai_assessment.load_nli_model.cache_clear()
        with patch.object(ai_assessment, "CrossEncoder", side_effect=RuntimeError("offline")):
            self.assertIsNone(ai_assessment.load_nli_model())
        ai_assessment.load_nli_model.cache_clear()


if __name__ == "__main__":
    unittest.main()
