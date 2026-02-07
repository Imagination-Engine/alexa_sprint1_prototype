from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Dict, Any, Optional

class BlockMetadata(BaseModel):
    title: str
    created_at: Optional[datetime] = Field(default_factory=datetime.now)

class Block(BaseModel):
    id: str
    type: str
    metadata: BlockMetadata
    content: Dict[str, Any]

class IntentParseRequest(BaseModel):
    intent: str

class IntentParseResponse(BaseModel):
    blocks: List[Block]
