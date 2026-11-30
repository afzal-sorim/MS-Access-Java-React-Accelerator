"""CLI: run the pipeline headless, without the API.

    python -m converter.app.pipeline <source.accdb> <out_dir> [--generators database,backend] [--no-validate]
"""
import argparse
import logging
import uuid
from pathlib import Path

from . import PipelineContext, build_default_pipeline


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m converter.app.pipeline")
    ap.add_argument("source", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--generators", default="database,backend,frontend")
    ap.add_argument("--no-validate", action="store_true")
    ap.add_argument("--ui-style", default="classic")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    pipeline = build_default_pipeline(
        [g for g in args.generators.split(",") if g], validate=not args.no_validate)
    args.out.mkdir(parents=True, exist_ok=True)
    ctx = PipelineContext(
        job_id=uuid.uuid4().hex[:8], work_dir=args.out, source_path=args.source,
        options={"ui_style": args.ui_style, "project_name": args.source.stem},
        on_progress=lambda s, p, m: print(f"[{p:5.1f}%] {s}: {m}"),
    )
    for r in pipeline.run(ctx):
        print(f"{r.name:15} {r.status:10} {r.seconds:6.2f}s {r.error or ''}")


if __name__ == "__main__":
    main()
