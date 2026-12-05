"""Application settings and environment variable validation."""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = "subq-savant-1.4"
BASE_URL = "https://api.subq.ai/v1"
MAX_REVISIONS = 2  # Reviewer kitni baar dobara likhwa sakta hai
OUTPUT_FILE = "blog_output.md"
CHECKPOINT_DB = "checkpoints.db"
TEMPERATURE = 1
TIMEOUT = 90

SUBQ_API_KEY = os.getenv("SUBQ_API_KEY")
if not SUBQ_API_KEY:
    print("Error: SUBQ_API_KEY .env file mein nahi mili.")
    sys.exit(1)

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
if not TAVILY_API_KEY:
    print("Error: TAVILY_API_KEY .env file mein nahi mili.")
    sys.exit(1)
