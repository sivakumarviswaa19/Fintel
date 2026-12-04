import os
import html
from dotenv import load_dotenv
load_dotenv()

import httpx

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (ApplicationBuilder, CommandHandler, ContextTypes, Defaults)
from telegram.ext import MessageHandler, filters
from fintel.research_agent.finance_mcp import get_stock_info
from database.queries import get_user,create_user,add_stock,get_user_stocks,remove_stock,create_trigger,get_active_trigger_for_user,disable_trigger,get_user_from_telegram_id

from database.Knowledge_Graph.writer import create_company
from database.Knowledge_Graph.connection import Neo4jConnection
from database.Knowledge_Graph.ontology import Company


TOKEN=os.getenv("TELEGRAM_BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        user = create_user(telegram_id)
        await update.message.reply_text(
            "👋 <b>Welcome to Fintel!</b>\n"
            "━━━━━━━━━━━━━━━\n"
            "🎉 Your account has been created.\n\n"
            "🚀 <b>Get started</b>\n"
            "➕ <code>/add AAPL</code> — build your watchlist\n"
            "📊 /list — see your stocks\n"
            "🔔 <code>/set_trigger AAPL 250 above</code> — price alerts\n"
            "📸 /upload — import a portfolio screenshot\n"
            "🧠 <code>/ask Why did HDFC Bank fall today?</code> — research"
        )
    else:
        await update.message.reply_text(
            "👋 <b>Welcome back to Fintel!</b>\n"
            "━━━━━━━━━━━━━━━\n"
            "📊 /list — your watchlist\n"
            "🔔 /list_triggers — your alerts\n"
            "🧠 /ask — research anything"
        )


async def add_company_to_graph(ticker):
    data=await get_stock_info(ticker)

    symbol = data.get("symbol") or ticker.upper()
    region = data.get("region") or data.get("exchange")

    if region == "NSE":
        symbol = symbol.removesuffix(".NS")
    elif region == "BSE":
        symbol = symbol.removesuffix(".BO")

    name = data.get("longName") or data.get("shortName")
    if not all([symbol,region,name]):
        raise ValueError("Insufficient company information from Yahoo Finance.")

    company = Company(
        company_id=f"{region}:{symbol}",
        ticker=symbol,
        exchange=region,
        name=name
    )
    db=Neo4jConnection()
    try:
        with db.driver.session(database=db.database) as session:
            session.execute_write(create_company, company)
            return company
    finally:
        db.close()


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "⚠️ Account not found. Please use /start first."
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
        f"✅ <b>{html.escape(ticker)}</b> added to your watchlist!"
    )

    try:
        company = await add_company_to_graph(ticker)
        print(f"Successfully added {company.name} to Neo4j")

    except Exception as e:
        print(f"GRAPH INSERTION ERROR for {ticker}: {e}")

async def list_stocks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "⚠️ <b>Account not found</b>\n"
            "Please use /start first 👋"
        )
        return

    stocks = get_user_stocks(user["id"])

    if not stocks:
        await update.message.reply_text(
            "📭 <b>Your watchlist is empty</b>\n\n"
            "💡 <i>Add one with</i> <code>/add AAPL</code>"
        )
        return

    message = (
        "📊 <b>Your Watchlist</b>\n"
        "━━━━━━━━━━━━━━━\n\n"
    )
    for stock in stocks:
        message += f"📈 <b>{html.escape(stock['ticker'])}</b>\n"

    message += (
        "\n━━━━━━━━━━━━━━━\n"
        f"🗂️ <i>{len(stocks)} stock(s) tracked</i>"
    )

    await update.message.reply_text(message)

async def remove(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "⚠️ <b>Account not found</b>\n"
            "Please use /start first 👋"
        )
        return

    if not context.args:
        await update.message.reply_text(
            "ℹ️ <b>Usage</b>\n"
            "<code>/remove &lt;ticker&gt;</code>\n\n"
            "💡 <i>Example:</i> <code>/remove AAPL</code>"
        )
        return

    ticker = context.args[0].upper()
    removed = remove_stock(user["id"], ticker)

    if not removed:
        await update.message.reply_text(
            f"❌ <b>{html.escape(ticker)}</b> is not in your watchlist."
        )
        return
    await update.message.reply_text(
        f"🗑️ <b>{html.escape(ticker)}</b> removed from your watchlist."
    )

async def set_trigger(update: Update, context: ContextTypes.DEFAULT_TYPE):
    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "⚠️ <b>Account not found</b>\n"
            "Please use /start first 👋"
        )
        return

    if len(context.args) != 3:
        await update.message.reply_text(
            "ℹ️ <b>Usage</b>\n"
            "<code>/set_trigger &lt;ticker&gt; &lt;price&gt; &lt;above/below&gt;</code>\n\n"
            "💡 <i>Example:</i> <code>/set_trigger AAPL 250 above</code>"
        )
        return

    ticker = context.args[0].upper()
    try:
        price = float(context.args[1])
    except ValueError:
        await update.message.reply_text(
            "❌ <b>Invalid price</b>\n"
            "Price must be a number."
        )
        return

    condition = context.args[2].lower()
    if condition not in ["above", "below"]:
        await update.message.reply_text(
            "❌ <b>Invalid condition</b>\n"
            "Condition must be <code>above</code> or <code>below</code>.")
        return

    create_trigger(user["id"],ticker,price,condition)

    await update.message.reply_text(
        f"🔔 <b>Trigger set!</b>\n"
        f"━━━━━━━━━━━━━━━\n"
        f"📈 <b>{html.escape(ticker)}</b>\n"
        f"{'🔼' if condition == 'above' else '🔽'} Alert when price goes "
        f"<b>{condition}</b> <b>${price}</b>\n\n"
        f"💡 <i>See all alerts with</i> /list_triggers"
    )

async def list_triggers(update: Update, context: ContextTypes.DEFAULT_TYPE):

    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "⚠️ <b>Account not found</b>\n"
            "Please use /start first 👋"
        )
        return

    triggers = get_active_trigger_for_user(user["id"])

    if not triggers:
        await update.message.reply_text(
            "🔕 <b>You have no active triggers</b>\n\n"
            "💡 <i>Create one with</i> <code>/set_trigger AAPL 250 above</code>"
        )
        return

    message = (
        "🔔 <b>Your Active Triggers</b>\n"
        "━━━━━━━━━━━━━━━\n\n"
    )

    for trigger in triggers:
        message += (
            f"🆔 <code>{html.escape(str(trigger['id']))}</code>\n"
            f"{'🔼' if trigger['condition'] == 'above' else '🔽'} "
            f"<b>{html.escape(str(trigger['ticker']))}</b> "
            f"{html.escape(str(trigger['condition']))} "
            f"<b>₹{trigger['trigger_price']}</b>\n\n"
        )

    message += (
        "━━━━━━━━━━━━━━━\n"
        "🗑️ <i>Remove one with</i> <code>/delete_trigger &lt;id&gt;</code>"
    )

    await update.message.reply_text(message)

async def delete_trigger(update: Update, context: ContextTypes.DEFAULT_TYPE):

    telegram_id = update.effective_chat.id
    user = get_user(telegram_id)

    if user is None:
        await update.message.reply_text(
            "⚠️ <b>Account not found</b>\n"
            "Please use /start first 👋"
        )
        return

    if not context.args:
        await update.message.reply_text(
            "ℹ️ <b>Usage</b>\n"
            "<code>/delete_trigger &lt;trigger_id&gt;</code>\n\n"
            "💡 <i>Find IDs with</i> /list_triggers"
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
            "❌ <b>Trigger not found</b>\n"
            "💡 <i>Check your IDs with</i> /list_triggers"
        )
        return

    disable_trigger(trigger_id)

    await update.message.reply_text(
        f"🗑️ <b>Trigger deleted</b>\n"
        f"━━━━━━━━━━━━━━━\n"
        f"📈 <b>{html.escape(str(trigger['ticker']))}</b> "
        f"{html.escape(str(trigger['condition']))} "
        f"<b>₹{trigger['trigger_price']}</b>"
    )

async def upload(update, context):
    await update.message.reply_text(
        "📸 <b>Send me your portfolio screenshot</b>\n\n"
        "💡 <i>I'll analyze it and find the stocks in it.</i>"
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
        "🔍 <b>Analyzing your portfolio…</b>\n"
        "⏳ <i>This can take a moment.</i>"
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
            "❌ <b>Something went wrong</b>\n"
            "I couldn't process your portfolio. Please try again."
        )
        return

    result = response.json()
    await update.message.reply_text(
        f"✅ <b>Portfolio processed!</b>\n"
        f"━━━━━━━━━━━━━━━\n"
        f"📈 Stocks found: <b>{len(result['stocks'])}</b>"
    )

async def process_ask(
    telegram_id,
    user_id,
    question,
    bot
):
    try:
        async with httpx.AsyncClient(timeout=600.0) as client:
            response = await client.post(
                f"{os.getenv('FASTAPI_URL')}/ask",
                json={
                    "user_id": user_id,
                    "question": question
                }
            )

        if response.status_code != 200:
            await bot.send_message(
                chat_id=telegram_id,
                text=(
                    "❌ <b>Something went wrong</b>\n"
                    "I couldn't finish researching your question."
                )
            )
            return

        result = response.json()
        await bot.send_message(
            chat_id=telegram_id,
            text=(
                "🧠 <b>Fintel Research</b>\n"
                "━━━━━━━━━━━━━━━\n"
                f"❓ <i>{html.escape(question)}</i>\n\n"
                f"{html.escape(result['answer'])}"
            )
        )

    except Exception as e:
        print("ASK ERROR:", e)
        await bot.send_message(
            chat_id=telegram_id,
            text=(
                "❌ <b>Research failed</b>\n"
                "I couldn't complete the research. Please try again."
            )
        )

async def ask(update: Update, context: ContextTypes.DEFAULT_TYPE):

    telegram_id = str(update.effective_user.id)
    if not context.args:
        await update.message.reply_text(
            "💬 <b>Ask me anything</b>\n"
            "Please provide a question.\n\n"
            "💡 <i>Example:</i>\n"
            "<code>/ask Why did HDFC Bank fall today?</code>"
        )
        return

    question = " ".join(context.args)
    user_id = get_user_from_telegram_id(telegram_id)

    if not user_id:
        await update.message.reply_text(
            "❌ <b>Account not found</b>\n"
            "I couldn't find your Fintel account. Try /start first."
        )
        return

    await update.message.reply_text(
        "🔎 <b>Researching…</b>\n"
        "⏳ <i>I'll send the answer when it's ready.</i>"
    )

    context.application.create_task(
        process_ask(
            telegram_id,
            user_id,
            question,
            context.bot
        )
    )

async def help_command(update, context):

    message = (
        "🤖 <b>Fintel Commands</b>\n\n"

        "📊 <b>Portfolio</b>\n"
        "/add &lt;ticker&gt; — Add a stock\n"
        "/remove &lt;ticker&gt; — Remove a stock\n"
        "/list — View your portfolio\n\n"

        "🔔 <b>Price Triggers</b>\n"
        "/set_trigger — Set a price trigger\n"
        "/list_triggers — View your active triggers\n"
        "/delete_trigger — Delete a trigger\n\n"

        "🔎 <b>Research</b>\n"
        "/ask &lt;question&gt; — Ask Fintel about your portfolio\n\n"

        "📸 <b>Portfolio Image</b>\n"
        "Send a screenshot/image of your portfolio and Fintel will extract the stocks automatically.\n\n"

        "ℹ️ /start — Start Fintel"
    )

    await update.message.reply_text(
        message,
        parse_mode="HTML"
    )

def create_bot():
    app = (
        ApplicationBuilder()
        .token(TOKEN)
        .defaults(Defaults(parse_mode=ParseMode.HTML))
        .build()
    )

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
    app.add_handler(CommandHandler("ask", ask))
    app.add_handler(CommandHandler("help", help_command))

    return app
