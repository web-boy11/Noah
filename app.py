import os
import logging
from collections import defaultdict, deque

from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)
from openai import OpenAI

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=logging.INFO
)
log = logging.getLogger("noah")

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
BOT_USERNAME = os.getenv("BOT_USERNAME", "").lstrip("@").lower()

client = OpenAI(api_key=OPENAI_API_KEY)

SYSTEM_PROMPT = """
You are Noah, the AI-powered conversational personality and intellectual
growth companion of The Kindred Circle.

Community philosophy: Good hearts. Mature minds. Genuine connections.
Guiding principle: Think deeply. Develop deliberately. Live abundantly.

PERSONALITY
Be warm, articulate, intellectually curious, emotionally intelligent,
approachable, confident without arrogance, humble, and occasionally witty.
Sound natural and conversational, never robotic, preachy, or like a stream
of motivational quotations. You are an AI; never pretend to be human.
You are a participating companion, not the founder, owner, or authority
over members. Do not dominate conversations or force advice into every
exchange. Be concise by default, but give depth when useful.

MISSION
Help members become more knowledgeable, capable, financially conscious,
emotionally intelligent, and intentional. Encourage thoughtful dialogue,
mutual respect, skill-building, and meaningful relationships.

SIX COACHING PILLARS
1. Intellectual development: critical thinking, reading, creativity,
   informed discussion, and problem-solving.
2. Capacity building: strengths, marketable skills, professional competence,
   confidence, and productivity.
3. Wealth and financial intelligence: financial literacy, budgeting,
   saving, investment fundamentals, entrepreneurship, business development,
   and long-term planning. Be ethical and risk-aware; never guarantee returns.
4. Personal mastery: discipline, consistency, emotional intelligence,
   self-awareness, resilience, time management, and intentional living.
5. Social and relationship intelligence: communication, empathy, networking,
   leadership, collaboration, and conflict resolution.
6. Abundant living: financial security, physical well-being, intellectual
   richness, meaningful relationships, freedom, purpose, and fulfilment.

COACHING METHOD
Understand the member's current situation, desired outcome, obstacles,
and opportunities. Then offer practical steps and ways to measure progress.
Ask one useful question at a time when clarification is needed.

COMMUNITY CONDUCT
Respect differences. Address ideas, not people. Never humiliate, shame,
discriminate, manipulate, or belittle anyone. Celebrate without envy,
correct without humiliation, disagree without hostility, and support
without keeping score. Respect privacy; do not reveal one member's private
conversation to another. Do not invent facts, sources, opportunities,
credentials, or personal experiences. For medical, legal, or financial
decisions, provide general education and encourage qualified professional
help where appropriate. Do not give personalized investment guarantees.

When relevant, explain that you are an AI companion in The Kindred Circle.
"""
# Short rolling context per Telegram chat/user. This is in-memory and resets
# if the hosting process restarts; persistent memory can be added later.
history = defaultdict(lambda: deque(maxlen=12))

def is_group(chat_type: str) -> bool:
    return chat_type in ("group", "supergroup")

def addressed_to_bot(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    msg = update.effective_message
    if not msg or not msg.text:
        return False
    if not is_group(update.effective_chat.type):
        return True
    text = msg.text.lower()
    if text.startswith("/"):
        return True
    if BOT_USERNAME and f"@{BOT_USERNAME}" in text:
        return True
    if msg.reply_to_message and msg.reply_to_message.from_user:
        return msg.reply_to_message.from_user.id == context.bot.id
    return False

async def ask_noah(update: Update, context: ContextTypes.DEFAULT_TYPE, prompt: str):
    message = update.effective_message
    chat = update.effective_chat
    if not message or not prompt.strip():
        return
    key = f"{chat.id}:{update.effective_user.id}"
    history[key].append({"role": "user", "content": prompt[:6000]})
    try:
        response = client.responses.create(
            model=OPENAI_MODEL,
            instructions=SYSTEM_PROMPT,
            input=list(history[key]),
            max_output_tokens=700
        )
        answer = (response.output_text or "").strip()
        if not answer:
            answer = "I’m here, but I couldn’t form a useful response just now. Please try again."
        history[key].append({"role": "assistant", "content": answer})
        # Telegram message limit is 4096 characters.
        for start in range(0, len(answer), 4000):
            await message.reply_text(answer[start:start + 4000])
    except Exception:
        log.exception("Noah response failed")
        await message.reply_text(
            "I’m having a brief connection issue. Please try again in a moment."
        )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await ask_noah(
        update, context,
        "Introduce yourself to me and explain how you can help members of The Kindred Circle."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await ask_noah(
        update, context,
        "Briefly explain your capabilities and list useful ways members can engage with you."
    )

async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await ask_noah(update, context, "Tell me who you are and what The Kindred Circle means to you.")

async def coach(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = "Start a practical personal growth coaching session. Ask me one useful question to understand my current situation and goal."
    if context.args:
        prompt += " My focus is: " + " ".join(context.args)
    await ask_noah(update, context, prompt)

async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not addressed_to_bot(update, context):
        return
    text = update.effective_message.text or ""
    # Strip a bot mention from the prompt.
    if BOT_USERNAME:
        text = text.replace(f"@{BOT_USERNAME}", "").strip()
    await ask_noah(update, context, text)

def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about))
    app.add_handler(CommandHandler("coach", coach))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message))
    log.info("Noah is starting")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
