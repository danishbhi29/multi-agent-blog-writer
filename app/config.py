"""Application settings and environment variable validation."""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = "subq-savant-1.4"
BASE_URL = "https://api.subq.ai/v1"
MAX_REVISIONS = 1  # Reviewer kitni baar dobara likhwa sakta hai
OUTPUT_FILE = "blog_output.md"
CHECKPOINT_DB = "checkpoints.db"
TEMPERATURE = 1
TIMEOUT = 150
MAX_RETRIES = 1
TAVILY_MAX_RESULTS = 3
TAVILY_SEARCH_DEPTH = "basic"
RESEARCHER_RECURSION_LIMIT = 10
MERGER_NOTE_MAX_CHARS = 6000
PAGE_TITLE = "Multi-Agent Blog Writer"
REVIEWER_NODE = "reviewer"
HUMAN_REVIEW_NODE = "human_review"
DOWNLOAD_FILE_NAME = "blog.md"
TIMING_LOG_FILE = "timing.log"
SLOW_LLM_THRESHOLD_S = 20.0

SUBQ_API_KEY = os.getenv("SUBQ_API_KEY")
if not SUBQ_API_KEY:
    print("Error: SUBQ_API_KEY .env file mein nahi mili.")
    sys.exit(1)

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
if not TAVILY_API_KEY:
    print("Error: TAVILY_API_KEY .env file mein nahi mili.")
    sys.exit(1)
