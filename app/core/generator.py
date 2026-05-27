"""Claude-backed answer generation.

Constructs a grounded prompt from retrieved chunks and delegates generation
to the Anthropic async client. The system prompt instructs the model to stay
within the provided context — keeping answers factual and auditable.
"""

from __future__ import annotations

import anthropic

from app.config import settings

_client: anthropic.AsyncAnthropic | None = None

_SYSTEM = """\
You are a precise, helpful assistant that answers questions using only the \
provided context passages. Cite evidence from the context when possible. \
If the context does not contain enough information to answer the question, \
say so explicitly — do not invent facts."""


def _get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


async def generate_answer(question: str, chunks: list[dict]) -> str:
    """Generate a grounded answer using *chunks* as context."""
    context = "\n\n---\n\n".join(
        f"[{c['filename']} chunk {c['chunk_index']}]\n{c['content']}"
        for c in chunks
    )

    message = await _get_client().messages.create(
        model=settings.claude_model,
        max_tokens=settings.max_tokens,
        system=_SYSTEM,
        messages=[
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {question}",
            }
        ],
    )

    return message.content[0].text
