from google import genai
from google.genai import errors

from config import (
    GEMINI_API_KEY,
    PRIMARY_MODEL,
    FALLBACK_MODEL,
)


class GeminiClient:
    """Manage Gemini API requests with automatic model fallback."""

    RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}

    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)

        self.primary_model = PRIMARY_MODEL
        self.fallback_model = FALLBACK_MODEL

        self.last_used_model = None

    def generate_content(self, contents, config=None):
        """
        Generate a response using the primary model.

        Switch to the fallback model only for retryable API errors.
        """

        try:
            response = self.client.models.generate_content(
                model=self.primary_model,
                contents=contents,
                config=config,
            )

            self.last_used_model = self.primary_model
            return response

        except errors.APIError as exc:

            status_code = getattr(exc, "code", None)

            if status_code not in self.RETRYABLE_STATUS_CODES:
                raise

            print(
                f"\nPrimary model temporarily unavailable "
                f"(HTTP {status_code}). Switching to fallback..."
            )

            if self.fallback_model == self.primary_model:
                raise

            response = self.client.models.generate_content(
                model=self.fallback_model,
                contents=contents,
                config=config,
            )

            self.last_used_model = self.fallback_model

            print(f"Fallback model active: {self.fallback_model}")

            return response

    def close(self):
        """Close the underlying API client."""

        self.client.close()


# Shared client instance
gemini_client = GeminiClient()