from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _to_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class Settings:
    polygon_api_key: str
    tradier_api_token: str
    tradier_base_url: str
    x_api_key: str
    x_api_secret: str
    x_access_token: str
    x_access_token_secret: str
    underlying: str
    risk_free_rate: float
    timezone: str
    data_dir: Path
    report_dir: Path
    post_to_x: bool

    @classmethod
    def from_env(cls) -> "Settings":
        data_dir = Path(os.getenv("DATA_DIR", "data")).resolve()
        report_dir = Path(os.getenv("REPORT_DIR", "reports")).resolve()
        data_dir.mkdir(parents=True, exist_ok=True)
        report_dir.mkdir(parents=True, exist_ok=True)
        return cls(
            polygon_api_key=os.getenv("POLYGON_API_KEY", ""),
            tradier_api_token=os.getenv("TRADIER_API_TOKEN", ""),
            tradier_base_url=os.getenv("TRADIER_BASE_URL", "https://api.tradier.com/v1"),
            x_api_key=os.getenv("X_API_KEY", ""),
            x_api_secret=os.getenv("X_API_SECRET", ""),
            x_access_token=os.getenv("X_ACCESS_TOKEN", ""),
            x_access_token_secret=os.getenv("X_ACCESS_TOKEN_SECRET", ""),
            underlying=os.getenv("UNDERLYING", "SPY").upper(),
            risk_free_rate=float(os.getenv("RISK_FREE_RATE", "0.045")),
            timezone=os.getenv("TIMEZONE", "America/New_York"),
            data_dir=data_dir,
            report_dir=report_dir,
            post_to_x=_to_bool(os.getenv("POST_TO_X"), default=False),
        )
