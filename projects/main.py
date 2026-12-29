import asyncio

from datetime import datetime, timezone
from bson import ObjectId

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from langchain_core.messages import HumanMessage, AIMessage

from database import (
    client,
    conversations_collection,
    messages_collection
)

from graph import chat_bot


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class ChatRequest(BaseModel):
    conversation_id: str
    message: str


@app.on_event("startup")
async def startup():

    await conversations_collection.create_index(
        [("user_id", 1), ("updated_at", -1)]
    )

    await messages_collection.create_index(
        [("conversation_id", 1), ("created_at", 1)]
    )


@app.on_event("shutdown")
async def shutdown():

    await client.close()


# 1. Create conversation

@app.post("/conversations")
async def create_conversation():

    now = datetime.now(timezone.utc)

    conversation = {
        "user_id": "demo-user",
        "title": "New Chat",
        "created_at": now,
        "updated_at": now
    }

    result = await conversations_collection.insert_one(
        conversation
    )

    return {
        "conversation_id": str(result.inserted_id),
        "title": conversation["title"]
    }


# 2. Get all conversations

@app.get("/conversations")
async def get_conversations():

    cursor = conversations_collection.find(
        {"user_id": "demo-user"}
    ).sort("updated_at", -1)

    conversations = await cursor.to_list(length=100)

    return [
        {
            "id": str(item["_id"]),
            "title": item["title"],
            "created_at": item["created_at"]
        }
        for item in conversations
    ]


# 3. Get messages of a conversation

@app.get("/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: str):

    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(400, "Invalid conversation ID")

    conversation = await conversations_collection.find_one({
        "_id": ObjectId(conversation_id),
        "user_id": "demo-user"
    })

    if not conversation:
        raise HTTPException(404, "Conversation not found")

    cursor = messages_collection.find({
        "conversation_id": conversation_id,
        "user_id": "demo-user"
    }).sort("created_at", 1)

    messages = await cursor.to_list(length=1000)

    return [
        {
            "id": str(item["_id"]),
            "role": item["role"],
            "content": item["content"],
            "created_at": item["created_at"]
        }
        for item in messages
    ]


# 4. Send message and get AI response

@app.post("/chat")
async def chat(request: ChatRequest):

    conversation_id = request.conversation_id

    if not ObjectId.is_valid(conversation_id):
        raise HTTPException(400, "Invalid conversation ID")

    conversation = await conversations_collection.find_one({
        "_id": ObjectId(conversation_id),
        "user_id": "demo-user"
    })

    if not conversation:
        raise HTTPException(404, "Conversation not found")

    now = datetime.now(timezone.utc)

    # Store human message in MongoDB

    human_message = {
        "conversation_id": conversation_id,
        "user_id": "demo-user",
        "role": "human",
        "content": request.message,
        "created_at": now
    }

    await messages_collection.insert_one(human_message)

    # Fetch previous conversation history

    cursor = messages_collection.find({
        "conversation_id": conversation_id,
        "user_id": "demo-user"
    }).sort("created_at", 1)

    history = await cursor.to_list(length=1000)

    # Convert MongoDB messages into LangChain messages

    chat_history = []

    for item in history:

        if item["role"] == "human":
            chat_history.append(
                HumanMessage(content=item["content"])
            )

        elif item["role"] == "ai":
            chat_history.append(
                AIMessage(content=item["content"])
            )

    # Invoke LangGraph

    result = await asyncio.to_thread(
        chat_bot.invoke,
        {"messages": chat_history}
    )

    ai_response = result["messages"][-1].content

    # Store AI response in MongoDB

    ai_message = {
        "conversation_id": conversation_id,
        "user_id": "demo-user",
        "role": "ai",
        "content": ai_response,
        "created_at": datetime.now(timezone.utc)
    }

    await messages_collection.insert_one(ai_message)

    # Update conversation

    update_data = {
        "updated_at": datetime.now(timezone.utc)
    }

    if conversation["title"] == "New Chat":
        update_data["title"] = request.message[:50]

    await conversations_collection.update_one(
        {"_id": ObjectId(conversation_id)},
        {"$set": update_data}
    )

    return {
        "conversation_id": conversation_id,
        "human_message": request.message,
        "ai_response": ai_response
    }