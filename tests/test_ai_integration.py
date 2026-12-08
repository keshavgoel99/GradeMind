import unittest

from modules.ai_assessment import assess_answer


class AIIntegrationTests(unittest.TestCase):
    def test_assess_answer_end_to_end_with_contradiction_and_references(self):
        criteria = [
            (
                1,
                "Volatility",
                "RAM is volatile primary memory that loses data when power is turned off.",
                10.0,
                "volatile, primary memory, power off",
                "RAM is permanent storage",
            )
        ]
        references = [
            (1, "RAM is volatile primary memory and loses its contents when power is turned off."),
            (2, "Random Access Memory is volatile and requires continuous power to retain data."),
        ]

        good_results = assess_answer(
            "RAM is volatile primary memory that loses data when power is off.",
            criteria,
            reference_answers=references,
        )
        self.assertEqual(len(good_results), 1)
        self.assertEqual(good_results[0]["criterion_id"], 1)
        self.assertGreater(good_results[0]["suggested_marks"], 5.0)
        self.assertEqual(good_results[0]["detected_contradictions"], [])

        contradictory_results = assess_answer(
            "RAM is non-volatile memory and keeps data permanently without power.",
            criteria,
            reference_answers=references,
        )
        self.assertTrue(contradictory_results[0]["review_required"])
        self.assertTrue(
            len(contradictory_results[0]["detected_contradictions"]) >= 1
            or len(contradictory_results[0]["missing_keywords"]) >= 1
        )

        empty_results = assess_answer("   ", criteria, reference_answers=references)
        self.assertEqual(empty_results, [])


if __name__ == "__main__":
    unittest.main()
