import unittest
import itertools
import math
import ir_measures


class TestMeasures(unittest.TestCase):

    def test_P(self):
        qrels = list(ir_measures.read_trec_qrels('''
0 0 D0 0
0 0 D1 1
0 0 D2 1
0 0 D3 2
0 0 D4 0
1 0 D0 1
1 0 D3 2
1 0 D5 2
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
1 0 D0 5 0.1 run
'''))
        measure = ir_measures.P@5
        result = measure.calc_aggregate(qrels, run)
        self.assertEqual(result, 0.5)
        agg_result, perq_result = measure.calc(qrels, run)
        self.assertEqual(agg_result, 0.5)
        self.assertEqual(len(perq_result), 2)

    def test_accuracy_with_another_provider(self):
        qrels = {'a': {'good': 1, 'bad': 0}, 'b': {'good': 1, 'bad': 0}}
        run = {'a': {'good': 2., 'bad': 1.}, 'b': {'bad': 2., 'other': 1.}}
        accuracy, judged = ir_measures.Accuracy, ir_measures.Judged@2

        # Query b has no retrieved relevant document. Only Judged scores it.
        standalone = ir_measures.calc([accuracy], qrels, run)
        combined = ir_measures.calc([accuracy, judged], qrels, run)
        self.assertEqual(combined.aggregated[accuracy], standalone.aggregated[accuracy])
        self.assertEqual(combined.aggregated[judged], 0.75)
        self.assertEqual([m for m in combined.per_query if m.measure == accuracy],
                         standalone.per_query)

    def test_fallback_keeps_provider_defaults_for_missing_queries(self):
        qrels = {'a': {'good': 1}, 'b': {'good': 1}}
        run = {'a': {'other': 1.}}
        accuracy, judged = ir_measures.Accuracy, ir_measures.Judged@1
        result = ir_measures.calc([judged, accuracy], qrels, run)

        # Judged fills in missing queries. Accuracy has no eligible queries.
        self.assertEqual({(m.query_id, m.measure, m.value) for m in result.per_query},
                         {('a', judged, 0.), ('b', judged, 0.)})
        self.assertTrue(math.isnan(result.aggregated[accuracy]))


if __name__ == '__main__':
    unittest.main()
