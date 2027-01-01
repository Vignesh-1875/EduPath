from app.config import Settings


def test_comma_separated_cors_origins_are_parsed():
    settings = Settings(
        frontend_origins="https://app.example.com, http://localhost:5173",
        _env_file=None,
    )
    assert settings.frontend_origins == [
        "https://app.example.com",
        "http://localhost:5173",
    ]
