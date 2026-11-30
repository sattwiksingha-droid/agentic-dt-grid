"""Optional Gemini JSON client with no-key fallback support."""

import os


class GeminiClient:
    """Small abstraction around the Gemini API."""

    def __init__(self, model: str = "gemini-2.0-flash") -> None:
        """Initialize only; API access remains disabled without a key."""

        self.model = model
        self.api_key = os.getenv("GOOGLE_API_KEY")

    def is_available(self) -> bool:
        """Return whether Gemini credentials are configured."""

        return bool(self.api_key)

    def generate_json(self, prompt: str) -> str:
        """Generate JSON when configured, otherwise raise a controlled error."""

        if not self.api_key:
            raise RuntimeError("GOOGLE_API_KEY is not configured")
        try:
            from google import genai

            client = genai.Client(api_key=self.api_key)
            response = client.models.generate_content(model=self.model, contents=prompt)
            return response.text
        except ImportError as exc:
            raise RuntimeError("google-genai is not installed") from exc
