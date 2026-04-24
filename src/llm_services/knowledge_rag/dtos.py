from typing import Optional, Any, Dict
from dataclasses import dataclass
@dataclass
class ContextChunk:
    text: str #chunks text
    doc_id: Optional[str] #id of the source document
    chunk_index: Optional[int] #index of the chunk within the document
    score: float #similarity score (lower is better)
    metadata: Dict[str, Any] #additional metadata



