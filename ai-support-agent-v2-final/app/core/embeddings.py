from langchain_openai import OpenAIEmbeddings
from app.core.config import get_settings

def get_embeddings():
    settings = get_settings()
    return OpenAIEmbeddings(
        model="text-embedding-3-small",
        openai_api_key=settings.openai_api_key
    )
