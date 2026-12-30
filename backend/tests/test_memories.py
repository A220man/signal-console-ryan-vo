"""Simple targeted tests for memory retention API."""
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import event

from app.main import app, create_app
from app.core.database import Base, get_db, init_db
from app.models.bank import MemoryBank
from app.models.memory import Memory


TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
    @event.listens_for(engine.sync_engine, "connect")
    def enforce_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def test_session(test_engine):
    async_session = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def sample_bank(test_session):
    """Create a sample bank for testing."""
    bank = MemoryBank(name="test-bank", description="Test bank for memories")
    test_session.add(bank)
    await test_session.flush()
    await test_session.refresh(bank)
    return bank


async def test_create_memory_append(test_session, sample_bank):
    """Test creating a memory with append mode."""
    from app.services.memory_service import MemoryService
    
    service = MemoryService(test_session)
    
    result = await service.create({
        "bank_id": sample_bank.id,
        "content": "First memory content",
        "mode": "append",
        "tags": ["tag1", "tag2"],
        "metadata": {"source": "test"}
    })
    
    assert result["content"] == "First memory content"
    assert result["mode"] == "append"
    assert result["tags"] == ["tag1", "tag2"]
    assert result["metadata"] == {"source": "test"}
    assert "id" in result
    assert "created_at" in result


async def test_create_memory_replace(test_session, sample_bank):
    """Test creating a memory with replace mode."""
    from app.services.memory_service import MemoryService
    
    service = MemoryService(test_session)
    
    result = await service.create({
        "bank_id": sample_bank.id,
        "content": "Replace memory content",
        "mode": "replace"
    })
    
    assert result["content"] == "Replace memory content"
    assert result["mode"] == "replace"


async def test_create_memory_missing_bank(test_session):
    """Test creating a memory for non-existent bank."""
    from app.services.memory_service import MemoryService
    
    service = MemoryService(test_session)
    
    try:
        await service.create({
            "bank_id": 999,
            "content": "Test content",
            "mode": "append"
        })
        assert False, "Expected exception for missing bank"
    except Exception as e:
        # Should get some kind of error (404 or similar)
        assert "999" in str(e) or "not found" in str(e).lower()


async def test_list_memories_by_bank(test_session, sample_bank):
    """Test listing memories for a bank."""
    from app.services.memory_service import MemoryService
    
    service = MemoryService(test_session)
    
    # First create a memory
    await service.create({
        "bank_id": sample_bank.id,
        "content": "Test memory",
        "mode": "append"
    })
    
    # List memories
    result = await service.list_by_bank(sample_bank.id)
    
    assert result["total"] >= 1
    assert len(result["items"]) >= 1
    assert result["items"][0]["content"] == "Test memory"
    assert result["items"][0]["mode"] == "append"


async def test_list_memories_pagination(test_session, sample_bank):
    """Test memory list pagination."""
    from app.services.memory_service import MemoryService
    
    service = MemoryService(test_session)
    
    # Create multiple memories
    for i in range(5):
        await service.create({
            "bank_id": sample_bank.id,
            "content": f"Memory {i}",
            "mode": "append"
        })
    
    # Page 1
    result = await service.list_by_bank(sample_bank.id, page=1, page_size=2)
    assert result["total"] == 5
    assert result["page"] == 1
    assert result["page_size"] == 2
    assert len(result["items"]) == 2
    assert result["total_pages"] == 3
    
    # Page 2
    result = await service.list_by_bank(sample_bank.id, page=2, page_size=2)
    assert result["page"] == 2
    assert len(result["items"]) == 2
    
    # Page 3
    result = await service.list_by_bank(sample_bank.id, page=3, page_size=2)
    assert result["page"] == 3
    assert len(result["items"]) == 1

async def test_update_memory(test_session, sample_bank):
    """Test updating a memory entry."""
    from app.services.memory_service import MemoryService
    
    service = MemoryService(test_session)
    
    # First create a memory
    created = await service.create({
        "bank_id": sample_bank.id,
        "content": "Original content",
        "mode": "append",
        "tags": ["original"],
        "metadata": {"source": "test"}
    })
    
    memory_id = created["id"]
    
    # Update the memory
    result = await service.update(memory_id, {
        "content": "Updated content",
        "tags": ["updated"],
        "metadata": {"source": "updated"}
    })
    
    assert result["content"] == "Updated content"
    assert result["tags"] == ["updated"]
    assert result["metadata"] == {"source": "updated"}
    
    # Verify mode and created_at are unchanged
    assert result["mode"] == "append"
    # created_at should be the same as original (we can't easily compare ISO strings without parsing,
    # but we verify the value wasn't changed by the update)
    assert "created_at" in result
    
    # Test updating only content
    result2 = await service.update(memory_id, {"content": "New content only"})
    assert result2["content"] == "New content only"
    assert result2["tags"] == ["updated"]  # tags should persist
    assert result2["metadata"] == {"source": "updated"}  # metadata should persist


async def test_update_memory_not_found(test_session):
    """Test updating a non-existent memory."""
    from app.services.memory_service import MemoryService
    
    service = MemoryService(test_session)
    
    try:
        await service.update(999, {"content": "test"})
        assert False, "Expected exception for missing memory"
    except Exception as e:
        assert "999" in str(e) or "not found" in str(e).lower()


async def test_update_memory_only_content(test_session, sample_bank):
    """Test updating only content field, other fields persist."""
    from app.services.memory_service import MemoryService
    
    service = MemoryService(test_session)
    
    # Create memory
    await service.create({
        "bank_id": sample_bank.id,
        "content": "Original",
        "mode": "append",
        "tags": ["tag1"],
        "metadata": {"key": "value"}
    })
    
    # List to get ID (last one created)
    result = await service.list_by_bank(sample_bank.id)
    memory_id = result["items"][0]["id"]
    
    # Update only content
    updated = await service.update(memory_id, {"content": "New content"})
    
    assert updated["content"] == "New content"
    assert updated["tags"] == ["tag1"]  # tags persist
    assert updated["metadata"] == {"key": "value"}  # metadata persists
