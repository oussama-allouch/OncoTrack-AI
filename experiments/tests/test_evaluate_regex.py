from experiments.scripts.evaluate_regex import Score, align_mentions


def mention(page, start, end):
    return {"source_evidence": {"mention": {"page": page, "start": start, "end": end}}}


def test_aligns_only_unique_overlaps_within_each_page():
    gold = [mention(1, 10, 20), mention(1, 30, 40), mention(2, 10, 20)]
    predictions = [mention(2, 9, 15), mention(1, 15, 35), mention(1, 40, 50)]
    assert align_mentions(predictions, gold) == [(0, 2)]


def test_wrong_value_counts_as_false_positive_and_false_negative():
    score = Score()
    score.compare(12, 12)
    score.compare(15, 20)
    score.compare(None, 24)
    score.compare(62, None)
    score.compare("unknown", None)
    assert score.report() == {
        "tp": 1,
        "fp": 2,
        "fn": 2,
        "precision": 0.333333,
        "recall": 0.333333,
        "f1": 0.333333,
    }
