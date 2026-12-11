"""WP4 tests: python -m unittest discover -s tests -p 'test_evaluate.py'."""
import unittest
import numpy as np
from src.evaluate import threshold_from_budget, metrics, RandomDetector


class EvaluationTests(unittest.TestCase):
    def test_threshold_uses_only_legitimate(self):
        labels = ['normal', 'legit_novelty', 'normal', 'normal', 'atypical', 'unlabeled']
        scores = [0, 1, 2, 3, 1000, -1000]
        self.assertEqual(threshold_from_budget(scores, labels, .25), 2.25)
        self.assertEqual(threshold_from_budget([0, 1, 2, 3, -500, 500], labels, .25), 2.25)

    def test_metrics_and_unlabeled(self):
        m = metrics([.8, .1, .8, .1, .9, .1, .9],
                    ['normal', 'normal', 'legit_novelty', 'legit_novelty', 'atypical', 'atypical', 'unlabeled'], .5)
        self.assertEqual((m['tp'], m['fp'], m['fn'], m['tn']), (1, 2, 1, 2))
        self.assertAlmostEqual(m['precision'], 1/3)
        self.assertAlmostEqual(m['recall'], .5)
        self.assertAlmostEqual(m['f1'], .4)
        self.assertEqual(m['alerts_per_100_legit'], 50)
        self.assertEqual(m['alert_rate_legit_novelty'], .5)
        self.assertEqual(m['alert_rate_unlabeled'], 1)

    def test_ties_are_reported(self):
        scores = [1, 1, 1, 1]
        labels = ['normal'] * 4
        thr = threshold_from_budget(scores, labels, .05)
        self.assertEqual(metrics(scores, labels, thr)['alerts_per_100_legit'], 100)

    def test_invalid_inputs(self):
        for scores, labels, budget in [([1], ['atypical'], .05), ([np.nan], ['normal'], .05),
                                       ([1], ['normal'], 1), ([1, 2], ['normal'], .05), ([1], ['other'], .05)]:
            with self.assertRaises(ValueError):
                threshold_from_budget(scores, labels, budget)

    def test_missing_classes(self):
        m = metrics([.1, .9], ['normal', 'normal'], .5)
        self.assertTrue(np.isnan(m['recall']))
        self.assertTrue(np.isnan(m['alert_rate_unlabeled']))

    def test_random_control(self):
        X = np.zeros((10000, 2))
        d = RandomDetector(1).fit(X)
        thr = threshold_from_budget(d.score(X), ['normal'] * len(X))
        m = metrics(d.score(X), ['atypical'] * len(X), thr)
        self.assertLess(abs(m['recall'] - .05), .015)


if __name__ == '__main__':
    unittest.main()
