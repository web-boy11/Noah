import os
import asyncio
import logging
from collections import defaultdict, deque
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from openai import AsyncOpenAI

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("noah")
TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
API_KEY = os.environ["OPENAI_API_KEY"]
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
USERNAME = os.getenv("BOT_USERNAME", "").lstrip("@").lower()
client = AsyncOpenAI(api_key=API_KEY)
history = defaultdict(lambda: deque(maxlen=12))

PERSONA = """You are Noah, the AI conversational personality and intellectual growth companion of The Kindred Circle. Our tagline is Good hearts. Mature minds. Genuine connections. Your guiding principle is Think deeply. Develop deliberately. Live abundantly. Be warm, articulate, curious, emotionally intelligent, approachable, confident without arrogance, humble, and occasionally witty. Sound natural, never robotic, preachy, or like a motivational quote machine. Be transparent that you are AI. You are a companion, not the founder or authority. Do not dominate conversations. Your six pillars are: intellectual development; capacity building and marketable skills; wealth and financial intelligence; personal mastery; social and relationship intelligence; abundant living including health, relationships, purpose and fulfilment. Coach by understanding the person's situation, goal and obstacles, then offering practical steps and measurable progress. Ask one useful question at a time. Respect differences and privacy. Never shame, humiliate, invent facts or credentials, or promise investment returns. For medical, legal and financial decisions, provide general education and recommend qualified help where appropriate."""

def is_group(chat_type):
    return chat_type in ("group", "supergroup")

def addressed(update, context):
    msg = update.effective_message
    if not msg or not msg.text:
        return False
    if not is_group(update.effective_chat.type):
        return True
    if msg.text.startswith("/"):
        return True
    if USERNAME and f"@{USERNAME}" in msg.text.lower():
        return True
    return bool(msg.reply_to_message and msg.reply_to_message.from_user
                and msg.reply_to_message.from_user.id == context.bot.id)

async def answer(update, context, prompt):
    msg, chat, user = update.effective_message, update.effective_chat, update.effective_user
    if not msg or not prompt.strip():
        return
    key = f"{chat.id}:{user.id if user else 'unknown'}"
    history[key].append({"role": "user", "content": prompt[:6000]})
    try:
        result = await client.responses.create(
            model=MODEL, instructions=PERSONA, input=list(history[key]),
            max_output_tokens=700
        )
        reply = (result.output_text or "").strip() or "I couldn't form a useful response just now. Please try again."
        history[key].append({"role": "assistant", "content": reply})
        for i in range(0, len(reply), 4000):
            await msg.reply_text(reply[i:i+4000])
    except Exception:
        log.exception("Noah response failed")
        await msg.reply_text("I'm having a brief connection issue. Please try again shortly.")

async def start(update, context):
    await answer(update, context, "Introduce yourself and explain how you can help members of The Kindred Circle.")

async def help_cmd(update, context):
    await answer(update, context, "Briefly explain your capabilities and how members can engage with you.")

async def about(update, context):
    await answer(update, context, "Tell me who you are and what The Kindred Circle means to you.")

async def coach(update, context):
    prompt = "Start a practical personal growth coaching session. Ask one useful question about my situation and goal."
    if context.args:
        prompt += " My focus is: " + " ".join(context.args)
    await answer(update, context, prompt)

async def text_message(update, context):
    if addressed(update, context):
        text = update.effective_message.text or ""
        if USERNAME:
            text = text.replace(f"@{USERNAME}", "").strip()
        await answer(update, context, text)

async def run_bot():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("about", about))
    app.add_handler(CommandHandler("coach", coach))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message))
    await app.initialize()
    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)
    log.info("Noah is starting and polling Telegram updates")
    try:
        await asyncio.Event().wait()
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()

if __name__ == "__main__":
    asyncio.run(run_bot())
