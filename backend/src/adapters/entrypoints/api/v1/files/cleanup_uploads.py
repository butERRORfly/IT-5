from backend.src.adapters.entrypoints.api.v1.dependencies import get_registration_storage
from backend.src.application.services.cleanup_uploads import cleanup_expired_uploads


def main() -> None:
    removed = cleanup_expired_uploads(get_registration_storage())
    print(f"Удалено просроченных загрузок: {removed}")


if __name__ == "__main__":
    main()
