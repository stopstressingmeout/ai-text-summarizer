from app.config import Settings


def test_cors_origins_are_split_and_cleaned():
    config = Settings(cors_origins=" https://a.example.com/ ,https://b.example.com,, ")

    assert config.cors_origin_list == [
        "https://a.example.com",
        "https://b.example.com",
    ]


def test_default_cors_origins_allow_local_development():
    default = Settings.model_fields["cors_origins"].default

    assert "http://localhost:5173" in default
    assert "http://127.0.0.1:5173" in default


def test_empty_cors_origins_allow_nobody():
    assert Settings(cors_origins="").cors_origin_list == []