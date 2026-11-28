import asyncio
import logging

from sahayak.core.config import get_settings
from sahayak.seed import seed_if_enabled

logging.basicConfig(level=logging.INFO, format="%(message)s")
seeded = asyncio.run(seed_if_enabled(get_settings()))
logging.getLogger("sahayak.seed").info(
    "Loaded demo data." if seeded else "Demo data skipped: disabled, production, or users exist."
)
