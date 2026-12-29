import operator

from langgraph.graph import StateGraph, START, END, add_messages
from typing import Literal, TypedDict, Annotated
from langchain_ollama import ChatOllama
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage
from pydantic import BaseModel, Field
from langgraph.checkpoint.memory import MemorySaver


model = ChatOllama(model="llama3.2", temperature=0.7)


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def chat_node(state: ChatState):
    # take user query from state
    messages = state["messages"]
    response = model.invoke(messages)
    return {"messages": [response]}


# checkpointer = MemorySaver()
graph = StateGraph(ChatState)

graph.add_node("chat_node", chat_node)

graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)

chat_bot = graph.compile()
# result = chat_bot.invoke(
#     {"messages": [HumanMessage(content="What is the capital of india")]}
# )
# print(result)
thread_id = "1"
while True:
    user_message = input("Type here :")
    print("User:", user_message)
    if user_message.strip().lower() in ["exit", "quit", "bye", "ok"]:
        break
    config = {"configurable": {"thread_id": thread_id}}
    response = chat_bot.invoke(
        {"messages": [HumanMessage(content=user_message)]}, config=config
    )
    print("AI", response["messages"][-1].content)

# # Visualize workflow
# png_data = chat_bot.get_graph().draw_mermaid_png()

# with open("chat_bot.png", "wb") as file:
#     file.write(png_data)

# print("\nWorkflow image generated successfully!")
