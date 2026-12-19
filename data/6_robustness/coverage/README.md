# Coverage runs (Nov 2026 snapshot), run 7 Dec 2026

Each framework was cloned at the same commit as repos/ and its test suite run offline
(no API keys, no Docker services) with pytest-cov. Tests that need keys or services are skipped or fail,
so coverage is a lower bound.

| Framework | Commit | Result |
|---|---|---|
| openai/openai-agents-python | 6afdd47b4fab14d61e0e6f7c002e6ec9b36fcd71 | 12,867 passed, 33 skipped |
| langchain-ai/langgraph (libs/langgraph) | 3e3dbd42c5329dd404669ccd923c005c814bee3a | 3,047 passed, 43 skipped |
| huggingface/smolagents | 474bb3314bb6b6e18d8a743f5f6582c06dd3b6e2 | 907 passed, 65 failed, 74 skipped, 1 collection error (no torch/transformers) |
| agno-agi/agno (libs/agno, tests/unit) | 5043747707327cbe90c64747c902c0e50942cf5f | 27,616 passed, 101 failed, 491 skipped, 3 errors |
| pydantic/pydantic-ai | df73c99793e20e04fb7d8cbc980397614ce2f297 | 53,557 passed, 92 failed, 2,213 skipped, 49 xfailed, 701 errors (durable_exec needs Temporal, realtime/harness need live services) |

agno's Postgres/MySQL/Mongo/Firestore adapters need live database servers, so their coverage is very low offline (12-27%).

Commands:
- openai-agents-python: `uv sync --all-extras --all-packages --group dev` then
  `uv run --with pytest-cov --with pytest-xdist pytest -q -n 8 --cov=src/agents --cov-report=json:<out>`
- langgraph (in libs/langgraph): `uv sync --frozen` then
  `NO_DOCKER=true uv run --with pytest-cov --with pytest-xdist --with pytest-timeout pytest tests -q -n 8 --timeout 300 --cov=langgraph --cov-report=json:<out>`
- smolagents: Python 3.12 venv, `pip install -e ".[openai,litellm,mcp,toolkit,docker,e2b,bedrock]" pytest pytest-datadir pytest-timeout pytest-cov pytest-xdist ipython pandas python-dotenv rank-bm25 Wikipedia-API` then
  `pytest tests -q --continue-on-collection-errors --timeout 120 -n 8 --cov=src/smolagents --cov-report=json:<out>`

- agno (in libs/agno, uv venv with dev extras) and pydantic-ai (`uv sync`, plus pytest-cov/xdist/timeout): run in chunks with
  `bash scripts/6_weighted_gap/run_coverage_chunks.sh agno <agno>/libs/agno tests/unit agno` and
  `bash scripts/6_weighted_gap/run_coverage_chunks.sh pydantic <pydantic-ai> tests pydantic_ai_slim/pydantic_ai`
  (one pytest run per top-level test folder/file, then `coverage combine`; the 7 Dec container restarted mid-run).

Then: `python scripts/6_weighted_gap/coverage.py` -> data/6_weighted_gap/coverage_by_file.csv, coverage_by_component.csv
(the earlier 3-framework versions are kept as *_3fw.csv), and
`python scripts/6_weighted_gap/coverage_join.py` -> data/6_weighted_gap/weighted_gap_coverage.csv.
