from dotenv import load_dotenv
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama
import os

os.environ["LANGCHAIN_PROJECT"] = "Sequential LLM App"


load_dotenv()

prompt1 = PromptTemplate(
    template="Generate a detailed report on {topic}", input_variables=["topic"]
)

prompt2 = PromptTemplate(
    template="Generate a 5 pointer summary from the following text \n {text}",
    input_variables=["text"],
)


model = ChatOllama(model="llama3.2", temperature=0.7)

parser = StrOutputParser()

chain = prompt1 | model | parser | prompt2 | model | parser

config = {
    'run_name':"makdi manayi",
    "tags": ["llm app", "report generation", "summarization"],
    "metadata": {"model": "llama3.2", "model_temp": 0.7, "parser": "stroutputparser"},
}

result = chain.invoke({"topic": "Unemployment in India"}, config=config)
print(result)
