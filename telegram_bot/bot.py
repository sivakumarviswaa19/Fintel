import os
from dotenv import load_dotenv
load_dotenv()

import httpx

from telegram import Update
from telegram.ext import (ApplicationBuilder, CommandHandler, ContextTypes)
from telegram.ext import MessageHandler, filters

from database.queries import get_user,create_user,add_stock,get_user_stocks,remove_stock,create_trigger,get_active_trigger_for_user,disable_trigger

TOKEN=os.getenv("TELEGRAM_BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        user = create_user(telegram_id)
        await update.message.reply_text(
            "👋 Welcome to Fintel!\n\n"
            "Your account has been created."
        )
    else:
        await update.message.reply_text(
            "👋 Welcome back to Fintel!"
        )

async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)
    if user is None:
        await update.message.reply_text(
            "Please use /start first."
        )
        return

    if not context.args:
        await update.message.reply_text(
            "Usage: /add <ticker>\nExample: /add AAPL"
        )
        return

    ticker = context.args[0].upper()
    add_stock(user["id"], ticker)
    await update.message.reply_text(
        f"✅ {ticker} added to your watchlist."
    )

async def list_stocks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "Please use /start first."
        )
        return

    stocks = get_user_stocks(user["id"])

    if not stocks:
        await update.message.reply_text(
            "📭 Your watchlist is empty."
        )
        return

    message = "📊 Your watchlist:\n\n"
    for stock in stocks:
        message += f"• {stock['ticker']}\n"

    await update.message.reply_text(message)

async def remove(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "Please use /start first."
        )
        return

    if not context.args:
        await update.message.reply_text(
            "Usage: /remove <ticker>\nExample: /remove AAPL"
        )
        return

    ticker = context.args[0].upper()
    removed = remove_stock(user["id"], ticker)

    if not removed:
        await update.message.reply_text(
            f"❌ {ticker} is not in your watchlist."
        )
        return
    await update.message.reply_text(
        f"✅ {ticker} removed from your watchlist."
    )

async def set_trigger(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "Please use /start first."
        )
        return

    if len(context.args) != 3:
        await update.message.reply_text(
            "Usage: /set_trigger <ticker> <price> <above/below>\n"
            "Example: /set_trigger AAPL 250 above"
        )
        return

    ticker = context.args[0].upper()
    try:
        price = float(context.args[1])
    except ValueError:
        await update.message.reply_text(
            "❌ Price must be a number."
        )
        return

    condition = context.args[2].lower()
    if condition not in ["above", "below"]:
        await update.message.reply_text(
            "❌ Condition must be 'above' or 'below'.")
        return

    create_trigger(user["id"],ticker,price,condition)

    await update.message.reply_text(
        f"✅ Trigger set:\n\n"
        f"{ticker} {condition} ${price}"
    )

async def list_triggers(update: Update, context: ContextTypes.DEFAULT_TYPE):

    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "Please use /start first."
        )
        return

    triggers = get_active_trigger_for_user(user["id"])

    if not triggers:
        await update.message.reply_text(
            "🔕 You have no active triggers."
        )
        return

    message = "🔔 Your active triggers:\n\n"

    for trigger in triggers:
        message += (
            f"ID: {trigger['id']}\n"
            f"• {trigger['ticker']} "
            f"{trigger['condition']} "
            f"₹{trigger['trigger_price']}\n\n"
        )

    await update.message.reply_text(message)

async def delete_trigger(update: Update, context: ContextTypes.DEFAULT_TYPE):

    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "Please use /start first."
        )
        return

    if not context.args:
        await update.message.reply_text(
            "Usage: /delete_trigger <trigger_id>"
        )
        return

    trigger_id = context.args[0]


    triggers = get_active_trigger_for_user(user["id"])

    trigger = next(
        (t for t in triggers if t["id"] == trigger_id),
        None
    )

    if trigger is None:
        await update.message.reply_text(
            "❌ Trigger not found."
        )
        return

    disable_trigger(trigger_id)

    await update.message.reply_text(
        f"✅ Trigger deleted:\n"
        f"{trigger['ticker']} "
        f"{trigger['condition']} "
        f"₹{trigger['trigger_price']}"
    )

async def upload(update, context):
    await update.message.reply_text(
        "📸 Send me your portfolio screenshot."
    )

async def receive_portfolio(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    telegram_id = str(update.effective_user.id)
    photo = update.message.photo[-1]
    telegram_file = await photo.get_file()
    image_bytes = await telegram_file.download_as_bytearray()

    await update.message.reply_text(
        "🔍 Analyzing your portfolio..."
    )


    files = {
        "file": (
            "portfolio.jpg",
            bytes(image_bytes),
            "image/jpeg"
        )
    }

    data = {
        "telegram_id": telegram_id
    }

    async with httpx.AsyncClient(timeout=120.0) as client:

        response = await client.post(
            f"{os.getenv('FASTAPI_URL')}/upload",
            files=files,
            data=data
        )


    if response.status_code != 200:
        await update.message.reply_text(
            "❌ Something went wrong while processing your portfolio."
        )
        return

    result = response.json()
    await update.message.reply_text(
        f"✅ Portfolio processed!\n\n"
        f"Stocks found: {len(result['stocks'])}"
    )



def create_bot():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("list", list_stocks))
    app.add_handler(CommandHandler("remove", remove))
    app.add_handler(CommandHandler("set_trigger", set_trigger))
    app.add_handler(CommandHandler("list_triggers", list_triggers))
    app.add_handler(CommandHandler("delete_trigger", delete_trigger))
    app.add_handler(CommandHandler("upload", upload))
    app.add_handler(
        MessageHandler(filters.PHOTO, receive_portfolio)
    )

    return app


if __name__ == "__main__":
    bot = create_bot()
    bot.run_polling()
