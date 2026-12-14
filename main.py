import asyncio
import os

from aiogram import Bot, Dispatcher
from dotenv import load_dotenv

from aiogram.filters import Command, CommandStart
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

    @dp.message(Command("help"))
    async def cmd_help(message: Message):
        await message.answer(
            "Я IT-помощник. Помогу разобраться с проблемами:\n\n"
            "• Компьютер и комплектующие\n"
            "• Windows\n"
            "• Интернет\n"
            "• Программы и приложения\n\n"
            "Используй /start для начала работы.\n"
            "Используй /cancel для отмены текущей консультации."
        )

    @dp.message(Command("cancel"))
    async def cmd_cancel(message: Message):
        await message.answer(
            "Текущая консультация отменена.\n"
            "Чтобы начать заново, отправь /start."
        )

    await bot.delete_webhook(drop_pending_updates=True)

    print("Бот запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())