from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.memory import Memory
from app.models.bank import MemoryBank


class MemoryService:
    """Service layer for memory operations."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(self, data: dict, user_id: Optional[str] = None) -> dict:
        """Create a new memory entry with append/replace mode."""
        # Verify bank exists
        bank_result = await self.session.get(MemoryBank, data["bank_id"])
        if not bank_result:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail=f"Bank {data['bank_id']} not found")
        
        memory = Memory(
            bank_id=data["bank_id"],
            content=data["content"],
            mode=data["mode"],
            tags=data.get("tags"),
            extra_data=data.get("metadata"),
            created_at=datetime.now(timezone.utc),
        )
        
        self.session.add(memory)
        await self.session.flush()
        
        return {
            "id": memory.id,
            "bank_id": memory.bank_id,
            "content": memory.content,
            "mode": memory.mode,
            "tags": memory.tags,
            "metadata": memory.extra_data,
            "created_at": memory.created_at.isoformat(),
        }
    
    async def list_by_bank(self, bank_id: int, page: int = 1, page_size: int = 20) -> dict:
        """List memories for a bank with pagination."""
        # Verify bank exists
        bank_result = await self.session.get(MemoryBank, bank_id)
        if not bank_result:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail=f"Bank {bank_id} not found")
        
        # Count total
        count_result = await self.session.execute(
            select(func.count()).select_from(Memory).where(Memory.bank_id == bank_id)
        )
        total = count_result.scalar()
        
        # Get page
        offset = (page - 1) * page_size
        result = await self.session.execute(
            select(Memory)
            .where(Memory.bank_id == bank_id)
            .order_by(Memory.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = result.scalars().all()
        
        return {
            "items": [
                {
                    "id": item.id,
                    "bank_id": item.bank_id,
                    "content": item.content,
                    "mode": item.mode,
                    "tags": item.tags,
                    "metadata": item.extra_data,
                    "created_at": item.created_at.isoformat(),
                } for item in items
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
        }

    async def update(self, memory_id: int, data: dict, user_id: Optional[str] = None) -> Optional[dict]:
        """Update a memory entry's content, tags, or metadata."""
        # Verify memory exists
        memory_result = await self.session.get(Memory, memory_id)
        if not memory_result:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail=f"Memory {memory_id} not found")
        
        memory = memory_result
        
        # Only allow updating content, tags, and metadata; mode and created_at are immutable
        if "content" in data:
            memory.content = data["content"]
        if "tags" in data:
            memory.tags = data.get("tags")
        if "metadata" in data:
            memory.extra_data = data.get("metadata")
        
        # Note: mode and created_at are immutable
        
        self.session.add(memory)
        await self.session.flush()
        
        return {
            "id": memory.id,
            "bank_id": memory.bank_id,
            "content": memory.content,
            "mode": memory.mode,
            "tags": memory.tags,
            "metadata": memory.extra_data,
            "created_at": memory.created_at.isoformat(),
        }
