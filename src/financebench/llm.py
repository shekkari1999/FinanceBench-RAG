"""OpenAI client, model choice and prices."""
from dotenv import load_dotenv
from openai import OpenAI

from financebench.data import ROOT

load_dotenv(ROOT / ".env")
client = OpenAI(max_retries=8)  # the SDK backs off and retries on rate limits

MODEL = "gpt-6.2-sol"  # the same model and effort for every system, so results are comparable
EFFORT = "medium"
JUDGE_MODEL = "gpt-5.5"  # not the answering model, so it never grades itself
EMBED_MODEL = "text-embedding-3-large"

# $ per 1M tokens: (input, cached input, output)
PRICE = (2.0, 0.10, 10.0)
PRICE_LONG = (4.0, 0.20, 15.0)  # prompts over 272K tokens
EMBED_PRICE = 0.13


def llm_cost(tokens_in: int, cached: int, tokens_out: int) -> float:
    p_in, p_cached, p_out = PRICE_LONG if tokens_in > 272_000 else PRICE
    return ((tokens_in - cached) * p_in + cached * p_cached + tokens_out * p_out) / 1e6


def embed(texts: list[str]) -> tuple[list[list[float]], float]:
    """Returns (vectors, cost in $)."""
    r = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [d.embedding for d in r.data], r.usage.total_tokens * EMBED_PRICE / 1e6
