import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from database.queries import get_all_users
from fintel.notification_engine.processor import process_user

async def run_fintel():

    users=get_all_users()

    for user in users:
        await process_user(user["id"])

async def main():

    scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")
    scheduler.add_job(
        run_fintel,
        "cron",
        hour=12,
        minute=0
    )

    scheduler.start()
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())