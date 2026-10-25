"""
LLM Configuration for CrewAI agents using Groq Cloud.
"""
import os
from dotenv import load_dotenv
from crewai import LLM

load_dotenv()


def get_llm():
    api_key = os.getenv("GROQ_API_KEY", "")
    model = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")

    # If user hasn't set real key yet, we still construct the LLM object cleanly
    # crewai accepts model="groq/..."
    model_name = f"groq/{model}" if not model.startswith("groq/") else model
    return LLM(
        model=model_name,
        api_key=api_key or "gsk_placeholder_until_user_sets_env",
        temperature=0.2,
    )
