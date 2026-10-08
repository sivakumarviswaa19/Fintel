from mem0 import Memory

from dotenv import load_dotenv
load_dotenv()
import os

config = {

    "vector_store": {
        "provider": "pgvector",
        "config": {
            "connection_string": os.getenv("SUPABASE_DB_URL"),
            "collection_name": "fintel_memories",
            "embedding_model_dims": 1536,
            "hnsw": True,
        },
    },
    "llm": {
        "provider": "openai",
        "config": {
            "model": "gpt-4.1-mini",
            "api_key": os.getenv("OPENAI_API_KEY"),
        }
    },
    "embedder": {
        "provider": "openai",
        "config": {
            "model": "text-embedding-3-small",
            "api_key": os.getenv("OPENAI_API_KEY"),
        }
    }
}

mem=Memory.from_config(config)

def add_memory(user_id,query,answer):

    mem.add(
        [
            {
                "role":"user",
                "content":query
            },
            {
                "role":"assistant",
                "content":answer
            }
        ],
        user_id=user_id
    )

def search_memory(user_id,query):

    return mem.search(
        query=query,
        filters={"user_id": user_id},
        limit=5
    )