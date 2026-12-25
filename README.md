# Noah — The Kindred Circle Telegram AI companion

## What this starter does
- Responds to private messages.
- In groups, responds only when mentioned (`@YourBotUsername`), replied to, or sent a slash command.
- Uses OpenAI's Responses API.
- Keeps a short rolling conversation context in process memory.

## Important limitations
- This starter uses in-memory context. Context resets if the worker restarts and is not shared between instances.
- It does not yet include a database, scheduled posts, moderation automation, or member profiles.
- Members should be told that messages addressed to Noah are processed by an AI service.
- Do not use this bot to collect sensitive personal information.
- OpenAI API usage and Render hosting may incur separate charges.

## Deploy with Render
1. Create a GitHub repository and upload `app.py`, `requirements.txt`, and `render.yaml`.
2. In Render, choose **New +** → **Blueprint** and connect that repository.
3. Render will detect `render.yaml` and create the background worker.
4. In the worker's Environment settings, add:
   - `TELEGRAM_BOT_TOKEN`: token from BotFather
   - `OPENAI_API_KEY`: your OpenAI API key
   - `BOT_USERNAME`: username only, without `@` (example: `KindredCircleNoahBot`)
   - `OPENAI_MODEL`: `gpt-4.1-mini` (or a model available to your API project)
5. Deploy. Check the Render logs for `Noah is starting`.

## Test
- Open a private chat with Noah and send `/start`.
- In the group, send `@YourBotUsername hello Noah`.
- Or reply directly to one of Noah's messages.

## Telegram group visibility
For group replies to work reliably, use BotFather `/setprivacy` and choose **Enable** for privacy mode if you want Noah to receive only commands, mentions and replies. If you choose to let Noah read all group messages, disable privacy mode and make sure the group understands that the bot can process messages. This starter still only responds to mentions, replies, and commands.

## Security
Never commit bot tokens or API keys to GitHub. Store them only as Render environment variables. If a token is exposed, revoke/rotate it through BotFather or the relevant provider.
