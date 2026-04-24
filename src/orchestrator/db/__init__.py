"""
DB repositories interactors
"""
from .user_interactor import UserRepository
from .chats_interactor import ChatsInteractionRepository
from .kb_interactor import KnowledgeBaseRepository


user_db_interactor = UserRepository()
chat_db_interactor = ChatsInteractionRepository()
knowledge_db_interactor = KnowledgeBaseRepository()