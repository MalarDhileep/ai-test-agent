"""Lets DeepEval use Groq as its judge LLM instead of OpenAI."""
import os

from deepeval.models import DeepEvalBaseLLM
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()


class GroqJudge(DeepEvalBaseLLM):
    def __init__(self):
        self.model = ChatGroq(model=os.getenv("JUDGE_MODEL") or os.getenv("GROQ_MODEL"), temperature=0)

    def load_model(self):
        return self.model

    def generate(self, prompt: str, schema=None):
        if schema is not None:
            return self.model.with_structured_output(schema).invoke(prompt)
        return self.model.invoke(prompt).content

    async def a_generate(self, prompt: str, schema=None):
        if schema is not None:
            return await self.model.with_structured_output(schema).ainvoke(prompt)
        return (await self.model.ainvoke(prompt)).content

    def get_model_name(self):
        return f"groq/{self.model.model_name}"
