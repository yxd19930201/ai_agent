import os
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

class ConfigMeta(type):
    @property
    def OPENAI_API_KEY(cls) -> str:
        return os.getenv("OPENAI_API_KEY", "")

    @property
    def MODEL_NAME(cls) -> str:
        return os.getenv("MODEL_NAME", "gpt-3.5-turbo")

    @property
    def DEEPSEEK_API_KEY(cls) -> str:
        return os.getenv("DEEPSEEK_API_KEY", "")

    @property
    def DEEPSEEK_MODEL_NAME(cls) -> str:
        return os.getenv("DEEPSEEK_MODEL_NAME", "deepseek-chat")

    @property
    def DEEPSEEK_BASE_URL(cls) -> str:
        return os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")

    @property
    def TEMPERATURE(cls) -> float:
        return float(os.getenv("TEMPERATURE", "0.7"))

    @property
    def MAX_TOKENS(cls) -> int:
        return int(os.getenv("MAX_TOKENS", "1000"))

    @property
    def AI_PROVIDER(cls) -> str:
        return os.getenv("AI_PROVIDER", "openai")


class Config(metaclass=ConfigMeta):
    """Runtime configuration read from environment variables."""

    @classmethod
    def validate(cls):
        if cls.AI_PROVIDER == "openai":
            if not cls.OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY is required in environment variables when using OpenAI provider")
        elif cls.AI_PROVIDER == "deepseek":
            if not cls.DEEPSEEK_API_KEY:
                raise ValueError("DEEPSEEK_API_KEY is required in environment variables when using DeepSeek provider")
        else:
            raise ValueError("Invalid AI_PROVIDER. Must be either 'openai' or 'deepseek'")