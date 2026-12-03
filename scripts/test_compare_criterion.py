import json
import tempfile
import unittest
from pathlib import Path

from compare_criterion import GROUP, WORKLOADS, analyze


def estimates(point: float, lower: float, upper: float) -> dict:
    return {
        "mean": {
            "point_estimate": point,
            "confidence_interval": {
                "lower_bound": lower,
                "upper_bound": upper,
            },
        }
    }


class CompareCriterionTests(unittest.TestCase):
    def test_analyze_reports_all_paired_workloads(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for _, baseline_id, cached_id in WORKLOADS:
                for identifier, point in ((baseline_id, 2_000_000), (cached_id, 1_000_000)):
                    destination = root / GROUP / identifier / "new"
                    destination.mkdir(parents=True)
                    (destination / "estimates.json").write_text(
                        json.dumps(estimates(point, point * 0.9, point * 1.1)),
                        encoding="utf-8",
                    )

            report = analyze(root)
            self.assertEqual(report.count("| Repeated measurements"), 3)
            self.assertEqual(report.count("| GHZ measurement"), 3)
            self.assertIn("| 2.000000 | 1.000000 | 2.000x |", report)
            self.assertIn("not a paired confidence interval", report)

    def test_missing_estimate_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, "Cannot read valid Criterion"):
                analyze(Path(temporary))

    def test_invalid_interval_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, baseline_id, _ = WORKLOADS[0]
            destination = root / GROUP / baseline_id / "new"
            destination.mkdir(parents=True)
            (destination / "estimates.json").write_text(
                json.dumps(estimates(1.0, 2.0, 3.0)),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "Invalid confidence interval"):
                analyze(root)


if __name__ == "__main__":
    unittest.main()
