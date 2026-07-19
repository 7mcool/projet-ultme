"""Acces base du bot (async SQLAlchemy) + helpers CRUD."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import settings
from .models import ActionLog, Base, Conversation, ErrorLog, Message, User, utcnow

engine = create_async_engine(settings.database_url, echo=False, future=True)
Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_or_create_user(tg_user) -> User:
    async with Session() as s:
        u = await s.get(User, tg_user.id)
        if u is None:
            u = User(
                telegram_id=tg_user.id,
                username=tg_user.username,
                first_name=tg_user.first_name,
            )
            s.add(u)
        else:
            u.username = tg_user.username
            u.first_name = tg_user.first_name
            u.last_active = utcnow()
        await s.commit()
        await s.refresh(u)
        return u


async def get_user(user_id: int) -> User | None:
    async with Session() as s:
        return await s.get(User, user_id)


async def update_user(user_id: int, **fields) -> None:
    async with Session() as s:
        await s.execute(update(User).where(User.telegram_id == user_id).values(**fields))
        await s.commit()


async def active_conversation(user_id: int) -> Conversation:
    """Retourne la conversation active de l'utilisateur, en cree une sinon."""
    async with Session() as s:
        row = await s.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id, Conversation.active.is_(True))
            .order_by(Conversation.id.desc())
            .limit(1)
        )
        conv = row.scalar_one_or_none()
        if conv is None:
            conv = Conversation(user_id=user_id, title="Discussion")
            s.add(conv)
            await s.commit()
            await s.refresh(conv)
        return conv


async def new_conversation(user_id: int) -> Conversation:
    async with Session() as s:
        await s.execute(
            update(Conversation)
            .where(Conversation.user_id == user_id, Conversation.active.is_(True))
            .values(active=False)
        )
        conv = Conversation(user_id=user_id, title="Discussion")
        s.add(conv)
        await s.commit()
        await s.refresh(conv)
        return conv


async def add_message(conversation_id: int, role: str, content: str) -> None:
    async with Session() as s:
        s.add(Message(conversation_id=conversation_id, role=role, content=content))
        await s.commit()


async def recent_messages(conversation_id: int, limit: int) -> list[Message]:
    async with Session() as s:
        rows = await s.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id.desc())
            .limit(limit)
        )
        return list(reversed(rows.scalars().all()))


async def list_conversations(user_id: int, limit: int = 10) -> list[Conversation]:
    async with Session() as s:
        rows = await s.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.id.desc())
            .limit(limit)
        )
        return list(rows.scalars().all())


async def clear_history(user_id: int) -> None:
    async with Session() as s:
        convs = await s.execute(select(Conversation.id).where(Conversation.user_id == user_id))
        ids = [c for (c,) in convs.all()]
        if ids:
            await s.execute(delete(Message).where(Message.conversation_id.in_(ids)))
            await s.execute(delete(Conversation).where(Conversation.id.in_(ids)))
        await s.commit()


async def bump_message_count(user_id: int) -> None:
    async with Session() as s:
        await s.execute(
            update(User)
            .where(User.telegram_id == user_id)
            .values(messages_count=User.messages_count + 1, last_active=utcnow())
        )
        await s.commit()


async def log_action(user_id: int, action: str, detail: str = "") -> None:
    async with Session() as s:
        s.add(ActionLog(user_id=user_id, action=action, detail=detail[:2000]))
        await s.commit()


async def log_error(where: str, detail: str) -> None:
    async with Session() as s:
        s.add(ErrorLog(where=where, detail=detail[:2000]))
        await s.commit()


async def admin_stats() -> dict:
    async with Session() as s:
        total = (await s.execute(select(func.count()).select_from(User))).scalar_one()
        blocked = (await s.execute(select(func.count()).select_from(User).where(User.is_blocked.is_(True)))).scalar_one()
        msgs = (await s.execute(select(func.coalesce(func.sum(User.messages_count), 0)))).scalar_one()
        active = (
            await s.execute(
                select(func.count()).select_from(User).where(
                    User.last_active >= datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
                )
            )
        ).scalar_one()
        return {"users": total, "blocked": blocked, "messages": msgs, "active_today": active}


async def recent_errors(limit: int = 8) -> list[ErrorLog]:
    async with Session() as s:
        rows = await s.execute(select(ErrorLog).order_by(ErrorLog.id.desc()).limit(limit))
        return list(rows.scalars().all())
