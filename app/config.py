import os
from dotenv import load_dotenv

load_dotenv()

# ==========================
# Base Project Folder
# ==========================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ==========================
# Gemini
# ==========================

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

MODEL_NAME = "gemini-3.6-flash"

TEMPERATURE = 0

# ==========================
# Project Paths
# ==========================

PAPERS_PATH = os.path.join(BASE_DIR, "data", "papers")

UPLOAD_FOLDER = os.path.join(BASE_DIR, "data", "uploaded_pdfs")

VECTOR_DB_PATH = os.path.join(BASE_DIR, "data", "vector_db")

print(PAPERS_PATH)