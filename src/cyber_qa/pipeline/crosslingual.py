"""Independent STEP2 QA; original question -> Qwen cosine -> shared MMR -> Qwen."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import re
import time

from cyber_qa.answering.citations import rates_from_counts, validate_citations
from cyber_qa.data.candidates import ScoredPassage
from cyber_qa.data.contracts import Passage, text_sha256
from cyber_qa.generation.crosslingual import (
    GenerationConfig, LocalQwenGenerator, MODEL_SPECS, check_loading_info,
    load_model_specs, verify_local_snapshot,
)
from cyber_qa.retrieval.crosslingual import (
    INPUT_BUDGET, QUERY_INSTRUCTION, encode_texts, load_index, search, sha256_file,
)
from cyber_qa.selection.crosslingual_mmr import CrosslingualMMRConfig, prepare_crosslingual_pool
from cyber_qa.selection.mmr import select_mmr


class CrosslingualRetriever:
    def __init__(self, index: Path, snapshot: Path, provenance: dict, *, device: str):
        import torch
        from transformers import AutoModel, AutoTokenizer

        snapshot_manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
        self.manifest, self.vectors, self.ids, self.records = load_index(
            index, expected_snapshot_id=snapshot_manifest["snapshot_id"],
            expected_model_revision=MODEL_SPECS["embedding"]["revision"])
        expected = {"config_version": "crosslingual-rag-v2", **{
            "model_id": MODEL_SPECS["embedding"]["model_id"],
            "model_revision": MODEL_SPECS["embedding"]["revision"],
            "tokenizer_id": MODEL_SPECS["embedding"]["model_id"],
            "tokenizer_revision": MODEL_SPECS["embedding"]["revision"]},
            "corpus_sha256": sha256_file(snapshot / "passages.jsonl"),
            "embedding_dimension": 1024, "dtype": "float32", "normalized": False,
            "count": 5748, "input_budget": INPUT_BUDGET}
        if any(self.manifest.get(k) != v for k, v in expected.items()):
            raise ValueError("crosslingual index/model/tokenizer/corpus contract mismatch")
        self.positions = {pid: i for i, pid in enumerate(self.ids)}
        fields = Passage.__dataclass_fields__
        self.passages = [Passage(**{k: v for k, v in r.items() if k in fields}) for r in self.records]
        if any(p.snapshot_id != snapshot_manifest["snapshot_id"] for p in self.passages):
            raise ValueError("index passage snapshot mismatch")
        self.provenance = {**provenance, "index_manifest_sha256": sha256_file(index / "manifest.json"),
                           "vectors_sha256": self.manifest["vectors_sha256"],
                           "snapshot_id": self.manifest["snapshot_id"]}
        self.device = device
        folder = provenance["local_path"]
        self.tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True, trust_remote_code=False,
                                                        padding_side="left")
        self.model, info = AutoModel.from_pretrained(folder, local_files_only=True,
            trust_remote_code=False, output_loading_info=True,
            dtype=torch.bfloat16 if device == "cuda" else torch.float32)
        check_loading_info(info)
        if self.model.config.model_type != "qwen3":
            raise ValueError("unexpected embedding model architecture")
        self.model.to(device).eval()

    def retrieve(self, question: str, top_n: int) -> tuple[list[ScoredPassage], dict]:
        text = f"Instruct: {QUERY_INSTRUCTION}\nQuery:{question}"
        token_count = len(self.tokenizer(text, truncation=False)["input_ids"])
        if token_count > INPUT_BUDGET:
            raise ValueError(f"query exceeds {INPUT_BUDGET} tokens; no truncation")
        vectors, truncated = encode_texts(self.model, self.tokenizer, [text],
                                         device=self.device, batch_size=1)
        if any(truncated):
            raise ValueError("unexpected query truncation")
        hits = search(self.vectors, self.ids, vectors[0], top_n)
        candidates = []
        for hit in hits:
            i = self.positions[hit["passage_id"]]
            candidates.append(ScoredPassage(passage=self.passages[i],
                retrieval_rank=hit["retrieval_rank"], retrieval_score=hit["retrieval_score"],
                vector=tuple(float(v) for v in self.vectors[i]),
                # Explicit adapter placeholder only; no Reader is loaded or evaluated.
                reader_relevance_logit=hit["retrieval_score"]))
        return candidates, {"stage": "query_encode_and_cosine_retrieval", "original_question": question,
            "question_sha256": text_sha256(question), "embedding_input_sha256": text_sha256(text),
            "input_tokens": token_count, "truncated": False, "prefix": QUERY_INSTRUCTION,
            "model_id": MODEL_SPECS["embedding"]["model_id"],
            "model_revision": MODEL_SPECS["embedding"]["revision"],
            "candidate_count": len(hits)}


def candidate_record(candidate: ScoredPassage, *, selected_order: list[str]) -> dict:
    return {**candidate.passage.to_dict(), "retrieval_rank": candidate.retrieval_rank,
            "retrieval_score": candidate.retrieval_score,
            "relevance_normalized": candidate.reader_relevance_normalized,
            "embedding_reference": {"passage_id": candidate.passage_id, "space": "Qwen3-Embedding-0.6B"},
            "redundancy_scale": "pool_minmax", "selected": candidate.passage_id in selected_order,
            "selected_order": selected_order.index(candidate.passage_id) + 1
                              if candidate.passage_id in selected_order else None}


class CrosslingualQAPipeline:
    """Dependencies can be injected for unit tests; real CLI constructs verified locals."""
    def __init__(self, retriever, generator, *, config: CrosslingualMMRConfig):
        self.retriever, self.generator, self.config = retriever, generator, config

    def query(self, question: str, *, language: str = "zh") -> dict:
        start = time.perf_counter()
        result = {"schema_version": "crosslingual-answer-v2", "config_version": self.config.version,
            "status": "failed", "question": question, "question_language": language,
            "answer_type": "processing_failed", "answer_text": "", "citations": [], "evidence": [],
            "candidates": [], "selected_order": [], "mmr_steps": [], "generation": None,
            "citation_validation": None, "failure_reason": None, "timings": {}, "trace": [],
            "selection_config": asdict(self.config), "evidence_sufficiency": "not_assessed",
            "model_provenance": {"embedding": self.retriever.provenance,
                                 "generation": self.generator.provenance}}
        stage = "input"
        try:
            if not isinstance(question, str) or not question.strip() or language not in {"zh", "en"}:
                raise ValueError("nonempty original question and language zh/en required")
            stage, tick = "retrieval", time.perf_counter()
            candidates, trace = self.retriever.retrieve(question, self.config.candidate_count)
            result["timings"]["retrieval_seconds"] = time.perf_counter() - tick
            if trace.get("original_question") != question or trace.get("question_sha256") != text_sha256(question):
                raise ValueError("retrieval trace original question mismatch")
            result["trace"].append(trace)
            result["candidate_count"] = len(candidates)
            result["candidate_shortfall"] = len(candidates) < self.config.max_passages
            stage, tick = "selection", time.perf_counter()
            pool = prepare_crosslingual_pool(candidates, epsilon=self.config.epsilon)
            selected = select_mmr(pool, self.config)
            order = list(selected.selected_order)
            result["selected_order"] = order
            result["candidates"] = [candidate_record(c, selected_order=order) for c in pool.candidates]
            for step in selected.steps:
                log = asdict(step)
                log["relevance_raw"] = log.pop("reader_relevance_logit")
                log["relevance_normalized"] = log.pop("reader_relevance_normalized")
                log["relevance_source"] = "qwen_retrieval_cosine"
                result["mmr_steps"].append(log)
            result["evidence"] = [{"n": i, **candidate_record(c, selected_order=order)}
                                  for i, c in enumerate(selected.selected, start=1)]
            result["citations"] = [{"n": e["n"], "passage_id": e["passage_id"]}
                                    for e in result["evidence"]]
            result["timings"]["selection_seconds"] = time.perf_counter() - tick
            result["trace"].append({"stage": "shared_mmr", "selector": "cyber_qa.selection.mmr.select_mmr",
                                    "candidate_count": len(pool.candidates), "selected_order": order,
                                    "relevance_normalizations": 1, "similarity_scale": "pool_minmax"})
            if not selected.selected:
                result.update(status="insufficient_information", answer_type="evidence_insufficient",
                    answer_text="现有资料无法确认", failure_reason={"stage": stage,
                    "code": "no_candidates" if not candidates else "no_selected_evidence"})
                return result
            stage, tick = "generation", time.perf_counter()
            generation = self.generator.generate(question, result["evidence"])
            result["generation"] = generation
            result["answer_text"] = generation["answer_text"]
            result["timings"]["generation_seconds"] = time.perf_counter() - tick
            if (generation["response_model_id"] != MODEL_SPECS["generation"]["model_id"] or
                    generation["response_model_revision"] != MODEL_SPECS["generation"]["revision"]):
                raise ValueError("response model identity or revision mismatch")
            result["trace"].append({"stage": "chinese_generation", "response_id": generation["response_id"],
                                    "prompt_sha256": generation["prompt_sha256"]})
            stage, tick = "citation_validation", time.perf_counter()
            validation = validate_citations(result["answer_text"], result["evidence"])
            result["citation_validation"] = validation
            result["timings"]["citation_validation_seconds"] = time.perf_counter() - tick
            result["trace"].append({"stage": "deterministic_citation_validation",
                                    "validator_version": validation["validator_version"]})
            result["answer_type"] = "evidence_insufficient" if "现有资料无法确认" in result["answer_text"] else "generated"
            if not validation["valid"]:
                result.update(status="citation_validation_failed",
                              failure_reason={"stage": stage, "code": "citation_checks_failed"})
            elif not re.search(r"[\u3400-\u9fff]", result["answer_text"]):
                result.update(status="generation_contract_failed",
                    failure_reason={"stage": "generation", "code": "no_chinese_characters"})
            elif generation["finish_reason"] != "eos":
                result.update(status="generation_incomplete",
                    failure_reason={"stage": "generation", "code": "output_token_limit"})
            else:
                result["status"] = "ok"
        except Exception as exc:
            result.update(status="failed", failure_reason={"stage": stage, "code": type(exc).__name__,
                                                           "message": str(exc)})
        finally:
            result["timings"]["query_total_seconds"] = time.perf_counter() - start
        return result


def load_pipeline(*, index: Path, snapshot: Path, model_root: Path, model_config: Path,
                  config: CrosslingualMMRConfig, generation_config: GenerationConfig, device: str
                  ) -> tuple[CrosslingualQAPipeline, dict]:
    import torch

    load_model_specs(model_config)
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but unavailable")
    torch.set_num_threads(4)
    tick = time.perf_counter()
    resources = {role: verify_local_snapshot(role, model_root) for role in ("embedding", "generation")}
    timings = {"resource_verification_seconds": time.perf_counter() - tick}
    tick = time.perf_counter()
    retriever = CrosslingualRetriever(index, snapshot, resources["embedding"], device=device)
    timings["embedding_and_index_load_seconds"] = time.perf_counter() - tick
    tick = time.perf_counter()
    generator = LocalQwenGenerator(resources["generation"], device=device, config=generation_config)
    timings["generation_model_load_seconds"] = time.perf_counter() - tick
    return CrosslingualQAPipeline(retriever, generator, config=config), timings


def summarize_answers(rows: list[dict]) -> dict:
    counts = dict.fromkeys(("sentence_count", "citation_count", "valid_citation_count",
                           "uncited_sentence_count", "cited_sentence_count",
                           "weak_supported_sentence_count"), 0)
    for row in rows:
        validation = row.get("citation_validation")
        if validation:
            for name in counts:
                counts[name] += validation[name]
    return {"questions": len(rows), "generated_count": sum(r.get("generation") is not None for r in rows),
            "validated_count": sum(r.get("citation_validation") is not None for r in rows),
            "ok_count": sum(r["status"] == "ok" for r in rows),
            "status_counts": {status: sum(r["status"] == status for r in rows)
                              for status in sorted({r["status"] for r in rows})},
            **counts, **rates_from_counts(counts),
            "aggregation": "micro over all generated sentences; query failures counted separately",
            "all_queries_pass": bool(rows) and all(r["status"] == "ok" for r in rows),
            "semantic_support": "not_assessed", "independent_human_review": "not_performed",
            "exploratory_only": True}
