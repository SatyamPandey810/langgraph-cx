# pip install -U langchain langchain-openai langchain-community faiss-cpu pypdf python-dotenv langsmith

import os
from dotenv import load_dotenv

from langsmith import traceable  # <-- key import

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import (
    RunnableParallel,
    RunnablePassthrough,
    RunnableLambda,
)
from langchain_core.output_parsers import StrOutputParser
from pathlib import Path
from langchain_ollama import OllamaEmbeddings, ChatOllama

# --- LangSmith env (make sure these are set) ---
# LANGCHAIN_TRACING_V2=true
# LANGCHAIN_API_KEY=...
# LANGCHAIN_PROJECT=pdf_rag_demo

load_dotenv()

PDF_PATH = (
    Path(__file__).resolve().parent / "AWS.pdf"
)  # <-- change to your PDF filename


# ---------- traced setup steps ----------
@traceable(name="load_pdf", tags=["pdf", "loader"], metadata={"loader": "pyPDFLoader"})
def load_pdf(path: str):
    loader = PyPDFLoader(path)
    return loader.load()  # list[Document]


@traceable(name="split_documents")
def split_documents(docs, chunk_size=1000, chunk_overlap=150):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )
    return splitter.split_documents(docs)


@traceable(
    name="build_vectorstore",
    tags=["embedding", "vectorstore"],
    metadata={"embedding-model": "nomic-embed-text"},
)
def build_vectorstore(splits, batch_size=16):
    emb = OllamaEmbeddings(model="nomic-embed-text", base_url="http://127.0.0.1:11434")
    vs = None
    for i in range(0, len(splits), batch_size):
        batch = splits[i : i + batch_size]
        print(f"Embedding chunks {i + 1}-{i + len(batch)} of {len(splits)}", flush=True)
        if vs is None:
            vs = FAISS.from_documents(batch, emb)
        else:
            vs.add_documents(batch)
    if vs is None:
        raise ValueError("No text found in the PDF. It may be a scanned document.")
    return vs


# You can also trace a “setup” umbrella span if you want:
@traceable(name="setup_pipeline")
def setup_pipeline(pdf_path: str):
    docs = load_pdf(pdf_path)
    splits = split_documents(docs)
    vs = build_vectorstore(splits)
    return vs


# ---------- pipeline ----------
llm = ChatOllama(model="llama3.2", temperature=0.7)

prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Answer ONLY from the provided context. If not found, say you don't know.",
        ),
        ("human", "Question: {question}\n\nContext:\n{context}"),
    ]
)


def format_docs(docs):
    return "\n\n".join(d.page_content for d in docs)


# Build the index under traced setup
vectorstore = setup_pipeline(PDF_PATH)
retriever = vectorstore.as_retriever(search_type="similarity", search_kwargs={"k": 6})

parallel = RunnableParallel(
    {
        "context": retriever | RunnableLambda(format_docs),
        "question": RunnablePassthrough(),
    }
)

chain = parallel | prompt | llm | StrOutputParser()

# ---------- run a query (also traced) ----------
print("PDF RAG ready. Ask a question (or Ctrl+C to exit).")
q = input("\nQ: ").strip()

# Give the visible run name + tags/metadata so it’s easy to find:
config = {"run_name": "pdf_rag_query"}

ans = chain.invoke(q, config=config)
print("\nA:", ans)
