import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.context import ChatContext
from app.core import database
from app.db import memories, messages
from app.services.idols import get_idol

KOREA = ZoneInfo("Asia/Seoul")


def history(connection: sqlite3.Connection, user_id: int, idol_number: int):
    get_idol(connection, idol_number)
    return [dict(row) for row in messages.history(connection, user_id, idol_number)]


def send_message(connection: sqlite3.Connection, user_id: int, idol_number: int, content: str, agent):
    profile = get_idol(connection, idol_number)
    previous = messages.history(connection, user_id, idol_number, limit=10)
    memory_rows = memories.list_for_idol(connection, user_id, idol_number)
    now = datetime.now(KOREA).isoformat(timespec="seconds")
    context = ChatContext(
        user_id=user_id, idol_number=idol_number, database_path=database.DATABASE_PATH,
        project_dir=database.PROJECT_DIR, profile=profile,
        memories=[row["content"] for row in memory_rows], now=now,
    )
    conversation = [HumanMessage(content=row["content"]) if row["role"] == "user"
                    else AIMessage(content=row["content"]) for row in previous]
    conversation.append(HumanMessage(content=content))
    result = agent.invoke({"messages": conversation}, context=context)
    if context.photo_error:
        raise HTTPException(status_code=502, detail="사진 생성에 실패했습니다.")
    reply = result["messages"][-1].text
    created_at = datetime.now(KOREA).isoformat(timespec="seconds")
    message_id = messages.save_exchange(connection, user_id, idol_number, content, reply, context.photo_url, created_at)
    return {"message_id": message_id, "reply": reply, "photo_url": context.photo_url, "created_at": created_at}
