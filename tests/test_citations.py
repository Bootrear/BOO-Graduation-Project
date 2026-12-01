"""Synthetic strings validate rules only, not semantic answer quality."""

import pytest

from cyber_qa.answering.citations import lexical_tokens, split_sentences, validate_citations


def evidence():
    return [{"n": 1, "passage_id": "p1", "text": "SQL injection may bypass authentication."},
            {"n": 2, "passage_id": "p2", "text": "A buffer overflow may affect integrity."}]


def test_sentence_boundaries_keep_post_punctuation_citations_and_decimals():
    assert split_sentences("SQL 注入。[1][2]Buffer overflow！[2]\nQwen2.5 输入 [1]. 下一句？") == [
        "SQL 注入。[1][2]", "Buffer overflow！[2]", "Qwen2.5 输入 [1].", "下一句？"]
    assert split_sentences("SQL [1]。Buffer [2]！末句") == ["SQL [1]。", "Buffer [2]！", "末句"]


def test_ascii_cwe_cjk_tokens_and_stop_words_are_deterministic():
    tokens = lexical_tokens("The CWE-89 SQL 身份验证与授权 [89]")
    assert {"cwe-89", "sql", "身份", "份验", "验证", "授权"} <= tokens
    assert "the" not in tokens and "89" not in tokens
    assert lexical_tokens("the and for this [1]") == set()


def test_valid_rates_counts_and_repeat_occurrences():
    v = validate_citations("SQL injection 能绕过 authentication [1][1]。buffer overflow [2]。", evidence())
    assert v["valid"] and v["sentence_count"] == 2
    assert v["citation_count"] == 3 and v["valid_citation_count"] == 3
    assert v["valid_citation_rate"] == v["weak_support_rate"] == 1
    assert v["uncited_claim_rate"] == 0
    assert v["semantic_support"] == "not_assessed"


@pytest.mark.parametrize("number", [0, -1, 3, 999])
def test_out_of_range_numbers_fail(number):
    v = validate_citations(f"SQL [1][{number}]。", evidence())
    assert not v["valid"] and not v["all_citations_in_range"]
    assert v["valid_citation_rate"] == .5
    assert "citation_out_of_range" in v["sentences"][0]["validation_errors"]


def test_uncited_and_cjk_to_english_no_overlap_are_reported_without_rewriting():
    answer = "没有引文。身份验证 [1]。"
    v = validate_citations(answer, evidence())
    assert not v["valid"] and v["uncited_claim_rate"] == .5
    assert v["weak_support_rate"] == 0
    assert [r["sentence_text"] for r in v["sentences"]] == ["没有引文。", "身份验证 [1]。"]
    assert v["answer_modified"] is False


def test_metadata_and_stopwords_do_not_manufacture_support():
    ev = [{"n": 1, "passage_id": "p", "cwe_id": "CWE-89", "title": "SQL", "text": "The and this."}]
    assert not validate_citations("SQL CWE-89 [1]。", ev)["valid"]


def test_empty_no_citations_and_malformed_have_explicit_results():
    empty = validate_citations(" \n", [])
    assert not empty["valid"] and empty["sentence_count"] == 0
    assert empty["valid_citation_rate"] is None and empty["weak_support_rate"] is None
    assert empty["uncited_claim_rate"] is None and len(empty["undefined_rate_reasons"]) == 3
    missing = validate_citations("SQL [a]。", evidence())
    assert not missing["valid"] and missing["uncited_claim_rate"] == 1
    assert "malformed_citation" in missing["sentences"][0]["validation_errors"]
    with pytest.raises(ValueError, match="consecutive"):
        validate_citations("SQL [2]", [evidence()[1]])


def test_multi_citation_union_is_weak_only_and_per_citation_is_visible():
    v = validate_citations("SQL [1][2]。", evidence())
    assert v["valid"]
    assert v["sentences"][0]["lexical_overlap_by_citation"] == {"1": ["sql"], "2": []}
