import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.context import ChatContext
from app.core import database
from app.db import memories, messages, photos
from app.services.idols import get_idol

KOREA = ZoneInfo("Asia/Seoul")
PHOTO_TERMS = ("사진", "이미지", "그림", "포토", "셀카", "화보", "photo")
PHOTO_ACTIONS = ("보내", "그려", "만들", "찍어", "생성", "부탁", "보여")
PHOTO_LIMIT_REPLY = "오늘 보낼 수 있는 사진 세 장을 모두 사용했어요. 내일 다시 요청해 주세요."
PHOTO_NOT_SENT_REPLY = "이번 요청에서는 사진을 보내지 못했어요. 사진이 첨부되지 않았습니다."


def is_photo_request(content: str) -> bool:
    text = content.casefold()
    return any(term in text for term in PHOTO_TERMS) and any(action in text for action in PHOTO_ACTIONS)


def claims_photo_sent(reply: str) -> bool:
    text = reply.casefold()
    has_photo = any(term in text for term in PHOTO_TERMS)
    has_success_claim = any(verb in text for verb in ("보냈", "만들었", "완성했", "준비했", "그렸"))
    return has_photo and has_success_claim


def is_photo_refusal(reply: str) -> bool:
    text = reply.casefold()
    return any(phrase in text for phrase in (
        "수 없", "못 해", "못하", "하지 않을", "않겠", "만들지 않", "보내지 않", "거절", "허용되지",
    ))


def history(connection: sqlite3.Connection, user_id: int, idol_number: int):
    get_idol(connection, idol_number)
    return [dict(row) for row in messages.history(connection, user_id, idol_number)]


def send_message(connection: sqlite3.Connection, user_id: int, idol_number: int, content: str, agent):
    profile = get_idol(connection, idol_number)
    photo_request = is_photo_request(content)
    previous = messages.history(connection, user_id, idol_number, limit=10)
    memory_rows = memories.list_for_idol(connection, user_id, idol_number)
    current = datetime.now(KOREA)
    now = current.isoformat(timespec="seconds")
    today = current.date().isoformat()

    if photo_request and photos.count_for_day(connection, user_id, today, int(current.timestamp())) >= 3:
        reply = PHOTO_LIMIT_REPLY
        created_at = datetime.now(KOREA).isoformat(timespec="seconds")
        message_id = messages.save_exchange(connection, user_id, idol_number, content, reply, None, created_at)
        return {"message_id": message_id, "reply": reply, "photo_url": None, "created_at": created_at}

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
    if context.photo_limit_reached:
        reply = PHOTO_LIMIT_REPLY
    elif context.photo_url is None and (photo_request or claims_photo_sent(reply)) and not is_photo_refusal(reply):
        reply = PHOTO_NOT_SENT_REPLY
    created_at = datetime.now(KOREA).isoformat(timespec="seconds")
    message_id = messages.save_exchange(connection, user_id, idol_number, content, reply, context.photo_url, created_at)
    return {"message_id": message_id, "reply": reply, "photo_url": context.photo_url, "created_at": created_at}
