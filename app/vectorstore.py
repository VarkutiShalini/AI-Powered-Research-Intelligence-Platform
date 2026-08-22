import os
import sys

# ----------------------------------------------------
# Project Root
# ----------------------------------------------------

project_root = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

if project_root not in sys.path:
    sys.path.insert(0, project_root)

print("Project Root :", project_root)

# ----------------------------------------------------
# Imports
# ----------------------------------------------------

from langchain_chroma import Chroma

from langchain_community.document_loaders import (
    PyPDFDirectoryLoader
)

from langchain_text_splitters import (
    RecursiveCharacterTextSplitter
)

from app.embeddings import embeddings

from app.config import (
    PAPERS_PATH,
    UPLOAD_FOLDER,
    VECTOR_DB_PATH
)

# ----------------------------------------------------
# Create Vector Database
# ----------------------------------------------------

def create_vectorstore():

    """
    Reads all PDFs from:

    data/papers/

    data/uploaded_pdfs/

    Splits them

    Creates embeddings

    Stores them in ChromaDB.
    """

    print("\nLoading PDFs...\n")

    papers_loader = PyPDFDirectoryLoader(
        PAPERS_PATH
    )

    upload_loader = PyPDFDirectoryLoader(
        UPLOAD_FOLDER
    )

    documents = papers_loader.load()

    documents.extend(
        upload_loader.load()
    )

    print(f"Documents Loaded : {len(documents)}")

    # ------------------------------------------

    # Store only filename as metadata

    # ------------------------------------------

    for doc in documents:

        doc.metadata["source"] = os.path.basename(
            doc.metadata["source"]
    )
        doc.metadata["page"] = doc.metadata.get("page",0) + 1

    # ------------------------------------------

    splitter = RecursiveCharacterTextSplitter(

        chunk_size=1000,

        chunk_overlap=200

    )

    chunks = splitter.split_documents(
        documents
    )

    print(f"Chunks Created : {len(chunks)}")

    # ------------------------------------------

    vector_db = Chroma.from_documents(

        documents=chunks,

        embedding=embeddings,

        persist_directory=VECTOR_DB_PATH

    )

    # Explicit persist

    print("\nVector Database Saved.\n")

    return vector_db


# ----------------------------------------------------
# Load Existing Vector Database
# ----------------------------------------------------

def load_vectorstore():

    """
    Load existing Chroma Database.
    """

    vector_db = Chroma(

        persist_directory=VECTOR_DB_PATH,

        embedding_function=embeddings

    )

    return vector_db


# ----------------------------------------------------
# Retriever
# ----------------------------------------------------

def get_retriever(filter_kwargs=None):

    """
    Returns a retriever object.
    Optional filter_kwargs can be used to filter by metadata.
    """

    vector_db = load_vectorstore()

    search_kwargs = {
        "k": 5
    }
    
    if filter_kwargs:
        search_kwargs["filter"] = filter_kwargs

    retriever = vector_db.as_retriever(
        search_kwargs=search_kwargs
    )

    return retriever


# ----------------------------------------------------
# Main
# ----------------------------------------------------

if __name__ == "__main__":

    print("\nCreating Vector Database...\n")

    create_vectorstore()

    print("\nDone.\n")