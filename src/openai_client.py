from openai import OpenAI
from src.config import settings

client = OpenAI(api_key=settings.openai_api_key)