import os
from langchain_community.vectorstores import Chroma
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.core.embeddings import get_embeddings
from app.core.config import get_settings

settings = get_settings()

def build_vectorstore() -> Chroma:
    print("Building knowledge base...")
    loader = TextLoader("data/docs/faq.md")
    documents = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100, separators=["\n\n", "\n", "**", "?", "."])
    chunks = splitter.split_documents(documents)
    print(f"  Split into {len(chunks)} chunks")
    vs = Chroma.from_documents(documents=chunks, embedding=get_embeddings(), persist_directory=settings.chroma_persist_dir)
    print(f"  Stored in Chroma at {settings.chroma_persist_dir}")
    return vs

def load_vectorstore() -> Chroma:
    return Chroma(persist_directory=settings.chroma_persist_dir, embedding_function=get_embeddings())

def get_vectorstore() -> Chroma:
    if os.path.exists(settings.chroma_persist_dir) and os.listdir(settings.chroma_persist_dir):
        return load_vectorstore()
    return build_vectorstore()
