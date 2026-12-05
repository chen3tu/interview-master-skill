import unittest

from tools.toolkit.metrics import validate_metric


class MetricTests(unittest.TestCase):
    def test_distinguishes_relative_change_and_percentage_points(self):
        self.assertEqual(validate_metric({"baseline": 15, "result": 17, "change_type": "percentage_points", "displayed_change": 2}), [])
        self.assertEqual(validate_metric({"baseline": 15, "result": 17, "change_type": "relative_percent", "displayed_change": 13.33}), [])
        self.assertTrue(validate_metric({"baseline": 15, "result": 17, "change_type": "relative_percent", "displayed_change": 2}))

    def test_ratio_and_zero_denominator(self):
        self.assertEqual(validate_metric({"numerator": 30, "denominator": 200, "displayed_percent": 15}), [])
        self.assertTrue(validate_metric({"numerator": 30, "denominator": 0, "displayed_percent": 15}))
        self.assertTrue(validate_metric({"baseline": 0, "result": 17, "change_type": "relative_percent", "displayed_change": 2}))

    def test_incomplete_numbers_do_not_get_invented(self):
        self.assertTrue(any("incomplete" in e.lower() for e in validate_metric({"baseline": 15})))

    def test_non_finite_and_boolean_numbers_are_rejected(self):
        for bad in [float("nan"), float("inf"), True, "not a number"]:
            with self.subTest(bad=bad):
                self.assertTrue(validate_metric({"numerator": bad, "denominator": 200, "displayed_percent": 15}))

    def test_change_type_and_wrong_result_are_rejected(self):
        self.assertTrue(validate_metric({"baseline": 15, "result": 17, "change_type": "automatic", "displayed_change": 2}))
        self.assertTrue(validate_metric({"numerator": 30, "denominator": 200, "displayed_percent": 25}))


if __name__ == "__main__":
    unittest.main()
