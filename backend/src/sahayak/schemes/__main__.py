import asyncio
import logging

from sahayak.core.config import get_settings
from sahayak.core.db import Database
from sahayak.schemes.sync import Synced, sync_reference_data


async def main() -> Synced:
    db = Database(get_settings().database_url)
    try:
        return await sync_reference_data(db)
    finally:
        await db.dispose()


logging.basicConfig(level=logging.INFO, format="%(message)s")
done = asyncio.run(main())
logging.getLogger("sahayak.schemes").info(
    f"Scheme data loaded: {done.schemes} schemes, {done.rules} rules, "
    f"{done.documents} documents, {done.fields} fields, {done.forms} forms."
)
