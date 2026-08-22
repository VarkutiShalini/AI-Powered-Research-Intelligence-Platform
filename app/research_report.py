import os
import sys
import fitz  # PyMuPDF — reads actual PDF text

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app.config import MODEL_NAME, UPLOAD_FOLDER, PAPERS_PATH
from langchain_google_genai import ChatGoogleGenerativeAI

llm = ChatGoogleGenerativeAI(
    model=MODEL_NAME,
    temperature=0
)


def extract_text(content):
    """Handle str or list-of-dicts (gemini-3.6-flash format)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(item.get("text", str(item)) if isinstance(item, dict) else str(item) for item in content)
    return str(content)



# -------------------------------------------------
# Extract full text from the actual PDF file
# -------------------------------------------------

def extract_pdf_text(filename: str, max_chars: int = 60000) -> str:
    """
    Locate the PDF on disk and extract its full text using PyMuPDF.
    Searches both UPLOAD_FOLDER and PAPERS_PATH.
    Returns up to max_chars of text.
    """
    # Try to find the file in known directories
    candidate_paths = [
        os.path.join(UPLOAD_FOLDER, filename),
        os.path.join(PAPERS_PATH, filename),
    ]

    file_path = None
    for path in candidate_paths:
        if os.path.isfile(path):
            file_path = path
            break

    if not file_path:
        return f"[ERROR: Could not find PDF file '{filename}' in upload or papers directory.]"

    try:
        doc = fitz.open(file_path)
        full_text = ""
        for page_num, page in enumerate(doc, start=1):
            page_text = page.get_text()
            if page_text.strip():
                full_text += f"\n--- Page {page_num} ---\n{page_text}"
        doc.close()

        if not full_text.strip():
            return "[ERROR: PDF exists but no text could be extracted. It may be a scanned/image-only PDF.]"

        # Truncate if extremely long (Gemini can handle large context)
        return full_text[:max_chars]

    except Exception as e:
        return f"[ERROR: Failed to read PDF — {str(e)}]"


# -------------------------------------------------
# Generate Report
# -------------------------------------------------

def generate_report(
    selected_pdf: str,
    report_type: str = "Project Report",
    max_papers: int = 20,
    citation_style: str = "APA",
    report_length: str = "Detailed",
    advanced_options: list = None
):
    if not advanced_options:
        advanced_options = []

    # DIRECTLY read the full PDF text — not from vector store
    paper_text = extract_pdf_text(selected_pdf)

    # Build optional module blocks — only included if user checked them
    optional_modules = ""

    if "Executive Summary" in advanced_options:
        optional_modules += """
## 📋 EXECUTIVE SUMMARY
Provide 3–5 concise bullet points capturing the essence of the paper.

---
"""

    if "Method Comparison" in advanced_options:
        optional_modules += """
## 🔬 METHOD COMPARISON
Produce a Markdown table with columns: Method | Performance | Advantage | Limitation
Fill in from the paper. If not available, state "Not reported in the provided paper."

---
"""

    if "Results Comparison" in advanced_options:
        optional_modules += """
## 📊 RESULTS COMPARISON
Produce a Markdown table comparing key experimental results: Experiment | Metric | Value | Notes

---
"""

    if "Research Gaps" in advanced_options:
        optional_modules += """
## 🔎 RESEARCH GAPS
• (extract actual gaps mentioned or inferred from the paper)

---
"""

    if "Future Directions" in advanced_options:
        optional_modules += """
## 🚀 FUTURE RESEARCH
• (extract actual future work mentioned in the paper)

---
"""

    if "Citation Table" in advanced_options:
        optional_modules += """
## 📚 CITATION TABLE
Produce a Markdown table of key references cited in the paper: # | Title | Authors | Year

---
"""

    if "Figures & Tables Summary" in advanced_options:
        optional_modules += """
## 📈 FIGURES & TABLES SUMMARY
Summarize all figures and tables mentioned in the paper as bullet points.

---
"""

    if "AI Recommendations" in advanced_options:
        optional_modules += """
## 💡 AI RECOMMENDATIONS
• (provide 3–5 actionable recommendations based on the paper's findings)

---
"""

    prompt = f"""
You are an expert AI Research Assistant. You have been given the FULL TEXT of a research paper.
Generate a structured {report_type} based on the actual content below.

CRITICAL RULES:
- Extract ALL information directly from the paper text provided below.
- NEVER use placeholders like [Title], [Author], [Year], etc.
- If specific information is genuinely not found in the paper, write: "Not reported in the provided paper."
- Be SHORT, CONCISE, and EVIDENCE-BASED. Use bullet points and tables, not long paragraphs.
- Highlight important metrics, numbers, and percentages in **bold**.
- Citation style: {citation_style}

---

FULL PAPER TEXT:
{paper_text}

---

Generate EXACTLY the following sections in order:

---

## 📄 PAPER OVERVIEW
| Field | Details |
|-------|---------|
| **Title** | (extract the actual title from the paper) |
| **Authors** | (extract the actual author names) |
| **Year** | (extract the publication year) |
| **Domain** | (identify the research domain) |
| **Report Type** | {report_type} |

---

## 🎯 OBJECTIVE
- **Research Problem:** (1 concise sentence extracted from the paper)
- **Research Goal:** (1 concise sentence extracted from the paper)

---

## 🔬 METHODOLOGY
| Aspect | Details |
|--------|---------|
| **Dataset** | (actual dataset name and size from the paper) |
| **Model / Method** | (actual approach described in the paper) |
| **Evaluation Metrics** | (actual metrics used in the paper) |

---

## 📊 KEY RESULTS
• (actual result 1 — with **real metric / number** from the paper)
• (actual result 2 — with **real metric / number** from the paper)
• (actual result 3 — with **real metric / number** from the paper)

---

## 💡 MAIN CONTRIBUTIONS
1. (actual contribution from the paper)
2. (actual contribution from the paper)
3. (actual contribution from the paper)

---

## ⚠️ LIMITATIONS
• (actual limitation mentioned or inferred from the paper)
• (actual limitation mentioned or inferred from the paper)

---

{optional_modules}
## 📚 REFERENCES
List key references cited in the paper using {citation_style} format, numbered [1], [2], etc.
"""

    return extract_text(llm.invoke(prompt).content)