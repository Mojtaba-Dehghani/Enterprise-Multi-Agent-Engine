"""App Builder Assistant API — REST server for UI/element agents."""
import argparse

import settings
from api.app import app
from core.agent_logging import setup_agent_logging
from core.server_runner import run_uvicorn

__all__ = ["app"]

DEFAULT_HOST = settings.HOST
DEFAULT_PORT = settings.PORT


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run App Builder Assistant API")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Bind host (default: {DEFAULT_HOST})")
    parser.add_argument("-p", "--port", type=int, default=DEFAULT_PORT, help=f"Bind port (default: {DEFAULT_PORT})")
    parser.add_argument("--reload", action="store_true", help="Reload on code changes")
    return parser.parse_args()


if __name__ == "__main__":
    setup_agent_logging()
    args = _parse_args()
    run_uvicorn(app, host=args.host, port=args.port, reload=args.reload)
