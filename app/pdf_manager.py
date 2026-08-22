import os
import hashlib

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma

from app.embeddings import embeddings
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if project_root not in sys.path:
    sys.path.insert(0, project_root)
from app.config import (
    UPLOAD_FOLDER,
    VECTOR_DB_PATH,
)

# ----------------------------------------
# Chroma
# ----------------------------------------

vector_db = Chroma(

    persist_directory=VECTOR_DB_PATH,

    embedding_function=embeddings

)

splitter = RecursiveCharacterTextSplitter(

    chunk_size=1000,

    chunk_overlap=200

)


# ----------------------------------------
# Hash PDF
# ----------------------------------------

def get_file_hash(file_path):

    sha = hashlib.sha256()

    with open(file_path, "rb") as f:

        while True:

            chunk = f.read(8192)

            if not chunk:

                break

            sha.update(chunk)

    return sha.hexdigest()


# ----------------------------------------
# Index One PDF
# ----------------------------------------

def index_pdf(file_path):

    loader = PyPDFLoader(file_path)

    docs = loader.load()

    for doc in docs:

        doc.metadata["source"] = os.path.basename(file_path)

        doc.metadata["hash"] = get_file_hash(file_path)

    chunks = splitter.split_documents(docs)

    vector_db.add_documents(chunks)

    print(f"Indexed : {os.path.basename(file_path)}")


# ----------------------------------------
# Index All PDFs
# ----------------------------------------

def index_all_pdfs():

    for file in os.listdir(UPLOAD_FOLDER):

        if file.endswith(".pdf"):

            path = os.path.join(

                UPLOAD_FOLDER,

                file

            )

            index_pdf(path)