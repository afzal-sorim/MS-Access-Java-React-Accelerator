import os
import tempfile

# Keep test runs from writing fake jobs / LLM calls into the real storage/metrics.
os.environ.setdefault("A2J_METRICS_DIR", tempfile.mkdtemp(prefix="a2j-metrics-"))
