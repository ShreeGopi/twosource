from app.core.config import Settings
from app.services.repository import InMemoryRepository, create_repository
from app.services.supabase_repository import SupabaseRepository


def test_repository_factory_uses_memory_without_supabase_env() -> None:
    config = Settings(supabase_url=None, supabase_service_role_key=None)

    repository = create_repository(config)

    assert isinstance(repository, InMemoryRepository)


def test_repository_factory_logs_loud_memory_warning(caplog) -> None:  # type: ignore[no-untyped-def]
    config = Settings(supabase_url=None, supabase_service_role_key=None)

    create_repository(config)

    assert "WARNING: TWOSOURCE is running with InMemoryRepository" in caplog.text
    assert "Data will be lost on backend restart" in caplog.text


def test_repository_factory_uses_supabase_with_env() -> None:
    config = Settings(
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="service-role-key",
    )

    repository = create_repository(config)

    assert isinstance(repository, SupabaseRepository)


def test_repository_factory_does_not_log_service_key(caplog) -> None:  # type: ignore[no-untyped-def]
    config = Settings(
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="secret-value-that-must-not-appear",
    )

    create_repository(config)

    assert "secret-value-that-must-not-appear" not in caplog.text
