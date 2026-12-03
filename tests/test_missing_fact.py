"""The committed 'unknown when the fact is missing' cases stay fair: the deleted fact is
gone from the edited note, and each case judges one real rule."""
from collections import Counter

from trialsieve.missing_fact import CASES, case_trial_and_rule, content_words, delete_sentence, is_fragment, load_cases
from trialsieve.quotes import quote_in_note


def test_committed_cases_hold_no_trace_of_the_deleted_fact():
    cases = load_cases(CASES)
    assert len(cases) == 20 and len({c["case_id"] for c in cases}) == 20
    assert Counter(c["rule"]["kind"] for c in cases) == {"inclusion": 10, "exclusion": 10}
    for c in cases:
        quote, edited = c["original_verdict"]["quote"], c["edited_note"]
        assert not quote_in_note(quote, edited), c["case_id"]
        assert c["deleted_sentence"] not in edited, c["case_id"]
        assert not content_words(quote) & content_words(edited), c["case_id"]
        trial, rule = case_trial_and_rule(c)
        assert not is_fragment(rule) and (trial.inclusion_text or trial.criteria_text), c["case_id"]


def test_delete_sentence_keeps_the_first_sentence_and_one_sentence_quotes():
    note = "A 60-year-old man with COPD. He had a stroke in 2019. He smokes."
    assert delete_sentence(note, "stroke in 2019") == ("A 60-year-old man with COPD. He smokes.", "He had a stroke in 2019.")
    assert delete_sentence(note, "60-year-old man") is None  # the first sentence gives age and sex
    assert delete_sentence(note, "2019. He smokes") is None  # a quote across two sentences
