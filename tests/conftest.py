import json

import pytest

NOTE = "A 58-year-old woman with metastatic breast cancer. ECOG 1. No prior chemotherapy."
CRITERIA = "Inclusion Criteria:\n\n* Metastatic breast cancer\n\nExclusion Criteria:\n\n* Prior chemotherapy"


@pytest.fixture
def make_split():
    """A two-patient folder shaped like data/trec_<year>, plus a ranking file (made-up IDs and trials).

    The default IDs start with trec-2022 so the held-out guard applies to them; they
    are not TREC 2022 patients.
    """

    def build(root, prefix="trec-2022", with_qrels=True):
        patients = {f"{prefix}901": NOTE, f"{prefix}902": "A 40-year-old man with lung cancer."}
        ncts = ["NCT00000011", "NCT00000012", "NCT00000013"]
        (root / "qrels").mkdir(parents=True)
        (root / "trialgpt2").mkdir()
        (root / "queries.jsonl").write_text("".join(json.dumps({"_id": p, "text": t}) + "\n"
                                                    for p, t in patients.items()))
        if with_qrels:
            (root / "qrels" / "test.tsv").write_text("query-id\tcorpus-id\tscore\n" + "".join(
                f"{p}\t{n}\t{i % 3}\n" for p in patients for i, n in enumerate(ncts)))
        (root / "retrieved_trials.json").write_text("[]")
        (root / "trialgpt2" / "cases.jsonl").write_text("".join(
            json.dumps({"patient_id": p, "candidate_trial_ids": ncts}) + "\n" for p in patients))
        (root / "trialgpt2" / "trials.jsonl").write_text("".join(json.dumps({
            "nctid": n, "title": f"Trial {n}", "condition": ["Breast cancer"], "brief_summary": "",
            "raw_criteria": CRITERIA, "minimum_age": "18 Years", "maximum_age": "", "sex": "ALL"}) + "\n"
            for n in ncts))
        (root / "rank.csv").write_text("patient_id,trial_id,rank,score\n" + "".join(
            f"{p},{n},{i + 1},0.5\n" for p in patients for i, n in enumerate(ncts)))
        return root

    return build
