from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Multi-Agent Emergency Response System"
    authorities_sms_enabled: bool = False
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""
    team_member_1_phone: str = ""
    team_member_2_phone: str = ""
    team_member_3_phone: str = ""
    team_member_4_phone: str = ""
    default_location: str = "Metro Station Gate 2"
    evidence_dir: str = "storage/evidence"
    upload_dir: str = "storage/uploads"
    dashboard_title: str = "CrowdShield Command Dashboard"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
