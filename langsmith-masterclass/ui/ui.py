# pip install -U streamlit langchain-ollama langchain-community langchain-text-splitters faiss-cpu pypdf
# ollama pull llama3.2 && ollama pull nomic-embed-text
# Run: streamlit run app.py

import hashlib
import tempfile
from pathlib import Path

import streamlit as st
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

BATCH = 16


class NomicEmbeddings(OllamaEmbeddings):
    """nomic-embed-text ko task prefixes chahiye."""

    def embed_documents(self, texts):
        return super().embed_documents([f"search_document: {t}" for t in texts])

    def embed_query(self, text):
        return super().embed_documents([f"search_query: {text}"])[0]


@st.cache_resource(show_spinner=False, max_entries=3)
def build_index(file_hash: str, _pdf_bytes: bytes):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "upload.pdf"
        path.write_bytes(_pdf_bytes)
        docs = PyPDFLoader(str(path)).load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    splits = splitter.split_documents(docs)
    if not splits:
        raise ValueError("PDF se text nahi nikla. Scanned PDF hai toh pehle OCR karo.")

    emb = NomicEmbeddings(model="nomic-embed-text")
    bar = st.progress(0.0, text="PDF index ho raha hai...")
    vs = None
    for i in range(0, len(splits), BATCH):
        batch = splits[i : i + BATCH]
        if vs is None:
            vs = FAISS.from_documents(batch, emb)
        else:
            vs.add_documents(batch)
        done = min(i + BATCH, len(splits))
        bar.progress(done / len(splits), text=f"{done}/{len(splits)} chunks")
    bar.empty()
    return vs


def show_sources(sources):
    with st.expander("Retrieved context"):
        for page, text in sources:
            st.caption(f"Page {page}")
            st.text(text)


st.set_page_config(page_title="PDF se poocho", page_icon="📄")
st.title("PDF se poocho")

with st.sidebar:
    uploaded = st.file_uploader("PDF upload karo", type="pdf")
    k = st.slider("Kitne chunks retrieve karne hain", 2, 12, 6)
    if st.button("Chat clear karo"):
        st.session_state.messages = []

if not uploaded:
    st.info("Shuru karne ke liye sidebar se PDF upload karo.")
    st.stop()

pdf_bytes = uploaded.getvalue()
file_hash = hashlib.sha256(pdf_bytes).hexdigest()

# Nayi PDF aaye toh purani chat hatao
if st.session_state.get("file_hash") != file_hash:
    st.session_state.file_hash = file_hash
    st.session_state.messages = []

try:
    vs = build_index(file_hash, pdf_bytes)
except Exception as e:
    st.error(f"Index nahi bana: {e}")
    st.stop()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            show_sources(msg["sources"])

prompt = ChatPromptTemplate.from_messages([
    ("system", "Use the context below to answer the question. "
               "The answer may be worded differently from the question. "
               "Say you don't know only if the context has nothing relevant."),
    ("human", "Context:\n{context}\n\nQuestion: {question}"),
])
chain = prompt | ChatOllama(model="llama3.2", temperature=0, num_ctx=8192) | StrOutputParser()

if question := st.chat_input("PDF ke baare mein poocho"):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            docs = vs.similarity_search(question, k=k)
            context = "\n\n".join(d.page_content for d in docs)
            answer = st.write_stream(
                chain.stream({"context": context, "question": question})
            )
            sources = [(d.metadata.get("page", 0) + 1, d.page_content) for d in docs]
            show_sources(sources)
            st.session_state.messages.append(
                {"role": "assistant", "content": answer, "sources": sources}
            )
        except Exception as e:
            st.error(f"Answer nahi aaya: {e}. Check karo ki Ollama chal raha hai.")