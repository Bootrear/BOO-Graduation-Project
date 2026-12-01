"""Query the independent STEP2 route; JSON + Chinese/English evidence report."""

from __future__ import annotations

import argparse
from dataclasses import asdict, replace
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

from cyber_qa.generation.crosslingual import GenerationConfig
from cyber_qa.pipeline.crosslingual import load_pipeline, summarize_answers
from cyber_qa.retrieval.crosslingual import sha256_file
from cyber_qa.selection.crosslingual_mmr import CrosslingualMMRConfig


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                               allow_nan=False) + "\n", encoding="utf-8")


def read_questions(args) -> list[dict]:
    if args.question is not None:
        records = [{"question_id": "cli-1", "question": args.question}]
    else:
        records = [json.loads(line) for line in args.questions.read_text(encoding="utf-8").splitlines()
                   if line.strip()]
    if args.limit is not None:
        records = records[:args.limit]
    if not records or any(not isinstance(r.get("question"), str) or not r["question"].strip() for r in records):
        raise ValueError("all queries must contain nonempty question text")
    ids = [r["question_id"] for r in records]
    if len(set(ids)) != len(ids):
        raise ValueError("question IDs must be unique")
    # Only these two fields enter QA; gold labels and offline translation metadata do not.
    return [{"question_id": r["question_id"], "question": r["question"]} for r in records]


def markdown_report(rows: list[dict], summary: dict) -> str:
    def cell(text):
        return str(text).replace("|", "\\|").replace("\n", "<br>")

    lines = ["# STEP2 中文回答与英文原文", "", "探索性运行；引用弱检查不等同语义支持；未独立人工复核。", "",
             "```json", json.dumps(summary, ensure_ascii=False, indent=2), "```", ""]
    for row in rows:
        lines += [f"## {row['question_id']}", "", row["question"], "", f"状态：`{row['status']}`", "",
                  "| 中文模型原始回答 | 英文证据与来源（按 MMR 顺序） |", "| --- | --- |"]
        evidence = "<br><br>".join(f"[{e['n']}] {cell(e['cwe_id'])}: {cell(e['text'])}<br>"
                   f"{cell(e['source_url'])}<br>{cell(e['source_locator'])}<br>{e['passage_id']}"
                   for e in row["evidence"])
        lines += [f"| {cell(row['answer_text'])} | {evidence} |", "",
                  "逐句校验详见 `per_question.jsonl`；原始回答未修写。", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    queries = parser.add_mutually_exclusive_group(required=True)
    queries.add_argument("--question")
    queries.add_argument("--questions", type=Path, help="JSONL question_id/question; no labels enter QA")
    parser.add_argument("--limit", type=int, help="take the first N records, without selecting by result")
    parser.add_argument("--language", choices=("zh", "en"), default="zh")
    parser.add_argument("--index", type=Path, default=Path("data/processed/crosslingual-index-v2-final"))
    parser.add_argument("--snapshot", type=Path, default=Path("data/processed/cwe-v1"))
    parser.add_argument("--model-root", type=Path, default=Path("models/crosslingual"))
    parser.add_argument("--model-config", type=Path, default=Path("configs/crosslingual-models.v2.json"))
    parser.add_argument("--selection-config", type=Path, default=Path("configs/crosslingual-rag.v2.json"))
    parser.add_argument("--generation-config", type=Path, default=Path("configs/crosslingual-generation.v2.json"))
    parser.add_argument("--n", type=int)
    parser.add_argument("--lam", type=float)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--output", required=True, type=Path, help="new output directory; never overwrites")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be >= 1")
    config = CrosslingualMMRConfig(**json.loads(args.selection_config.read_text(encoding="utf-8")))
    if args.n is not None:
        config = replace(config, candidate_count=args.n)
    if args.lam is not None:
        config = replace(config, lambda_weight=args.lam)
    generation_config = GenerationConfig(**json.loads(args.generation_config.read_text(encoding="utf-8")))
    records = read_questions(args)
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = {"schema_version": "crosslingual-run-v2", "status": "running",
        "started_at": datetime.now(timezone.utc).isoformat(), "question_count": len(records),
        "question_ids": [r["question_id"] for r in records], "question_language": args.language,
        "dataset_sha256": sha256_file(args.questions) if args.questions else None,
        "selection_config": asdict(config), "generation_config": asdict(generation_config),
        "git_head_at_run": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "source_sha256": {str(p): sha256_file(p) for folder in (Path("src/cyber_qa"), Path("scripts"))
                          for p in sorted(folder.rglob("*.py"))},
        "online_route": ["original_question", "qwen_embedding", "cosine", "shared_mmr", "qwen_generation", "citation_validation"],
        "exploratory_only": True, "independent_human_review": "not_performed",
        "device": args.device}
    write_json(args.output / "manifest.json", manifest)
    rows = []
    try:
        pipeline, initialization = load_pipeline(index=args.index, snapshot=args.snapshot,
            model_root=args.model_root, model_config=args.model_config, config=config,
            generation_config=generation_config, device=args.device)
        manifest["initialization_timings"] = initialization
        manifest["model_provenance"] = {"embedding": pipeline.retriever.provenance,
                                        "generation": pipeline.generator.provenance}
        import torch
        import transformers
        import numpy
        manifest["software"] = {"python": sys.version, "torch": torch.__version__,
                                "transformers": transformers.__version__, "numpy": numpy.__version__}
        manifest["device_name"] = torch.cuda.get_device_name(0) if args.device == "cuda" else "cpu"
        write_json(args.output / "manifest.json", manifest)
        with (args.output / "per_question.jsonl").open("x", encoding="utf-8") as stream:
            for record in records:
                row = pipeline.query(record["question"], language=args.language)
                row["question_id"] = record["question_id"]
                rows.append(row)
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
                stream.flush()
                print(f"{row['question_id']}: {row['status']}", flush=True)
        summary = summarize_answers(rows)
        manifest["status"] = "completed" if summary["all_queries_pass"] else "completed_with_failures"
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["failure_reason"] = {"type": type(exc).__name__, "message": str(exc)}
        summary = summarize_answers(rows)
    manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
    write_json(args.output / "summary.json", summary)
    write_json(args.output / "manifest.json", manifest)
    (args.output / "answers.md").write_text(markdown_report(rows, summary), encoding="utf-8")
    print(json.dumps({"output": str(args.output), "status": manifest["status"],
                      "summary": summary, "failure_reason": manifest.get("failure_reason")}, ensure_ascii=False))
    return 0 if manifest["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
