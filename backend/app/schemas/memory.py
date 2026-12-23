from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class MemoryCreate(BaseModel):
    """Request model for creating a memory entry."""
    bank_id: int = Field(..., description="ID of the memory bank")
    content: str = Field(..., min_length=1, description="Memory content text")
    mode: str = Field(..., pattern=r"^(append|replace)$", description="Ingest mode: append or replace")
    tags: Optional[list[str]] = Field(default=None, description="Optional tags")
    metadata: Optional[dict] = Field(default=None, description="Optional metadata")


class MemoryResponse(BaseModel):
    """Response model for a memory entry."""
    id: int
    bank_id: int
    content: str
    mode: str
    tags: Optional[list[str]] = None
    metadata: Optional[dict] = None
    created_at: str  # ISO format
    
    model_config = ConfigDict(from_attributes=True)


class MemoryListResponse(BaseModel):
    """Response model for paginated memory list."""
    items: list[MemoryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
