"""Initialize database with test data"""
import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.models import Base, User
from app.security import hash_password

async def init_db():
    """Create tables and add test user"""
    # Use SQLite for easy testing
    DATABASE_URL = "sqlite+aiosqlite:///test.db"

    engine = create_async_engine(
        DATABASE_URL,
        echo=True,
        future=True,
    )

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create async session
    async_session = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    # Add test user
    async with async_session() as session:
        from sqlalchemy.future import select

        # Check if user exists
        stmt = select(User).where(User.email == "test@example.com")
        result = await session.execute(stmt)
        existing_user = result.scalar_one_or_none()

        if not existing_user:
            test_user = User(
                email="test@example.com",
                username="testuser",
                hashed_password=hash_password("TestPassword123!"),
                is_active=True,
                is_admin=True,
            )
            session.add(test_user)
            await session.commit()
            print("✓ Test user created: test@example.com / TestPassword123!")
        else:
            print("✓ Test user already exists")

    await engine.dispose()
    print("✓ Database initialized")

if __name__ == "__main__":
    asyncio.run(init_db())
