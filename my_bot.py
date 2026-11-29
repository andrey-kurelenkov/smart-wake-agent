import asyncio
import os
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from dotenv import load_dotenv

from agent import calculate_wake_up_time

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN not found in .env file")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Belgrade coordinates and default preparation/commute buffer
LATITUDE = 44.8176
LONGITUDE = 20.4569
PREP_MINUTES = 60

# Per-chat message history for the evening
user_messages: dict[int, list[str]] = {}


def get_tomorrow_schedule() -> list[dict]:
    """Generates tomorrow morning's class schedule relative to the current date."""
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    return [
        {
            "id": "math_1",
            "title": "Mathematical Analysis",
            "start_time": f"{tomorrow}T09:00:00",
            "location": "Room 304",
        },
        {
            "id": "algo_2",
            "title": "Algorithms and Data Structures",
            "start_time": f"{tomorrow}T11:00:00",
            "location": "Room 105",
        },
    ]


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Hi! I'm your LLM-powered smart alarm assistant.\n\n"
        "Forward me a message from your student group chat (or type it here), "
        "and I'll check if a class was canceled or rescheduled, check tomorrow's "
        "weather in Belgrade, and recalculate your wake-up time.\n\n"
        "Commands:\n"
        "/schedule — view tomorrow's class schedule\n"
        "/reset — clear message history and reset the alarm to default"
    )


@dp.message(Command("schedule"))
async def cmd_schedule(message: types.Message):
    schedule = get_tomorrow_schedule()
    lines = ["**Tomorrow's Schedule:**"]
    for item in schedule:
        time_str = datetime.fromisoformat(item["start_time"]).strftime("%H:%M")
        lines.append(f"• `{time_str}` — {item['title']} ({item['location']})")
    await message.answer("\n".join(lines), parse_mode="Markdown")


@dp.message(Command("reset"))
async def cmd_reset(message: types.Message):
    user_messages[message.chat.id] = []
    await message.answer("Message history cleared. Alarm reset to your default schedule.")


@dp.message()
async def handle_chat_message(message: types.Message):
    if not message.text:
        await message.answer("Please send or forward a text message from the chat.")
        return

    chat_id = message.chat.id
    user_messages.setdefault(chat_id, []).append(message.text)

    status_msg = await message.answer("Analyzing message and checking the weather!")

    schedule = get_tomorrow_schedule()
    now = datetime.now()

    wake_up = await asyncio.to_thread(
        calculate_wake_up_time,
        schedule=schedule,
        chat_messages=user_messages[chat_id],
        current_time=now,
        latitude=LATITUDE,
        longitude=LONGITUDE,
        prep_minutes=PREP_MINUTES,
    )

    if wake_up is None:
        await status_msg.edit_text(
            "🎉 **All classes for tomorrow are canceled!**\nTurn off your alarm and sleep in.",
            parse_mode="Markdown",
        )
    else:
        await status_msg.edit_text(
            f"**Updated Wake-Up Time:** `{wake_up.strftime('%Y-%m-%d %H:%M')}`\n"
            f"_(Messages processed: {len(user_messages[chat_id])} | Belgrade weather checked)_",
            parse_mode="Markdown",
        )


async def main():
    print("Bot is running and polling Telegram!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
