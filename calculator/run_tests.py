import unittest, json
from tests import TestCalculator

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestCalculator)
    result = unittest.TextTestRunner(verbosity=2).run(suite)

    failed_ids = [t.id() for t, _ in result.failures]
    error_ids = [t.id() for t, _ in result.errors]
    skipped_ids = [t.id() for t, _ in getattr(result, "skipped", [])]

    report = {
        "run": result.testsRun,
        "failures": sorted(failed_ids),
        "errors": sorted(error_ids),
        "skipped": sorted(skipped_ids),
        "ok": [],  # omit unless you really need it
    }
    print("===BEGIN_JSON===")
    print(json.dumps(report))