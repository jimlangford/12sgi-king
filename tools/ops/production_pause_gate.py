"""Read the Studio owner pause flag and fail closed if its config path is unavailable."""

from pathlib import Path

STUDIO_RELATIVE_CONFIG = Path(
    "Documents", "Claude", "Projects", "Video System elementLOTUS", "config"
)


def production_paused(home=None):
    """Return True for an active pause or when the canonical Studio config cannot be read."""
    root = Path(home) if home is not None else Path.home()
    config = root / STUDIO_RELATIVE_CONFIG
    try:
        if not config.is_dir():
            return True
        (config / "production_pause.flag").stat()
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return True


if __name__ == "__main__":
    print("true" if production_paused() else "false")
