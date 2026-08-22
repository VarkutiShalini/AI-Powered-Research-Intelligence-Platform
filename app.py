import os
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import streamlit as st
from app.config import UPLOAD_FOLDER
from app.pdf_manager import index_all_pdfs
from app.rag import literature_review, compare_papers
from app.tools import read_pdf, summarize_pdf
from app.agent import ask_agent

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ---------------------------------------
# Page Configuration
# ---------------------------------------
st.set_page_config(
    page_title="AI Research Assistant",
    page_icon="🔬",
    layout="wide"
)

# ---------------------------------------
# Sidebar for PDF Management
# ---------------------------------------
st.sidebar.title("📄 Document Management")
uploaded_files = st.sidebar.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)

if st.sidebar.button("Save & Index PDFs"):
    if uploaded_files:
        with st.spinner("Saving and Indexing..."):
            for file in uploaded_files:
                file_path = os.path.join(UPLOAD_FOLDER, file.name)
                with open(file_path, "wb") as f:
                    f.write(file.getbuffer())
            # After saving, index them
            index_all_pdfs()
        st.sidebar.success("PDFs uploaded and indexed successfully!")
    else:
        st.sidebar.warning("Please upload files first.")

# Utility to list uploaded PDFs
def get_uploaded_pdfs():
    if os.path.exists(UPLOAD_FOLDER):
        return [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith(".pdf")]
    return []

# ---------------------------------------
# Main Content Tabs
# ---------------------------------------
st.title("🔬 AI Research Assistant")

tab1, tab2, tab3, tab4 = st.tabs(["💬 Chat Assistant", "📑 PDF Processing", "📚 Literature Review", "⚖️ Compare Papers"])

with tab1:
    st.header("Chat with your AI Assistant")
    st.write("Ask general questions, perform math, or search for papers via agents.")
    question = st.text_area("Enter your question", key="chat_input")
    if st.button("Ask", key="ask_btn"):
        if question:
            with st.spinner("Thinking..."):
                response = ask_agent(question)
            st.success("Done!")
            st.write(response)

with tab2:
    st.header("PDF Processing")
    st.write("Read or Summarize an uploaded PDF.")
    pdfs = get_uploaded_pdfs()
    if pdfs:
        selected_pdf = st.selectbox("Select a PDF", pdfs, key="process_pdf_select")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Read PDF", key="read_btn"):
                with st.spinner("Reading..."):
                    file_path = os.path.join(UPLOAD_FOLDER, selected_pdf)
                    content = read_pdf.invoke(file_path)
                    st.text_area("PDF Content (Preview)", content, height=400)
        with col2:
            if st.button("Summarize PDF", key="summarize_btn"):
                with st.spinner("Summarizing..."):
                    file_path = os.path.join(UPLOAD_FOLDER, selected_pdf)
                    summary = summarize_pdf.invoke(file_path)
                    st.write(summary)
    else:
        st.info("Upload some PDFs in the sidebar first.")

with tab3:
    st.header("Literature Review Generation")
    st.write("Generate a literature review based on the indexed papers in the Vector DB.")
    topic = st.text_area("Enter the topic for the Literature Review", key="lit_topic")
    if st.button("Generate Review", key="lit_btn"):
        if topic:
            with st.spinner("Generating Review..."):
                review = literature_review(topic)
            st.write(review)

with tab4:
    st.header("Compare Research Papers")
    st.write("Compare findings, methods, and details across indexed papers.")
    compare_q = st.text_area("Enter your comparison question", key="comp_q")
    if st.button("Compare Papers", key="comp_btn"):
        if compare_q:
            with st.spinner("Comparing..."):
                comparison = compare_papers(compare_q)
            st.write(comparison)