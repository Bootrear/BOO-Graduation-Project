"""Dependency-injected unit checks, never real inference acceptance."""

from dataclasses import replace
import json
from types import SimpleNamespace

import pytest

from cyber_qa.data.contracts import text_sha256
from cyber_qa.generation.crosslingual import MODEL_SPECS
from cyber_qa.pipeline.crosslingual import CrosslingualQAPipeline, summarize_answers
from cyber_qa.selection.crosslingual_mmr import CrosslingualMMRConfig
from test_mmr import candidate


class Retriever:
    provenance = {"test_double": True}
    candidates = [candidate("A", -999, (1, 0), 1), candidate("B", 999, (.5, .5), 2)]
    def retrieve(self, question, n):
        self.question = question
        return self.candidates[:n], {"stage": "query_encode_and_cosine_retrieval", "original_question": question,
                                     "question_sha256": text_sha256(question)}


class Generator:
    provenance = {"test_double": True}
    answer = "Text 原始回答 [1]。"
    calls = 0
    def generate(self, question, evidence):
        self.calls += 1
        self.question, self.evidence = question, evidence
        return {"response_id": "synthetic", "answer_text": self.answer,
            "response_model_id": MODEL_SPECS["generation"]["model_id"],
            "response_model_revision": MODEL_SPECS["generation"]["revision"],
            "prompt_sha256": "a" * 64, "finish_reason": "eos"}


def pipeline(**kwargs):
    return CrosslingualQAPipeline(Retriever(), Generator(), config=CrosslingualMMRConfig(**kwargs))


def test_original_question_only_selected_evidence_and_no_reader_output_fields():
    p = pipeline(max_passages=1)
    row = p.query("中文原问（保留 SQL）")
    assert row["status"] == "ok" and row["question"] == p.retriever.question == p.generator.question
    assert len(p.generator.evidence) == 1
    assert row["selected_order"] == [p.retriever.candidates[0].passage_id]
    assert row["evidence"][0]["n"] == 1
    assert all("reader" not in key for c in row["candidates"] for key in c)
    assert row["mmr_steps"][0]["relevance_raw"] == p.retriever.candidates[0].retrieval_score
    assert row["mmr_steps"][0]["relevance_normalized"] == 1
    assert row["trace"][1]["relevance_normalizations"] == 1
    assert row["answer_text"] == p.generator.answer


@pytest.mark.parametrize("text,expected", [("无引用的陈述。", "citation_validation_failed"),
    ("Text [99]。", "citation_validation_failed"), ("无词面支持 [1]。", "citation_validation_failed"),
    ("Text only [1].", "generation_contract_failed")])
def test_validation_failures_are_not_accepted_or_repaired(text, expected):
    p = pipeline()
    p.generator.answer = text
    row = p.query("原问")
    assert row["status"] == expected and row["answer_text"] == text
    assert row["generation"]["answer_text"] == text and row["failure_reason"]


@pytest.mark.parametrize("empty,k,reason", [(True, 5, "no_candidates"), (False, 0, "no_selected_evidence")])
def test_empty_pool_and_k_zero_do_not_generate(empty, k, reason):
    p = pipeline(max_passages=k)
    if empty:
        p.retriever.candidates = []
    row = p.query("原问")
    assert row["status"] == "insufficient_information" and row["failure_reason"]["code"] == reason
    assert p.generator.calls == 0 and row["generation"] is None


def test_shortfall_not_sufficiency_and_bad_vectors_fail_before_generation():
    p = pipeline()
    row = p.query("原问")
    assert row["candidate_shortfall"] and row["evidence_sufficiency"] == "not_assessed"
    p = pipeline()
    p.retriever.candidates = [replace(p.retriever.candidates[0], vector=(0, 0))]
    row = p.query("原问")
    assert row["status"] == "failed" and row["failure_reason"]["stage"] == "selection"
    assert p.generator.calls == 0


def test_model_response_identity_and_truncation_fail_with_raw_response_kept():
    p = pipeline()
    generate = p.generator.generate
    p.generator.generate = lambda *args: {**generate(*args), "response_model_id": "wrong-model"}
    row = p.query("原问")
    assert row["status"] == "failed" and "identity" in row["failure_reason"]["message"]
    assert row["generation"]["response_model_id"] == "wrong-model"
    p = pipeline()
    generate = p.generator.generate
    p.generator.generate = lambda *args: {**generate(*args), "finish_reason": "length"}
    row = p.query("原问")
    assert row["status"] == "generation_incomplete" and row["citation_validation"]["valid"]


def test_summary_does_not_drop_failed_queries_or_make_up_undefined_rates():
    p = pipeline()
    good = p.query("原问")
    p.generator.answer = "没有引文。"
    bad = p.query("原问")
    p.retriever.candidates = []
    failed = p.query("原问")
    summary = summarize_answers([good, bad, failed])
    assert summary["questions"] == 3 and summary["generated_count"] == 2 and summary["ok_count"] == 1
    assert not summary["all_queries_pass"] and summary["uncited_claim_rate"] == .5
    assert summarize_answers([])["valid_citation_rate"] is None


def test_online_module_has_no_offline_translation_or_llm_selection_imports():
    import ast
    from pathlib import Path
    modules = [Path("src/cyber_qa/pipeline/crosslingual.py"), Path("src/cyber_qa/generation/crosslingual.py"),
               Path("scripts/query_crosslingual.py")]
    for path in modules:
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert "chinese_probe" not in (node.module or "")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in {"translate_question", "translate", "reader_topk"}


def test_cli_failure_is_saved_and_refuses_overwrite(tmp_path, monkeypatch):
    from scripts import query_crosslingual as cli
    def fail(**kwargs):
        raise RuntimeError("synthetic init failure")
    monkeypatch.setattr(cli, "load_pipeline", fail)
    output = tmp_path / "run"
    monkeypatch.setattr("sys.argv", ["query_crosslingual.py", "--question", "原问", "--output", str(output)])
    assert cli.main() == 1
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["status"] == "failed" and "synthetic" in manifest["failure_reason"]["message"]
    with pytest.raises(FileExistsError):
        cli.main()


def test_cli_never_passes_gold_labels_to_the_query():
    from scripts.query_crosslingual import read_questions
    args = SimpleNamespace(question="原问", questions=None, limit=None)
    assert read_questions(args) == [{"question_id": "cli-1", "question": "原问"}]
