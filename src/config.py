import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    openai_api_key: str = os.environ["OPENAI_API_KEY"]
    model_vision: str = os.getenv("OPENAI_MODEL_VISION", "gpt-4.1")
    model_text: str = os.getenv("OPENAI_MODEL_TEXT", "gpt-4.1-mini")

settings = Settings()