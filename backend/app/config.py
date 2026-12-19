"""Application settings loaded from the environment and local dotenv file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / '.env',
        env_file_encoding='utf-8',
        extra='ignore',
    )

    app_env: str = 'development'
    api_prefix: str = '/api/v1'
    frontend_origin: str = 'http://localhost:3000'
    cors_origins: str = 'http://localhost:5173,http://localhost:3000'

    database_url: str = ''
    supabase_url: str = ''
    supabase_publishable_key: str = ''
    supabase_secret_key: str = ''
    supabase_service_role_key: str = ''
    supabase_jwt_issuer: str = ''
    supabase_jwt_audience: str = 'authenticated'
    id_last4_hmac_key: str = ''
    supabase_storage_bucket: str = ''

    daraja_environment: str = 'sandbox'
    daraja_consumer_key: str = ''
    daraja_consumer_secret: str = ''
    daraja_shortcode: str = ''
    daraja_passkey: str = ''
    daraja_initiator_name: str = ''
    daraja_security_credential: str = ''
    daraja_stk_callback_url: str = ''
    daraja_b2c_result_url: str = ''
    daraja_b2c_timeout_url: str = ''

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(',') if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
