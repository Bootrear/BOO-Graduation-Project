"""Synthetic resource/model spies; real inference is recorded separately."""

from dataclasses import asdict
import hashlib
import json
from types import SimpleNamespace

import pytest

from cyber_qa.generation.crosslingual import (
    GenerationConfig, LocalQwenGenerator, MODEL_SPECS, SYSTEM_PROMPT,
    build_messages, check_loading_info, load_model_specs, verify_local_snapshot,
)


def local_fixture(tmp_path):
    spec = MODEL_SPECS["generation"]
    folder = tmp_path / spec["model_id"].replace("/", "--") / spec["revision"]
    folder.mkdir(parents=True)
    git_files = []
    for name in ("config.json", "tokenizer.json", "tokenizer_config.json", "generation_config.json", "model.safetensors.index.json"):
        data = b"{}"
        (folder / name).write_bytes(data)
        git_files.append({"path": name, "size": 2,
                          "blob_sha1": hashlib.sha1(b"blob 2\0" + data).hexdigest()})
    data = b"synthetic-weight"
    (folder / "model.safetensors").write_bytes(data)
    metadata = {**spec, "git_files": git_files, "lfs_files": [{"path": "model.safetensors",
        "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}]}
    return folder, metadata


def test_runtime_files_bind_to_upstream_lfs_and_git_not_local_receipt(tmp_path):
    folder, meta = local_fixture(tmp_path)
    receipt = verify_local_snapshot("generation", tmp_path, metadata=meta)
    assert len(receipt["verified_files"]) == 6
    (folder / "config.json").write_text("[]")
    with pytest.raises(ValueError, match="Git blob mismatch"):
        verify_local_snapshot("generation", tmp_path, metadata=meta)


def test_missing_bad_weights_and_wrong_revision_fail(tmp_path):
    folder, meta = local_fixture(tmp_path)
    with pytest.raises(ValueError, match="identity or revision"):
        verify_local_snapshot("generation", tmp_path, metadata={**meta, "revision": "a" * 40})
    (folder / "model.safetensors").write_text("bad")
    with pytest.raises(ValueError, match="LFS size/SHA-256"):
        verify_local_snapshot("generation", tmp_path, metadata=meta)
    (folder / "model.safetensors").unlink()
    with pytest.raises(ValueError, match="missing model runtime"):
        verify_local_snapshot("generation", tmp_path, metadata=meta)


def test_config_prompt_and_loading_contract(tmp_path):
    with pytest.raises(ValueError, match="fixed"):
        GenerationConfig(max_tokens=256)
    path = tmp_path / "models.json"
    path.write_text(json.dumps({"version": "crosslingual-rag-v2", "models": MODEL_SPECS}))
    assert load_model_specs(path) == MODEL_SPECS
    path.write_text(json.dumps({"version": "crosslingual-rag-v2", "models": {}}))
    with pytest.raises(ValueError, match="fixed"):
        load_model_specs(path)
    for text in ("只使用给定的英文证据", "简体中文", "每个句子", "[n]", "现有资料无法确认", "英文原文", "一行一个完整句子"):
        assert text in SYSTEM_PROMPT
    evidence = [{"n": 1, "cwe_id": "CWE-89", "title": "SQL", "text": "ONLY SELECTED"}]
    messages = build_messages("中文原问", evidence)
    assert "中文原问" in messages[1]["content"] and "ONLY SELECTED" in messages[1]["content"]
    with pytest.raises(ValueError, match="required"):
        build_messages("中文原问", [])
    check_loading_info({"missing_keys": []})
    with pytest.raises(ValueError, match="exactly"):
        check_loading_info({"unexpected_keys": ["wrong"]})


def test_generator_records_exact_greedy_request_hash_raw_output_and_no_truncation():
    import torch
    from transformers import BatchEncoding

    class Tokenizer:
        pad_token_id = 0
        eos_token_id = 2
        length = 3
        def apply_chat_template(self, messages, **kwargs):
            return "rendered exact prompt"
        def __call__(self, prompt, **kwargs):
            assert kwargs["truncation"] is False
            return BatchEncoding({"input_ids": torch.ones((1, self.length), dtype=torch.long)})
        def decode(self, tokens, **kwargs):
            return "SQL 原始回答 [1]。"

    seen = {}
    class Model:
        name_or_path = "synthetic-test-double"
        generation_config = SimpleNamespace(eos_token_id=[2])
        def generate(self, **kwargs):
            seen.update(kwargs)
            return torch.tensor([[1, 1, 1, 9, 2]])

    client = object.__new__(LocalQwenGenerator)
    client.config, client.device, client.model, client.tokenizer = GenerationConfig(), "cpu", Model(), Tokenizer()
    client.provenance = {**MODEL_SPECS["generation"], "verification": "unit_test_only"}
    answer = client.generate("问题", [{"n": 1, "cwe_id": "CWE-1", "title": "title", "text": "SQL"}])
    assert seen["do_sample"] is False and seen["temperature"] == 0 and seen["top_p"] == 1
    assert seen["max_new_tokens"] == 512 and seen["repetition_penalty"] == 1
    assert answer["output_tokens"] == 2 and answer["input_tokens"] == 3 and answer["finish_reason"] == "eos"
    assert answer["server_model_id"] is None
    assert answer["answer_text"] == answer["raw_response"]["text"]
    assert answer["prompt_sha256"] == hashlib.sha256(b"rendered exact prompt").hexdigest()
    assert answer["parameters"] == asdict(GenerationConfig())
    client.tokenizer.length = 7681
    with pytest.raises(ValueError, match="no truncation"):
        client.generate("问题", [{"n": 1, "cwe_id": "CWE-1", "title": "title", "text": "SQL"}])
