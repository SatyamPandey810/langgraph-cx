from typing import TypedDict, Annotated

from langgraph.graph import StateGraph, START, END, add_messages

from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    AIMessage
)

from langchain_ollama import ChatOllama


model = ChatOllama(
    model="llama3.2",
    temperature=0.7
)


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def chat_node(state: ChatState):

    messages = state["messages"]

    response = model.invoke(messages)

    return {
        "messages": [response]
    }


graph = StateGraph(ChatState)

graph.add_node("chat_node", chat_node)

graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)

chat_bot = graph.compile()