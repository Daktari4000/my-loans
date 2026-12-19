"""Application settings loaded from the environment and local dotenv file."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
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
    supabase_url: str = Field(
        default='',
        validation_alias=AliasChoices('SUPABASE_URL', 'NEXT_PUBLIC_SUPABASE_URL', 'VITE_SUPABASE_URL'),
    )
    supabase_publishable_key: str = Field(
        default='',
        validation_alias=AliasChoices(
            'SUPABASE_PUBLISHABLE_KEY',
            'NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY',
            'VITE_SUPABASE_PUBLISHABLE_KEY',
        ),
    )
    supabase_secret_key: str = ''
    supabase_service_role_key: str = Field(
        default='',
        validation_alias=AliasChoices('SUPABASE_SERVICE_ROLE_KEY', 'SUPABASE_SECRET_KEY'),
    )
    supabase_jwt_issuer: str = ''
    supabase_jwt_audience: str = 'authenticated'
    id_last4_hmac_key: str = ''
    supabase_storage_bucket: str = ''

    daraja_environment: str = 'sandbox'
    daraja_base_url: str = ''
    daraja_consumer_key: str = ''
    daraja_consumer_secret: str = ''
    daraja_shortcode: str = ''
    daraja_passkey: str = ''
    daraja_initiator_name: str = ''
    daraja_security_credential: str = ''
    daraja_stk_callback_url: str = ''
    daraja_callback_ip_allowlist: str = ''
    daraja_b2c_result_url: str = ''
    daraja_b2c_timeout_url: str = ''
    # B2C is never automatic. This flag only permits an explicit finance/admin
    # request after staging approval; it is disabled by default.
    daraja_b2c_admin_enabled: bool = False

    @property
    def resolved_daraja_base_url(self) -> str:
        """Resolve Daraja's host without ever falling back to a live host silently."""
        explicit = self.daraja_base_url.strip().rstrip('/')
        if explicit:
            return explicit
        environment = self.daraja_environment.strip().lower()
        if environment == 'sandbox':
            return 'https://sandbox.safaricom.co.ke'
        if environment == 'production':
            return 'https://api.safaricom.co.ke'
        raise ValueError('DARAJA_ENVIRONMENT must be sandbox or production')

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(',') if origin.strip()]

    @property
    def daraja_callback_ip_list(self) -> set[str]:
        return {item.strip() for item in self.daraja_callback_ip_allowlist.split(',') if item.strip()}

    @property
    def resolved_supabase_jwt_issuer(self) -> str:
        """Return the exact issuer expected from Supabase access tokens."""
        explicit = self.supabase_jwt_issuer.strip().rstrip('/')
        if explicit:
            return explicit
        if self.supabase_url.strip():
            return f'{self.supabase_url.strip().rstrip('/')}/auth/v1'
        return ''


@lru_cache
def get_settings() -> Settings:
    return Settings()
