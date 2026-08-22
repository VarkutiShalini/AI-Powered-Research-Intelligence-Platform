import os
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if project_root not in sys.path:
    sys.path.insert(0, project_root)

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import MODEL_NAME, TEMPERATURE
from app.vectorstore import get_retriever

llm = ChatGoogleGenerativeAI(
    model=MODEL_NAME,
    temperature=TEMPERATURE,
)

retriever = get_retriever()

# -------------------------------------------------
# Prompt
# -------------------------------------------------

prompt = ChatPromptTemplate.from_template(
"""
You are an expert AI Research Assistant.

Use ONLY the supplied context.

If the answer is unavailable,
say that it is not present in the provided papers.

Context:

{context}

Question:

{question}

Instructions:

1. Give a detailed answer.
2. Cite the paper filenames whenever possible.
3. Mention conflicting findings if present.
4. Keep the answer scientific.
"""
)

parser = StrOutputParser()

chain = prompt | llm | parser


# -------------------------------------------------
# Helper: extract plain text from llm response
# -------------------------------------------------

def extract_text(content):
    """Handle str or list-of-dicts (gemini-3.6-flash format)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(item.get("text", str(item)) if isinstance(item, dict) else str(item) for item in content)
    return str(content)


# -------------------------------------------------
# Helper
# -------------------------------------------------

def format_context(documents):

    context = ""

    for doc in documents:

        source = doc.metadata.get(
            "source",
            "Unknown"
        )

        page = doc.metadata.get(
            "page",
            "?"
        )

        context += f"""

SOURCE : {source}

PAGE : {page}

CONTENT

{doc.page_content}

"""

    return context

# -------------------------------------------------
# Main RAG
# -------------------------------------------------

def ask_rag(question: str):

    docs = retriever.invoke(question)

    context = format_context(docs)

    answer = chain.invoke({

        "context": context,

        "question": question

    })

    return answer


# -------------------------------------------------
# Multi-PDF Structured RAG
# -------------------------------------------------

import json
import re
import fitz  # PyMuPDF
from app.config import UPLOAD_FOLDER, PAPERS_PATH


def _read_pdf_text(filename: str, max_chars: int = 40000) -> str:
    """Directly read a PDF from disk using PyMuPDF. Searches UPLOAD_FOLDER then PAPERS_PATH."""
    for folder in [UPLOAD_FOLDER, PAPERS_PATH]:
        path = os.path.join(folder, filename)
        if os.path.isfile(path):
            try:
                doc = fitz.open(path)
                text = ""
                for page_num, page in enumerate(doc, start=1):
                    page_text = page.get_text()
                    if page_text.strip():
                        text += f"\n--- Page {page_num} ---\n{page_text}"
                doc.close()
                return text[:max_chars] if text.strip() else f"[No text could be extracted from {filename}]"
            except Exception as e:
                return f"[Error reading {filename}: {e}]"
    return f"[File not found: {filename}]"


def _extract_relevant_sections(full_text: str, question: str, max_chars: int = 8000) -> str:
    """
    Extract the most relevant paragraphs from full_text given the question.
    Uses keyword scoring to prioritise paragraphs that match query terms.
    Falls back to the first max_chars if no matches found.
    """
    # Extract meaningful keywords (4+ chars) from the question
    keywords = list(set(re.findall(r'\b\w{4,}\b', question.lower())))

    # Split on double newlines or page markers to get paragraphs
    raw_blocks = re.split(r'\n{2,}|--- Page \d+ ---', full_text)
    paragraphs = [b.strip() for b in raw_blocks if len(b.strip()) > 80]

    if not paragraphs:
        return full_text[:max_chars]

    # Score each paragraph by keyword hits
    scored = []
    for idx, para in enumerate(paragraphs):
        lower = para.lower()
        score = sum(1 for kw in keywords if kw in lower)
        scored.append((score, idx, para))

    # Sort by score descending, keep original index order for top results
    scored.sort(key=lambda x: (-x[0], x[1]))
    top_indices = sorted([i for _, i, _ in scored[:12]])  # up to 12 best paragraphs
    selected = [paragraphs[i] for i in top_indices]

    result = '\n\n'.join(selected)
    return result[:max_chars] if len(result) > max_chars else result


def ask_rag_structured(question: str, selected_pdfs: list = None):
    """
    Multi-PDF QA: reads each selected PDF directly, extracts relevant sections
    using keyword scoring, and synthesizes a structured answer across ALL papers.
    Completely separate from compare_papers logic.
    """
    context_parts = []
    unique_sources = []

    if selected_pdfs:
        for pdf_name in selected_pdfs:
            # Read full text from disk (guaranteed to work)
            full_text = _read_pdf_text(pdf_name, max_chars=60000)
            if full_text.startswith("["):
                # Error reading file — still include so LLM knows it was selected
                context_parts.append(f"=== SOURCE: {pdf_name} ===\n{full_text}\n")
            else:
                # Extract only the most relevant paragraphs for this question
                relevant = _extract_relevant_sections(full_text, question, max_chars=7000)
                context_parts.append(f"=== SOURCE: {pdf_name} ===\n{relevant}\n")
            unique_sources.append({"source": pdf_name, "page": "multiple"})
    else:
        # Fallback — no papers selected: use vector store without filter
        retriever_obj = get_retriever()
        docs = retriever_obj.invoke(question)
        for d in docs:
            src = os.path.basename(d.metadata.get("source", "Unknown"))
            page = d.metadata.get("page", "?")
            context_parts.append(f"=== SOURCE: {src} [Page {page}] ===\n{d.page_content}\n")
            unique_sources.append({"source": src, "page": str(page)})

    # Deduplicate sources list
    seen_keys = set()
    deduped_sources = []
    for s in unique_sources:
        if s["source"] not in seen_keys:
            seen_keys.add(s["source"])
            deduped_sources.append(s)

    context = "\n\n".join(context_parts)
    papers_list = "\n".join(f"  - {s['source']}" for s in deduped_sources)
    num_papers = len(deduped_sources)

    structured_prompt = f"""You are an expert AI Research Assistant synthesizing evidence from {num_papers} research paper(s).

Selected Papers ({num_papers} total):
{papers_list}

You MUST:
- Provide a synthesized answer that references ALL {num_papers} paper(s) by name.
- Include one evidence_by_paper entry for EVERY selected paper (even if its evidence is limited).
- Discuss cross-paper agreements, differences, or contradictions in cross_paper_insights.
- NEVER say "only one source was provided" — there are {num_papers} paper(s) in context.
- Assign evidence_strength based on how well the context answers the question.
- Do NOT make up information not present in the context.

Context (relevant sections from each selected paper):
{context}

Question: {question}

OUTPUT FORMAT — Return ONLY a raw JSON object, no markdown fences:
{{
  "synthesized_answer": "<detailed Markdown answer synthesizing ALL papers>",
  "evidence_by_paper": [
    {{"paper": "<filename>", "evidence": "<bullet points of evidence from this paper>"}}
  ],
  "cross_paper_insights": "<Markdown: how papers agree, differ, or contradict each other>",
  "evidence_strength": "<Strong|Moderate|Weak|Insufficient>",
  "similar_questions": ["<q1>", "<q2>", "<q3>"]
}}"""

    response = extract_text(llm.invoke(structured_prompt).content)

    try:
        # Strip possible accidental code fences
        clean = response.strip()
        if clean.startswith("```"):
            clean = re.sub(r'^```[a-z]*\n?', '', clean)
            clean = re.sub(r'```$', '', clean).strip()
        parsed = json.loads(clean)
    except json.JSONDecodeError:
        parsed = {
            "synthesized_answer": response,
            "evidence_by_paper": [{"paper": s["source"], "evidence": "See synthesized answer."} for s in deduped_sources],
            "cross_paper_insights": "Could not parse structured JSON response.",
            "evidence_strength": "Weak",
            "similar_questions": []
        }

    return {
        "answer": parsed.get("synthesized_answer", response),
        "evidence_by_paper": parsed.get("evidence_by_paper", []),
        "cross_paper_insights": parsed.get("cross_paper_insights", ""),
        "sources": deduped_sources,
        "evidence_strength": parsed.get("evidence_strength", "Weak"),
        "similar_questions": parsed.get("similar_questions", [])
    }

# -------------------------------------------------
# Literature Review
# -------------------------------------------------

def literature_review(
    topic: str,
    review_type: str = "Narrative Review",
    publication_years: str = "Last 5 Years",
    peer_reviewed: bool = True,
    writing_style: str = "Academic / Formal",
    citation_style: str = "APA",
    review_length: str = "Medium (~1000 words)",
    advanced_options: list = None
):

    # 1. Gather Local Context
    try:
        docs = retriever.invoke(topic)
        local_context = format_context(docs)
    except:
        local_context = ""

    # 2. Gather External Context
    external_context = ""
    
    try:
        import arxiv
        client = arxiv.Client()
        search_arxiv = arxiv.Search(query=topic, max_results=3, sort_by=arxiv.SortCriterion.Relevance)
        external_context += "\n--- ArXiv Results ---\n"
        for result in client.results(search_arxiv):
            external_context += f"Title: {result.title}\nAuthors: {', '.join(a.name for a in result.authors)}\nPublished: {result.published.date()}\nURL: {result.entry_id}\nSummary: {result.summary[:500]}\n\n"
    except Exception as e:
        pass
        
    try:
        from langchain_community.tools.pubmed.tool import PubmedQueryRun
        pubmed = PubmedQueryRun()
        pubmed_res = pubmed.invoke(topic)
        external_context += f"\n--- PubMed Results ---\n{pubmed_res}\n"
    except:
        pass
        
    try:
        from langchain_community.tools import DuckDuckGoSearchRun
        ddg = DuckDuckGoSearchRun()
        ddg_res = ddg.invoke(topic)
        external_context += f"\n--- Web Search Results ---\n{ddg_res}\n"
    except:
        pass
        
    context = f"LOCAL INDEXED PAPERS:\n{local_context}\n\nEXTERNAL SOURCES (PubMed/ArXiv/Web):\n{external_context}"

    # Build advanced instructions
    adv_instructions = ""
    if advanced_options:
        adv_instructions = "\n\nAdditional Requirements (include ALL that apply):\n"
        for opt in advanced_options:
            adv_instructions += f"- {opt}\n"

    peer_note = "Only consider peer-reviewed sources." if peer_reviewed else "Include all available sources regardless of peer-review status."

    prompt = f"""
You are writing a {review_type} for a scientific literature review.

Topic:
{topic}

Context (from local indexed papers and external web sources like PubMed/ArXiv):
{context}

Constraints:
- Publication Years Filter: {publication_years}
- {peer_note}

Writing Instructions:
- Writing Style: {writing_style}
- Citation Style: {citation_style}
- Target Length: {review_length}

Generate the following sections:
- Abstract
- Introduction
- Current Research
- Key Findings
- Research Gaps
- Future Work
- Conclusion

Mention source titles, authors, and URLs whenever possible using {citation_style} citation format. Ensure you integrate information from both local papers and external results.
{adv_instructions}
Format the entire output in Markdown with clear headings.
"""

    return extract_text(llm.invoke(prompt).content)


# -------------------------------------------------
# Compare Papers
# -------------------------------------------------

def compare_papers(paper1: str, paper2: str, options: list):
    """
    Compare Papers: reads BOTH PDFs directly and compares them side-by-side.
    Completely separate from ask_rag_structured — no shared state or retrieval logic.
    """
    # Read full content from disk for both papers
    paper1_text = _read_pdf_text(paper1, max_chars=30000)
    paper2_text = _read_pdf_text(paper2, max_chars=30000)

    # Build the context block with both papers clearly labelled
    context = f"""=== PAPER 1: {paper1} ===
{paper1_text}

=== PAPER 2: {paper2} ===
{paper2_text}"""

    user_options = ", ".join(options) if options else "None"

    prompt = f"""You are an expert AI Research Assistant comparing two scientific research papers.

Paper 1 filename: {paper1}
Paper 2 filename: {paper2}

CRITICAL RULES — you MUST follow these:
1. Extract ALL information directly from the Context provided below. Do NOT invent or assume details.
2. NEVER use placeholder text such as [Title], [Author], [Year], or write "information not provided".
   If a piece of information genuinely cannot be found in the text, write exactly what IS stated instead.
3. Use specific numbers, metrics, method names, dataset names, and author names from the actual text.
4. Both papers must appear in every comparison section.

Context (full text of both papers — use this as your ONLY source):
{context}

Compare the two papers across ALL of the following dimensions, in this order:
1. Abstract / Objective
2. Methodology
3. Dataset
4. Key Results
5. Main Contributions
6. Limitations
7. Conclusion
(Also consider any extra user-selected options: {user_options})

FOR EACH DIMENSION:
- Create a ### heading
- **Paper 1 ({paper1}):** [actual details from Paper 1 text]
- **Paper 2 ({paper2}):** [actual details from Paper 2 text]

AFTER all dimensions, produce a SUMMARY TABLE:
| Dimension | {paper1} | {paper2} |
|-----------|----------|----------|
(one row per dimension with concise actual values)

Format the entire response as structured, beautiful Markdown."""

    return extract_text(llm.invoke(prompt).content)


if __name__ == "__main__":
    print("="*50)
    print("Testing ask_rag...")
    print("="*50)
    print(ask_rag("What are the main topics discussed?"))

    print("\n" + "="*50)
    print("Testing ask_rag_structured...")
    print("="*50)
    res_structured = ask_rag_structured("Summarize the key findings.")
    print(json.dumps(res_structured, indent=2))

    print("\n" + "="*50)
    print("Testing literature_review...")
    print("="*50)
    print(literature_review("Machine Learning in Healthcare", review_length="Short (~300 words)"))

    print("\n" + "="*50)
    print("Testing compare_papers...")
    print("="*50)
    # Note: paper1 and paper2 should exist in the index for a real test, 
    # but we will just pass dummy names here to verify it runs without crashing.
    print(compare_papers("paper1.pdf", "paper2.pdf", ["Methodology", "Results"]))