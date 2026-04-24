from .ControllerLLM import ControllerLLM
from src.llm_services.knowledge_rag.knowledge_service import KnowledgeRagService
from src.llm_services.knowledge_rag.vector_db import VectorDatabase
from src.llm_services.knowledge_rag.embedding_controller import EmbeddingController
from src.llm_services.generation_llm import GenerationService

service = GenerationService()  # defaults to openai, gpt-4.1-mini

rag = KnowledgeRagService(
    db=VectorDatabase(),
    embedder=EmbeddingController()
)



ai_controller = ControllerLLM(rag=rag, gen=service)
