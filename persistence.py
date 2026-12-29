from langgraph.graph import StateGraph, START, END
from typing import Literal, TypedDict
from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field
from langgraph.checkpoint.memory import InMemorySaver

model = ChatOllama(model="llama3.2", temperature=0.7)


class JokeState(TypedDict):
    topic: str
    joke: str
    explanation: str


def genrate_joke(state: JokeState):
    prompt = f"generate a joke on the topic {state['topic']}"
    response = model.invoke(prompt).content

    return {"joke": response}


def generate_explanation(state: JokeState):
    prompt = f"write an explanation for the joke - {state['joke']}"
    response = model.invoke(prompt).content
    return {"explanation": response}


graph = StateGraph(JokeState)

graph.add_node("generate_joke", genrate_joke)
graph.add_node("generate_explanation", generate_explanation)

graph.add_edge(START, "generate_joke")
graph.add_edge("generate_joke", "generate_explanation")
graph.add_edge("generate_explanation", END)

checkpointer = InMemorySaver()
workflow = graph.compile(checkpointer=checkpointer)

config = {"configurable": {"thread_id": "1"}}
config2 = {"configurable": {"thread_id": "2"}}

result = workflow.invoke({"topic": "pizza"}, config=config)
result3 = workflow.invoke({"topic": "banana"}, config=config2)
# print(result3)

result1 = workflow.get_state(config2)

print(result1)

history = list(workflow.get_state_history(config))
print(history)


# Time travel
workflow.get_state(
    {
        "configurable": {
            "thread_id": "1",
            "checkpoint_id": "1f2021a3-3d06-661b-bfff-c3cba04d30a8",
        }
    }
)

workflow.invoke(
    None,
    {
        "configurable": {
            "thread_id": "1",
            "checkpoint_id": "1f2021a3-3d06-661b-bfff-c3cba04d30a8",
        }
    },
)
