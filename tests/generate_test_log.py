import csv
import sys
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT_DIR = (
    ROOT / "assignments" / "04_results_and_evaluation" / "tests"
)

COMPONENTS = ["dataset", "recommendation", "planning"]

results = []


class TestLogResult(unittest.TextTestResult):

    def startTest(self, test):
        self.start_time = time.perf_counter()
        super().startTest(test)

    def record_result(self, test, status, details=""):
        duration = time.perf_counter() - self.start_time

        results.append({
            "Component": test.id().split(".")[1],
            "Test": test.id(),
            "Status": status,
            "Execution Time (ms)": round(duration * 1000, 3),
            "Details": details
        })

    def addSuccess(self, test):
        super().addSuccess(test)
        self.record_result(test, "PASS")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record_result(test, "FAIL", str(err[1]))

    def addError(self, test, err):
        super().addError(test, err)
        self.record_result(test, "ERROR", str(err[1]))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.record_result(test, "SKIPPED", reason)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for component in COMPONENTS:
        print(f"\n===== {component.upper()} TESTS =====")

        suite = unittest.defaultTestLoader.discover(
            start_dir=str(ROOT / "tests" / component),
            pattern="test_*.py",
            top_level_dir=str(ROOT)
        )

        runner = unittest.TextTestRunner(
            verbosity=2,
            resultclass=TestLogResult
        )

        runner.run(suite)

    output_file = OUTPUT_DIR / "Test_Log.csv"

    fieldnames = [
        "Test ID",
        "Component",
        "Test",
        "Status",
        "Execution Time (ms)",
        "Details"
    ]

    with open(
        output_file, "w", newline="", encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for index, result in enumerate(results, start=1):
            writer.writerow({
                "Test ID": f"T{index:03d}",
                **result
            })

    passed = sum(r["Status"] == "PASS" for r in results)
    failed = sum(r["Status"] == "FAIL" for r in results)
    errors = sum(r["Status"] == "ERROR" for r in results)
    skipped = sum(r["Status"] == "SKIPPED" for r in results)

    print("\n===== FINAL REGRESSION SUMMARY =====")
    print(f"Total tests: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Errors: {errors}")
    print(f"Skipped: {skipped}")

    if results:
        print(f"Success rate: {passed / len(results):.2%}")

    print(f"\nTest log saved to: {output_file}")

    if failed or errors or not results:
        sys.exit(1)


if __name__ == "__main__":
    main()