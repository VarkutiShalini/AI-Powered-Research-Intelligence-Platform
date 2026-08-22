import os
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if project_root not in sys.path:
    sys.path.insert(0, project_root)

from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun
from app.research_report import generate_report
from app.citation import get_citations
from app.paper_statistics import project_statistics
from app.rag import (
    ask_rag,
    literature_review,
    compare_papers,
)
# ------------------------------
# Search Tool
# ------------------------------

search = DuckDuckGoSearchRun()


def extract_text(content):
    """Handle str or list-of-dicts (gemini-3.6-flash format)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(item.get("text", str(item)) if isinstance(item, dict) else str(item) for item in content)
    return str(content)



@tool
def search_web(query: str) -> str:
    """
    Search the internet.
    """
    return search.invoke(query)


# ------------------------------
# Calculator Tool
# ------------------------------

@tool
def calculator(expression: str) -> str:
    """
    Evaluate a mathematical expression.
    """

    try:
        return str(eval(expression))
    except Exception as e:
        return f"Error : {e}"



import arxiv

@tool
def search_arxiv(query:str)->str:
    """
    Search research papers from Arxiv.
    """
    try:
        client=arxiv.Client()
        search=arxiv.Search(
            query=query,
            max_results=5,
            sort_by=arxiv.SortCriterion.Relevance
        )

        papers=[]

        for result in client.results(search):
            papers.append(
                f"""Title : {result.title}
                Authors : {', '.join(author.name for author in result.authors)}
                Published : {result.published.date()}
                URL : {result.entry_id}
                Summary :{result.summary[:400]}
              """
            )
            return "\n\n".join(papers)
    except Exception as e:
        return str(e)




from langchain_community.tools.pubmed.tool import PubmedQueryRun
pubmed=PubmedQueryRun()
@tool
def search_pubmed(query:str)->str:
    """
    Search PubMed papers.
    """
    return pubmed.invoke(query)


import fitz

@tool
def read_pdf(file_path: str) -> str:
    """
    Read a PDF file.
    """

    try:

        doc = fitz.open(file_path)

        text = ""

        for page in doc:

            text += page.get_text()

        doc.close()

        return text[:12000]

    except Exception as e:

        return str(e)



from app.config import MODEL_NAME,TEMPERATURE,GOOGLE_API_KEY
from langchain_google_genai import ChatGoogleGenerativeAI

llm=ChatGoogleGenerativeAI(
    model=MODEL_NAME,
    temperature=TEMPERATURE,
    google_api_key=GOOGLE_API_KEY
)

@tool
def summarize_pdf(file_path: str) -> str:
    """
    Summarize a PDF.
    """

    text = read_pdf.invoke(file_path)

    prompt = f"""
You are an expert AI Research Assistant. Summarize this research paper using the exact layout below. Do NOT use heavy paragraphs. Use concise bullet points where requested.

STRICT OUTPUT FORMAT REQUIRED:

## 📄 PAPER OVERVIEW
| Field | Details |
|---|---|
| **Title** | (extract actual title) |
| **Authors** | (extract actual authors) |
| **Year** | (extract actual year) |
| **Pages** | (extract or estimate pages) |
| **Domain** | (research area) |

---

## 📝 Executive Summary
(Short 1–2 paragraph overview of the entire paper)

---

## 🎯 Research Objective
- **Problem addressed:** (What problem does the paper address?)
- **Main goal:** (What is the main research question/goal?)

---

## 🔬 Methodology
- **Study/design type:** ...
- **Dataset/sample:** ...
- **Experimental setup:** ...
- **Models/algorithms:** ...
- **Tools/techniques used:** ...

---

## 📊 Key Results
- (Important finding 1)
- (Important finding 2)
- (Important finding 3)
- (Important numerical results/metrics)

---

## 💡 Main Contributions
(What is new or important about this research? Use a concise bullet list.)

---

## ⚠️ Limitations
(Limitations explicitly mentioned by the authors, as bullet points)

---

## 🔎 Research Gaps
(What remains unresolved or insufficiently studied, as bullet points)

---

## 🚀 Future Work
(Future directions suggested by the authors, as bullet points)

---

## 📌 Key Takeaways
(3–5 most important points from the paper, as bullet points)

---

## 📚 References
(List a few important references cited by the paper)

FULL PAPER TEXT:
{text}
"""

    response = llm.invoke(prompt)

    return extract_text(response.content)


@tool
def research_rag(question: str) -> str:
    """
    Search uploaded research papers using RAG.
    """
    return ask_rag(question)


@tool
def generate_literature_review(topic: str) -> str:
    """
    Generate a literature review from uploaded papers.
    """
    return literature_review(topic)


@tool
def compare_research_papers(question: str) -> str:
    """
    Compare multiple research papers.
    """
    return compare_papers(question)

@tool
def generate_research_report(topic: str) -> str:
    """
    Generate a complete research report.
    """
    return generate_report(topic)


@tool
def research_citations(question: str):

    """
    Return citations from uploaded papers.
    """

    return str(

        get_citations(question)

    )


@tool
def research_database():

    """
    Show indexed papers.
    """

    return str(

        project_statistics()

    )