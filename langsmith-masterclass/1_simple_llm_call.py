import os
from dotenv import load_dotenv

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama

# load_dotenv()
from pathlib import Path

env_path = Path(__file__).resolve().parent.parent / ".env"

loaded = load_dotenv(env_path, override=True)


prompt = PromptTemplate.from_template("{question}")

model = ChatOllama(
    model="llama3.2",
    temperature=0.7
)

parser = StrOutputParser()

chain = prompt | model | parser

result = chain.invoke({
    "question": "how to woke up early in the winter morning"
})

print(result)