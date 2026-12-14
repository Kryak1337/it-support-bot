import asyncio
import os

from aiogram import Bot, Dispatcher
from dotenv import load_dotenv

from aiogram.filters import CommandStart
from aiogram.types import Message


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")


async def main():
    if not BOT_TOKEN:
        raise ValueError("Не найден BOT_TOKEN в файле .env")

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: Message):
        await message.answer(
            "Привет! Я IT-помощник.\n"
            "Помогу разобраться с проблемами компьютера, "
            "Windows, интернета и программ."
        )

    await bot.delete_webhook(drop_pending_updates=True)

    print("Бот запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())