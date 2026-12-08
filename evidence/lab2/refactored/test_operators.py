"""Tests with artificial scores only; no model inference is performed."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from monai.deploy.core import Application
from refactored_mednist import ConfidenceCheckOperator, ResultWriterOperator
from result_contract import MEDNIST_CLASSES, RESULT_SCHEMA, model_version_for, requires_review, validate_result


def fixture(confidence=0.2):
    sha256 = "a" * 64
    return {
        "image": "synthetic-test.jpeg", "prediction": MEDNIST_CLASSES[0], "confidence": confidence,
        "model_version": model_version_for(sha256), "inference_time_ms": 1.0, "prediction_index": 0,
        "class_probabilities": dict(zip(
            MEDNIST_CLASSES, [confidence] + [(1 - confidence) / 5] * 5, strict=True
        )), "device": "cpu", "model_sha256": sha256,
    }


def input_port(expected, data):
    def receive(name):
        assert name == expected
        return data
    return SimpleNamespace(receive=receive)


def evaluate(fragment, source, threshold=0.8):
    result = []
    check = ConfidenceCheckOperator(fragment, threshold=threshold, name="test_check")

    def emit(value, name):
        assert name == "reviewed_result"
        result.append(value)

    check.compute(input_port("inference", source), SimpleNamespace(emit=emit), None)
    reviewed, = result
    return reviewed


class ConfidenceTests(unittest.TestCase):
    def test_threshold_branches_and_immutable_predictions(self):
        for score, threshold, expected in ((0.2, 0.8, True), (0.8, 0.8, False), (0.9, 0.8, False),
                                           (1.0, 0.8, False), (0.2, 0.1, False)):
            with self.subTest(score=score, threshold=threshold):
                original = fixture(score)
                saved = deepcopy(original)
                actual = evaluate(Application(), original, threshold)
                print(f"score={score!r} threshold={threshold} expected={expected} actual={actual['review_required']}")
                self.assertIs(actual["review_required"], expected)
                self.assertEqual(original, saved)
                self.assertEqual({key: actual[key] for key in original}, saved)

    def test_zero_and_one_for_shared_comparator(self):
        for score, expected in ((0, True), (1, False)):
            actual = requires_review(score, 0.8)
            print(f"shared comparator input={score} expected={expected} actual={actual}")
            self.assertIs(actual, expected)
        # Zero can be tested at the comparator, but cannot be the maximum of six normalized scores.
        with self.assertRaisesRegex(ValueError, "confidence and prediction") as failure:
            invalid = fixture(0.2)
            invalid["confidence"] = 0
            evaluate(Application(), invalid)
        print(f"full payload with an inconsistent zero confidence expected ValueError, actual {failure.exception}")

    def test_invalid_confidence_values(self):
        for score in (-0.001, 1.01, float("nan"), float("inf"), -float("inf"), True, "0.5"):
            with self.subTest(score=score):
                invalid = fixture()
                invalid["confidence"] = score
                with self.assertRaisesRegex(ValueError, "confidence must") as failure:
                    evaluate(Application(), invalid)
                print(f"confidence={score!r} expected ValueError, actual {failure.exception}")

    def test_invalid_threshold_values(self):
        for threshold in (-0.01, 1.01, float("nan"), float("inf"), -float("inf"), False, "0.8"):
            with self.subTest(threshold=threshold):
                with self.assertRaisesRegex(ValueError, "confidence_threshold must") as failure:
                    evaluate(Application(), fixture(), threshold)
                print(f"threshold={threshold!r} expected ValueError, actual {failure.exception}")

    def test_missing_fields_and_invalid_probabilities(self):
        for name in ("confidence", "prediction", "class_probabilities"):
            with self.subTest(missing=name):
                invalid = fixture()
                del invalid[name]
                with self.assertRaisesRegex(ValueError, "missing=") as failure:
                    evaluate(Application(), invalid)
                print(f"missing field={name} expected ValueError, actual {failure.exception}")
        invalid = fixture()
        invalid["class_probabilities"][MEDNIST_CLASSES[1]] = 0
        with self.assertRaisesRegex(ValueError, "sum to 1") as failure:
            evaluate(Application(), invalid)
        print(f"invalid probability sum expected ValueError, actual {failure.exception}")


class WriterTests(unittest.TestCase):
    def test_json_round_trip_and_identical_schema(self):
        with TemporaryDirectory() as directory:
            key_sets = []
            for suffix, threshold, expected in (("review", 0.8, True), ("pass", 0.1, False)):
                folder = Path(directory) / suffix
                fragment = Application()
                result = evaluate(fragment, fixture(), threshold)
                writer = ResultWriterOperator(fragment, output_folder=folder, name="test_writer")
                writer.compute(input_port("reviewed_result", result), None, None)
                raw = (folder / "output.json").read_text()
                actual = json.loads(raw)
                print(f"threshold={threshold} expected review={expected} actual JSON={raw.strip()}")
                self.assertEqual(actual, result)
                self.assertIs(actual["review_required"], expected)
                validate_result(actual)
                key_sets.append(actual.keys())
                self.assertEqual(list(folder.iterdir()), [folder / "output.json"])
            self.assertEqual(key_sets[0], key_sets[1])
            self.assertEqual(key_sets[0], set(RESULT_SCHEMA["required"]))
            print("Both JSON objects share the same required fields and schema.")

    def test_writer_rejects_invalid_result_and_preserves_existing_output(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory) / "results"
            fragment = Application()
            result = evaluate(fragment, fixture())
            writer = ResultWriterOperator(fragment, output_folder=folder, name="test_writer")
            with self.assertRaisesRegex(ValueError, "review_required") as invalid:
                writer.compute(input_port("reviewed_result", {**result, "review_required": False}), None, None)
            self.assertFalse((folder / "output.json").exists())
            print(f"conflicting review flag expected ValueError, actual {invalid.exception}")
            writer.compute(input_port("reviewed_result", result), None, None)
            existing = (folder / "output.json").read_bytes()
            with self.assertRaises(FileExistsError) as collision:
                writer.compute(input_port("reviewed_result", result), None, None)
            self.assertEqual((folder / "output.json").read_bytes(), existing)
            print(f"existing output expected FileExistsError, actual {collision.exception}")


if __name__ == "__main__":
    print("Artificial unit-test fixtures only. These scores are not model measurements.", flush=True)
    unittest.main(verbosity=2)
