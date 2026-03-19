import os

# Base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database configuration
DB_PATH = os.path.join(BASE_DIR, "quiz_generator.db")

# Model configurations
SUMMARIZATION_MODEL = "t5-small"
QUESTION_GENERATION_MODEL = "valhalla/t5-base-qg-hl"

# Extraction settings
MAX_TEXT_LENGTH = 10000  # Example limit for processing

# API keys (if any used later)
# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
HF_TOKEN = os.getenv("HF_TOKEN") # Optional: Set this to avoid HF Hub warnings
