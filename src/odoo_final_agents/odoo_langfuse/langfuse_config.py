import os 
import sys
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv
load_dotenv()


@dataclass
class LangfuseConfig:
    """ 
    Langfuse-specific configuration
    """

    public_key: Optional[str] = None
    secret_key: Optional[str] = None
    base_url: str = "https://cloud.langfuse.com"
    environment: str = "development"
    release: Optional[str] = None
    debug: bool = False
    tracing_enabled: bool = True
    sample_rate: float = 1.0
    flush_at: int = 512
    flush_interval: float = 5.0

    @classmethod
    def from_env(cls) -> "LangfuseConfig":
        """Load configuration from environment variables"""

        return cls(
            public_key = os.getenv("LANGFUSE_PUBLIC_KEY"),
            secret_key = os.getenv("LANGFUSE_SECRET_KEY"),
            base_url = os.getenv("LANGFUSE_BASE_URL", "https://cloud.langfuse.com"),
            environment = os.getenv("LANGFUSE_ENVIRONMENT", "development"),
            release = os.getenv("APP_VERSION", "0.0.1"),
            debug = os.getenv("LANGFUSE_DEBUG", "false").lower() == "true",
            tracing_enabled = os.getenv("LANGFUSE_ENBLED", "true").lower() == "true",
            sample_rate = float(os.getenv("LANGFUSE_SAMPLE_RATE", "1.0")),
            flush_at = int(os.getenv("LANGFUSE_FLUSH_AT", "512")),
            flush_interval = float(os.getenv("LANGFUSH_FLUSH_INTERVAL", "5.0"))
        )

@dataclass
class AppConfig:
    """Application-wide Configuration"""
    app_name: str = "my_app"
    app_version: str = "1.0.0"
    environment: str = "devlopment"
    debug: bool = False
    langfuse: LangfuseConfig = None

    def __post_init__(self):
        if self.langfuse is None:
            self.langfuse = LangfuseConfig.from_env()

    @classmethod
    def from_env(cls) -> "AppConfig":
        """load full configuration from environment"""

        return cls(
            app_name = os.getenv("APP_NAME", "my_app"),
            app_version = os.getenv("APP_VERSION", "1.0.0"),
            environment = os.getenv("ENVIRONMENT", "development"),
            debug = os.getenv("DEBUG", "false").lower() == "true",
            langfuse = LangfuseConfig.from_env(),
        )

config = AppConfig.from_env()