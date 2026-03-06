"""Process content through OpenAI API."""

import os

from openai import OpenAI


class OpenAIProcessor:
    """Process text through an OpenAI chat completion."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        system_prompt: str | None = None,
    ):
        self.client = OpenAI(api_key=api_key or os.environ.get("OPENAI_API_KEY"))
        self.model = model or os.environ.get("OPENAI_MODEL", "gpt-5.2")
        self.system_prompt = system_prompt or "Process the user input and respond clearly and concisely."

    def process(self, content: str) -> str:
        """Send content to OpenAI and return the assistant reply."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": content},
            ],
        )
        return response.choices[0].message.content or ""
