import pytest

from ir_measures import AP, Judged, Qrel, ScoredDoc, iter_calc, iter_calc_grouped, nDCG


@pytest.mark.parametrize("qrel_format", ["dict", "iterator", "dataframe"])
def test_iter_calc_grouped_matches_batch(qrel_format):
    original = {
        "a": {"x": 2, "y": 0},
        "b": {"x": 1, "y": 2},
        "missing": {"x": 1},
        "no_positives": {"x": 0},
    }
    docs = [
        ScoredDoc("b", "y", 2),
        ScoredDoc("b", "x", 1),
        ScoredDoc("a", "x", 2),
        ScoredDoc("a", "z", 2),
        ScoredDoc("no_positives", "x", 1),
        ScoredDoc("unknown", "x", 1),
    ]
    measures = [AP, Judged @ 2, nDCG @ 2]

    def qrels():
        records = [Qrel(qid, doc, rel) for qid, group in original.items()
                   for doc, rel in group.items()]
        if qrel_format == "dict":
            return original
        if qrel_format == "dataframe":
            pd = pytest.importorskip("pandas")
            return pd.DataFrame(records)
        return iter(records)

    assert set(iter_calc_grouped(iter(measures), qrels(), iter(docs))) == set(
        iter_calc(measures, qrels(), docs)
    )


def test_iter_calc_grouped_yields_before_consuming_later_queries():
    def docs():
        yield ScoredDoc("a", "x", 1.0)
        yield ScoredDoc("b", "x", 1.0)
        pytest.fail("The evaluator consumed more than one query and its lookahead.")

    result = iter_calc_grouped([AP, Judged @ 1], {"a": {"x": 1}, "b": {"x": 1}}, docs())
    assert next(result).query_id == "a"
    assert next(result).query_id == "a"


def test_iter_calc_grouped_rejects_noncontiguous_query():
    docs = [ScoredDoc(qid, "x", 1.0) for qid in ["a", "b", "a"]]
    with pytest.raises(ValueError, match="not grouped by query ID"):
        list(iter_calc_grouped([AP], {"a": {"x": 1}, "b": {"x": 1}}, iter(docs)))


def test_iter_calc_grouped_defaults_for_empty_run():
    assert list(iter_calc_grouped([AP, AP], {"a": {"x": 1}}, iter(()))) == list(
        iter_calc([AP], {"a": {"x": 1}}, [])
    )
