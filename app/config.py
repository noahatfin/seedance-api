from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    redis_url: str = "redis://localhost:6379/0"
    api_secret_key: str = "change-me-in-production"
    admin_api_key: str = "admin-secret-key"
    jimeng_accounts: str = "[]"
    browser_pool_size: int = 3
    task_timeout: int = 300

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
