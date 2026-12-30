from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.memory_service import MemoryService


router = APIRouter(prefix="/api/v1/memories", tags=["memories"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_memory(
    data: dict,
    db: AsyncSession = Depends(get_db),
):
    """Create a new memory entry with append/replace mode."""
    service = MemoryService(db)
    return await service.create(data)


@router.get("", status_code=status.HTTP_200_OK)
async def list_memories(
    bank_id: int = 0,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """List memories for a bank with pagination."""
    service = MemoryService(db)
    if bank_id > 0:
        return await service.list_by_bank(bank_id, page, page_size)
    
    # List all memories without bank filter
    from app.models.memory import Memory
    from sqlalchemy import select, func
    
    count_result = await db.execute(select(func.count()).select_from(Memory))
    total = count_result.scalar()
    
    offset = (page - 1) * page_size
    result = await db.execute(
        select(Memory).order_by(Memory.created_at.desc()).offset(offset).limit(page_size)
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

@router.patch("/{memory_id}", status_code=status.HTTP_200_OK)
async def update_memory(
    memory_id: int,
    data: dict,
    db: AsyncSession = Depends(get_db),
):
    """Update a memory entry's content, tags, or metadata."""
    service = MemoryService(db)
    return await service.update(memory_id, data)
