import unittest
import itertools
import ir_measures
from ir_measures import *


class TestPynedvalEval(unittest.TestCase):

    def test_measures(self):
        qrels = list(ir_measures.read_trec_qrels('''
0 0 D0 0
0 0 D1 1
0 0 D2 1
0 1 D2 1
0 1 D3 2
0 0 D4 0
1 0 D0 1
1 0 D3 2
1 1 D5 2
'''))
        run = list(ir_measures.read_trec_run('''
0 0 D0 1 0.8 run
0 0 D2 2 0.7 run
0 0 D1 3 0.3 run
0 0 D3 4 0.4 run
0 0 D4 5 0.1 run
1 0 D1 1 0.8 run
1 0 D3 2 0.7 run
1 0 D4 3 0.3 run
1 0 D2 4 0.4 run
'''))
        measures = [
            ERR_IA@5,
            ERR_IA(rel=2)@10,
            nERR_IA@5,
            nERR_IA(rel=2)@10,
            alpha_DCG@5,
            alpha_nDCG@5,
            NRBP,
            NRBP(rel=2),
            nNRBP,
            nNRBP(rel=2),
            AP_IA,
            AP_IA(rel=2),
            P_IA@5,
            P_IA(rel=2)@10,
            StRecall@5,
            StRecall(rel=2)@10,
        ]
        provider = ir_measures.pyndeval
        expected = [metric for m in measures for metric in provider.iter_calc([m], qrels, run)]
        for order in (measures, measures[::-1]):
            self.assertCountEqual(provider.calc(order, qrels, iter(run)).per_query, expected)

    def test_judged_only(self):
        qrels = [Qrel('q', 'a', 1, '0'), Qrel('q', 'a', 1, '1')]
        run = {'q': {'unjudged': 2.0, 'a': 1.0}}
        all_docs, judged = P_IA@1, P_IA(judged_only=True)@1
        result = ir_measures.pyndeval.calc_aggregate([judged, all_docs], qrels, run)
        self.assertEqual(result, {judged: 1.0, all_docs: 0.0})

    def test_ERR_IA(self):
        qrels = list(ir_measures.read_trec_qrels('''
0 0 D0 0
0 0 D1 1
0 0 D2 1
0 1 D2 1
0 1 D3 2
0 0 D4 0
1 0 D0 1
1 0 D3 2
1 1 D5 2
'''))
        run = list(ir_measures.read_trec_run('''
0 0 D0 1 0.8 run
0 0 D2 2 0.7 run
0 0 D1 3 0.3 run
0 0 D3 4 0.4 run
0 0 D4 5 0.1 run
1 0 D1 1 0.8 run
1 0 D3 2 0.7 run
1 0 D4 3 0.3 run
1 0 D2 4 0.4 run
'''))
        provider = ir_measures.pyndeval
        measure = ir_measures.ERR_IA@20
        result = list(provider.iter_calc([measure], qrels, run))
        self.assertEqual(result[0].query_id, "0")
        self.assertAlmostEqual(result[0].value, 0.4659, places=4)
        self.assertEqual(result[1].query_id, "1")
        self.assertAlmostEqual(result[1].value, 0.1803, places=4)
        self.assertAlmostEqual(provider.calc_aggregate([measure], qrels, run)[measure], 0.3231, places=4)



if __name__ == '__main__':
    unittest.main()
