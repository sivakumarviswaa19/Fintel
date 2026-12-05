from database.queries import get_user_stocks,get_telegram_id,mark_trigger_alerted,mark_news_processed,mark_filing_processed
from telegram import Bot
from dotenv import load_dotenv
load_dotenv()
import os

from fintel.main_workflow import fintel
from fintel.notification_engine.scheduler import combine_telegram_messages


TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
telegram_bot = Bot(token=TOKEN)

async def process_user(user_id):
    stocks = get_user_stocks(user_id)
    messages = []

    for stock in stocks:
        ticker = stock["ticker"]
        result = await fintel.ainvoke({
            "user_id": user_id,
            "ticker": ticker
        })

        for article in result.get("news_to_mark", []):
            article_id = article.get("url")

            if article_id:
                mark_news_processed(user_id, ticker, article_id)

        for filing in result.get("filings_to_mark", []):
            filing_id = filing.get("filing_id")

            if filing_id:
                mark_filing_processed(user_id, ticker, filing_id)

        if result.get("should_notify"):

            triggered_triggers=(result.get("deterministic_signals",{}).get("triggered_triggers",[]))
            messages.append({
                "ticker":ticker,
                "message":result["telegram_message_final"],
                "events":result.get("claimed_events",[]),
                "trigger_ids":[trigger["id"] for trigger in triggered_triggers]
            })

    combined = combine_telegram_messages(messages)

    if combined:
        telegram_id = get_telegram_id(user_id)
        if telegram_id:
            for batch in combined:
                await telegram_bot.send_message(
                    chat_id=telegram_id,
                    text=batch["text"],
                    parse_mode="HTML"
                )
                #mark triggers alerted to avoid duplicate trigger alerts
                for trigger_id in batch.get("trigger_ids",[]):
                    mark_trigger_alerted(trigger_id)

    return {
        "user_id": user_id,
        "messages": messages,
        "combined_message": combined
    }