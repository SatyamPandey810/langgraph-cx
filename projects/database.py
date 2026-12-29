
from pymongo import AsyncMongoClient

MONGO_URI = "mongodb://admin:pass@localhost:27017/chat-bot?authSource=admin&retryWrites=false"

client = AsyncMongoClient(MONGO_URI)

# Database
db = client["ai_chatbot"]

# Collections
conversations_collection = db["conversations"]
messages_collection = db["messages"]
