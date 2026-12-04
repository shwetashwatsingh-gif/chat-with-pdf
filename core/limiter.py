from slowapi import Limiter
from slowapi.util import get_remote_address

from core.config import RATE_LIMIT_ENABLED

# Behind a proxy (Railway) the client IP comes from X-Forwarded-For;
# uvicorn is started with --proxy-headers so get_remote_address sees it.
limiter = Limiter(key_func=get_remote_address, enabled=RATE_LIMIT_ENABLED)
