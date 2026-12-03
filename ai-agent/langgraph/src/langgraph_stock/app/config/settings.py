import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv


_PROJECT_ROOT = Path(__file__).resolve().parents[4]
load_dotenv(_PROJECT_ROOT / ".env")


REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379"
)

OPENAI_API_KEY = (os.getenv("OPENAI_API_KEY") or "").strip() or None
if OPENAI_API_KEY:
    os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY

FRED_API_KEY = (os.getenv("FRED_API_KEY") or "").strip() or None

SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT")
SNOWFLAKE_USER = os.getenv("SNOWFLAKE_USER")
SNOWFLAKE_PASSWORD = os.getenv("SNOWFLAKE_PASSWORD") or ""
SNOWFLAKE_DATABASE = os.getenv("SNOWFLAKE_DATABASE")
SNOWFLAKE_SCHEMA = os.getenv("SNOWFLAKE_SCHEMA")
SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE")
SNOWFLAKE_ROLE = os.getenv("SNOWFLAKE_ROLE")
SNOWFLAKE_AUTHENTICATOR = os.getenv("SNOWFLAKE_AUTHENTICATOR", "snowflake")
SNOWFLAKE_PRIVATE_KEY_PASSWORD = os.getenv("SNOWFLAKE_PRIVATE_KEY_PASSWORD") or ""


def _is_windows_drive_path(raw: str) -> bool:
    return len(raw) >= 3 and raw[0].isalpha() and raw[1] == ":" and raw[2] in "/\\"


def _resolve_private_key_path(raw: str, root: Path) -> Path:
    """Resolve an absolute Windows path or a file with the same name in the Linux project root."""
    path = Path(raw)
    if path.is_file():
        return path

    portable = root / path.name
    if portable.is_file():
        return portable

    if _is_windows_drive_path(raw) or path.is_absolute():
        return portable

    return root / path


def _load_snowflake_private_key() -> bytes | None:
    raw = (os.getenv("SNOWFLAKE_PRIVATE_KEY_FILE") or "").strip()
    if not raw:
        return None

    path = _resolve_private_key_path(raw, _PROJECT_ROOT)
    if not path.is_file():
        raise FileNotFoundError(
            f"SNOWFLAKE_PRIVATE_KEY_FILE을 찾을 수 없습니다: {path}"
        )

    from cryptography.hazmat.primitives import serialization

    passphrase = SNOWFLAKE_PRIVATE_KEY_PASSWORD.encode() or None
    with path.open("rb") as key_file:
        private_key = serialization.load_pem_private_key(
            key_file.read(),
            password=passphrase,
        )
    return private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )


SNOWFLAKE_PRIVATE_KEY = _load_snowflake_private_key()

DATABASE_URL = None
SNOWFLAKE_CONNECT_ARGS: dict = {}
if SNOWFLAKE_ACCOUNT and SNOWFLAKE_USER and SNOWFLAKE_DATABASE:
    query = (
        f"?warehouse={SNOWFLAKE_WAREHOUSE}"
        f"&role={SNOWFLAKE_ROLE}"
    )
    if SNOWFLAKE_PRIVATE_KEY is not None:
        DATABASE_URL = (
            f"snowflake://{SNOWFLAKE_USER}"
            f"@{SNOWFLAKE_ACCOUNT}/{SNOWFLAKE_DATABASE}/{SNOWFLAKE_SCHEMA}"
            f"{query}"
        )
        SNOWFLAKE_CONNECT_ARGS = {"private_key": SNOWFLAKE_PRIVATE_KEY}
    else:
        DATABASE_URL = (
            f"snowflake://{SNOWFLAKE_USER}:{quote_plus(SNOWFLAKE_PASSWORD)}"
            f"@{SNOWFLAKE_ACCOUNT}/{SNOWFLAKE_DATABASE}/{SNOWFLAKE_SCHEMA}"
            f"{query}"
            f"&authenticator={SNOWFLAKE_AUTHENTICATOR}"
        )


def _env_float(name: str, default: float) -> float:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        return default
    return float(raw)


# Prefer the Supabase service role key and fall back to the anon key.
SUPABASE_URL = (os.getenv("SUPABASE_URL") or "").strip().rstrip("/") or None
SUPABASE_ANON_KEY = (os.getenv("SUPABASE_ANON_KEY") or "").strip() or None
SUPABASE_SECRET_KEY = (os.getenv("SUPABASE_SECRET_KEY") or "").strip() or None
SUPABASE_SERVICE_ROLE_KEY = (
    os.getenv("SUPABASE_SERVICE_ROLE_KEY") or ""
).strip() or None
SUPABASE_KEY = (
    SUPABASE_SECRET_KEY or SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY
)
SUPABASE_SCHEMA = (os.getenv("SUPABASE_SCHEMA") or "public").strip() or "public"
SUPABASE_TIMEOUT_SEC = _env_float("SUPABASE_TIMEOUT_SEC", 15.0)


# Set JEV_API_URL when using a hosted TypeSafe Jev key.
JEV_API_KEY = (
    os.getenv("TYPESAFE_API_KEY") or os.getenv("JEV_API_KEY") or ""
).strip() or None
_JEV_DEFAULT_URL = (
    "https://api.typesafe.ai/v1/systemone"
    if not (JEV_API_KEY or "").startswith("jv_live_")
    else ""
)
JEV_API_URL = (os.getenv("JEV_API_URL") or _JEV_DEFAULT_URL).strip().rstrip("/") or None
JEV_MODEL = (os.getenv("JEV_MODEL") or "jev-latest").strip() or "jev-latest"
JEV_TIMEOUT_SEC = _env_float("JEV_TIMEOUT_SEC", 30.0)

# Use an OpenRouter account to call System One (Choice/Noul/Score) without a Jev key.
# https://openrouter.ai/docs/api/api-reference/systemone/submit-a-system-one-request
OPENROUTER_API_KEY = (os.getenv("OPENROUTER_API_KEY") or "").strip() or None
OPENROUTER_JEV_URL = (
    os.getenv("OPENROUTER_JEV_URL") or "https://openrouter.ai/api/v1/systemone"
).rstrip("/")
OPENROUTER_JEV_MODEL = (
    os.getenv("OPENROUTER_JEV_MODEL") or "typesafe/jev-1.13"
).strip() or "typesafe/jev-1.13"

# The scenario recording thresholds are lower than the live-order thresholds. Tune them against project data.
JEV_NOUL_OPEN = _env_float("JEV_NOUL_OPEN", 0.65)
JEV_CHOICE_CONFIDENCE = _env_float("JEV_CHOICE_CONFIDENCE", 0.55)
JEV_CONVICTION_MIN = _env_float("JEV_CONVICTION_MIN", 1.0)


def get_trading_bot_id(name: str) -> int:
    raw = os.getenv(name, "").strip()
    message = f"{name} 환경 변수에 양의 정수인 봇 ID를 설정하세요."
    try:
        bot_id = int(raw)
    except ValueError:
        raise RuntimeError(message) from None
    if bot_id <= 0:
        raise RuntimeError(message)
    return bot_id
