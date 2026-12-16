"""Check archived diagnostics, not a new scientific experiment."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_etrials_aggregates import audit, load

class AuditTests(unittest.TestCase):
    def test_committed_aggregate_counts(self):
        r = audit(*load(), draws=200)
        self.assertEqual((r["test_contrasts"],r["material_contrasts"],r["material_experiments"]),(27,21,10))
        self.assertEqual(r["models"]["ridge_metadata"]["positive"],[15,16])
        self.assertEqual(r["models"]["ridge_metadata"]["negative"],[2,5])
        self.assertAlmostEqual(r["models"]["ridge_metadata"]["balanced_accuracy"],.66875)
        self.assertAlmostEqual(r["constant_positive_diagnostic"],16/21)
        self.assertAlmostEqual(r["paired_cluster_sign_flip_p"],.0625)
        self.assertEqual((r["sign_resolved"],r["ridge_correct_sign_resolved"]),(9,9))
        self.assertAlmostEqual(r["zero_effect_mae"],.1484515185)
    def test_bad_prediction_rejected(self):
        rows, preds = load()
        preds["ridge_metadata"] = preds["ridge_metadata"][:-1]
        with self.assertRaises(ValueError):
            audit(rows,preds,draws=10)

if __name__ == "__main__":
    unittest.main()
