from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
from typing import List

from app.config import UPLOAD_FOLDER
from app.pdf_manager import index_all_pdfs
from app.agent import ask_agent
from app.rag import literature_review, compare_papers, ask_rag, ask_rag_structured
from app.tools import read_pdf, summarize_pdf
from app.paper_statistics import project_statistics
from app.citation import get_citations
from app.research_report import generate_report

app = FastAPI(title="AI Research Assistant API")

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs("frontend", exist_ok=True)

# Mount static files (css, js, images)
app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/")
async def root():
    return FileResponse("frontend/index.html")

@app.get("/dashboard")
async def dashboard():
    return FileResponse("frontend/dashboard.html")

class ChatRequest(BaseModel):
    question: str

@app.post("/api/chat")
async def chat_api(req: ChatRequest):
    try:
        response = ask_agent(req.question)
        return {"answer": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/upload_pdfs")
async def upload_pdfs_api(files: List[UploadFile] = File(...)):
    try:
        for file in files:
            file_path = os.path.join(UPLOAD_FOLDER, file.filename)
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)
        # Index after saving
        index_all_pdfs()
        return {"status": "success", "message": f"{len(files)} PDFs uploaded and indexed."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/list_pdfs")
async def list_pdfs_api():
    if os.path.exists(UPLOAD_FOLDER):
        pdfs = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith(".pdf")]
        return {"pdfs": pdfs}
    return {"pdfs": []}

class PdfRequest(BaseModel):
    filename: str

@app.post("/api/read_pdf")
async def read_pdf_api(req: PdfRequest):
    try:
        file_path = os.path.join(UPLOAD_FOLDER, req.filename)
        content = read_pdf.invoke(file_path)
        return {"content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/summarize_pdf")
async def summarize_pdf_api(req: PdfRequest):
    try:
        file_path = os.path.join(UPLOAD_FOLDER, req.filename)
        summary = summarize_pdf.invoke(file_path)
        return {"summary": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class TopicRequest(BaseModel):
    topic: str

class LiteratureReviewRequest(BaseModel):
    topic: str
    review_type: str = "Narrative Review"
    publication_years: str = "Last 5 Years"
    peer_reviewed: bool = True
    writing_style: str = "Academic / Formal"
    citation_style: str = "APA"
    review_length: str = "Medium (~1000 words)"
    advanced_options: List[str] = []

@app.post("/api/literature_review")
async def literature_review_api(req: LiteratureReviewRequest):
    try:
        review = literature_review(
            topic=req.topic,
            review_type=req.review_type,
            publication_years=req.publication_years,
            peer_reviewed=req.peer_reviewed,
            writing_style=req.writing_style,
            citation_style=req.citation_style,
            review_length=req.review_length,
            advanced_options=req.advanced_options
        )
        return {"review": review}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class CompareRequest(BaseModel):
    paper1: str
    paper2: str
    options: List[str]

@app.post("/api/compare_papers")
async def compare_papers_api(req: CompareRequest):
    try:
        comparison = compare_papers(req.paper1, req.paper2, req.options)
        return {"comparison": comparison}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/statistics")
async def statistics_api():
    try:
        stats = project_statistics()
        return {"stats": stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class CitationRequest(BaseModel):
    selected_pdf: str
    options: List[str]

@app.post("/api/citations")
async def citations_api(req: CitationRequest):
    try:
        citations = get_citations(req.selected_pdf, req.options)
        return {"citations": citations}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class ReportRequest(BaseModel):
    selected_pdf: str
    report_type: str = "Project Report"
    max_papers: int = 20
    citation_style: str = "APA"
    report_length: str = "Detailed"
    advanced_options: List[str] = []

@app.post("/api/report")
async def report_api(req: ReportRequest):
    try:
        report = generate_report(
            selected_pdf=req.selected_pdf,
            report_type=req.report_type,
            max_papers=req.max_papers,
            citation_style=req.citation_style,
            report_length=req.report_length,
            advanced_options=req.advanced_options
        )
        return {"report": report}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class MultiQaRequest(BaseModel):
    question: str
    selected_pdfs: List[str] = None

@app.post("/api/multi_qa")
async def multi_qa_api(req: MultiQaRequest):
    try:
        response = ask_rag_structured(req.question, req.selected_pdfs)
        return response
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
