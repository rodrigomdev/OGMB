from __future__ import annotations

import asyncio
import logging

from ogmb.core.database import AsyncSessionLocal, Base, engine
from ogmb.core.logging import configure_logging
from ogmb.infrastructure.db import models  # noqa: F401
from ogmb.infrastructure.seeds.seed_observations import seed_pilot_observations
from ogmb.infrastructure.seeds.seed_para_and_ods import (
    seed_para_municipalities,
    seed_thematic_axes_and_ods,
)

logger = logging.getLogger(__name__)


async def run_all_seeds() -> dict[str, object]:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        ods_summary = await seed_thematic_axes_and_ods(session)
        mun_count = await seed_para_municipalities(session)
        obs_count = await seed_pilot_observations(session)

    summary = {
        "thematic_axes_and_ods": ods_summary,
        "municipalities": mun_count,
        "observations_inserted": obs_count,
    }
    logger.info("Seeds concluídos: %s", summary)
    return summary


if __name__ == "__main__":
    configure_logging()
    asyncio.run(run_all_seeds())
