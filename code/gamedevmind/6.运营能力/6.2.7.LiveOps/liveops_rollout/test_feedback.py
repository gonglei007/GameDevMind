import unittest
from checks import audit_feedback
from demo import LABELS


class FeedbackTests(unittest.TestCase):
    def test_omission(self):
        self.assertEqual(audit_feedback(LABELS, [("lag", ["t1", "t2"])]), (["t3"], ["t3"]))

    def test_billing_always_reviewed(self):
        result = audit_feedback(LABELS, [("lag", ["t1", "t2"]), ("billing", ["t3"])])
        self.assertEqual(result, ([], ["t3"]))

    def test_disagreement(self):
        self.assertEqual(audit_feedback({"x": "lag"}, [("other", ["x"])]), ([], ["x"]))

    def test_invalid_evidence(self):
        for keys in ([], ["t1", "t1"], ["t4"]):
            with self.assertRaises(ValueError):
                audit_feedback(LABELS, [("lag", keys)])
