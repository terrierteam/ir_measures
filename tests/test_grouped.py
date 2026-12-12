import pytest

from ir_measures import AP, Judged, NumQ, NumRel, Qrel, ScoredDoc, iter_calc, iter_calc_by_query, nDCG


@pytest.mark.parametrize("qrel_format", ["dict", "iterator", "dataframe"])
def test_iter_calc_by_query_matches_batch(qrel_format):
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

    assert set(iter_calc_by_query(iter(measures), qrels(), iter(docs))) == set(
        iter_calc(measures, qrels(), docs)
    )


def test_iter_calc_by_query_yields_before_consuming_later_queries():
    def docs():
        yield ScoredDoc("a", "x", 1.0)
        yield ScoredDoc("b", "x", 1.0)
        pytest.fail("The evaluator consumed more than one query and its lookahead.")

    result = iter_calc_by_query([AP, Judged @ 1], {"a": {"x": 1}, "b": {"x": 1}}, docs())
    assert next(result).query_id == "a"
    assert next(result).query_id == "a"


def test_iter_calc_by_query_rejects_noncontiguous_query():
    docs = [ScoredDoc(qid, "x", 1.0) for qid in ["a", "b", "a"]]
    with pytest.raises(ValueError, match="not grouped by query ID"):
        list(iter_calc_by_query([AP], {"a": {"x": 1}, "b": {"x": 1}}, iter(docs)))


def test_iter_calc_by_query_defaults_for_empty_run():
    assert list(iter_calc_by_query([AP, AP], {"a": {"x": 1}}, iter(()))) == list(
        iter_calc([AP], {"a": {"x": 1}}, [])
    )



def test_iter_calc_by_query_preserves_explicit_empty_queries():
    qrels = {"q1": {"a": 1}, "q2": {"b": 1, "c": 1}, "q3": {"d": 1}}
    run = {"q1": {"a": 1.0}, "q2": {}}
    measures = [NumQ, NumRel, AP]
    observed = {
        (m.query_id, m.measure): m.value for m in iter_calc_by_query(measures, qrels, run)
    }
    expected = {(m.query_id, m.measure): m.value for m in iter_calc(measures, qrels, run)}
    assert observed == expected
    assert observed["q2", NumQ] == 1
    assert observed["q2", NumRel] == 2
    assert observed["q3", NumQ] == 0
