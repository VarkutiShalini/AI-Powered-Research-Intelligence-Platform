import os
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app.config import MODEL_NAME
from langchain_google_genai import ChatGoogleGenerativeAI
from app.research_report import extract_pdf_text  # Reusing the full text extractor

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


def get_citations(selected_pdf: str, options: list):
    # DIRECTLY read the full PDF text so we actually get all references
    paper_text = extract_pdf_text(selected_pdf)

    options_bullet_list = "\n".join([f"- {opt}" for opt in options])

    prompt = f"""
You are an expert AI Research Assistant analyzing the citations and references within a specific research paper.

Target Paper: {selected_pdf}

Your task is to analyze the following FULL TEXT of the paper and fulfill these specific requests:
{options_bullet_list}

FULL PAPER TEXT:
{paper_text}

Instructions:
1. Extract the actual references, authors, and citations from the text provided above.
2. Provide a beautiful, highly structured Markdown response strictly following the layout below. Do NOT use code blocks for the whole response, just standard Markdown.
3. If specific information (like DOI or certain categories) is not available in the text, make a reasonable estimate or state "N/A".
4. Count the references to the best of your ability based on the references section in the text.

STRICT OUTPUT FORMAT REQUIRED:

## 📄 CITATION EXPLORER
| Field | Details |
|---|---|
| **Paper** | (extract actual title) |
| **Authors** | (extract actual authors) |
| **Year** | (extract actual year) |
| **Total References** | (estimated total number of references) |

---

## 📊 Citation Overview
| Category | Count |
|---|---|
| **Total References** | (total) |
| **Research Articles** | (estimated count) |
| **Review Papers** | (estimated count) |
| **Conference Papers** | (estimated count) |
| **Other** | (estimated count) |

---

## 📚 REFERENCES
List the top most important/relevant references from the paper (up to 15) in this exact format:

1. **Author et al. (Year)**
   *Title of the reference paper*
   Journal/Source: ... | Year: ... | DOI: (if available, else N/A)
   🔗 [View Paper](#) | Relevance: (High/Medium)

(Continue for other references...)

---

## 🔎 CITATION INSIGHTS
Provide bullet points answering these specific insights based on the citations:
• **Most frequently cited research areas:** ...
• **Most recent references:** ...
• **Foundational/older references:** ...
• **Highly relevant references:** ...
• **Main research themes represented:** ...
"""

    return extract_text(llm.invoke(prompt).content)