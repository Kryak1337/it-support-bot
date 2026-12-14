import asyncio
import os

from aiogram import Bot, Dispatcher, F
from dotenv import load_dotenv
from aiogram_sqlite_storage.sqlitestore import SQLStorage

from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from bot.keyboards.categories import get_categories_keyboard
from aiogram.fsm.context import FSMContext
from bot.states import ConsultationStates

from bot.database.database import DB_PATH, init_db
from bot.database.database import save_consultation
from bot.services.diagnostics import DIAGNOSTIC_STEPS
from bot.keyboards.diagnostics import get_diagnostic_keyboard



load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")


async def main():
    init_db()

    if not BOT_TOKEN:
        raise ValueError("Не найден BOT_TOKEN в файле .env")

    bot = Bot(token=BOT_TOKEN)
    storage = SQLStorage(DB_PATH, serializing_method="json")
    dp = Dispatcher(storage=storage)

    @dp.message(CommandStart())
    async def cmd_start(message: Message):
        await message.answer(
            "Привет! Я IT-помощник.\n"
            "Помогу разобраться с проблемами компьютера, "
            "Windows, интернета и программ.\n\n"
            "Выбери категорию своей проблемы:",
            reply_markup=get_categories_keyboard()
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

    @dp.callback_query(F.data.startswith("category:"))
    async def process_category(callback: CallbackQuery, state: FSMContext):
        categories = {
        "category:computer": "Компьютер и комплектующие",
        "category:windows": "Windows",
        "category:internet": "Интернет",
        "category:software": "Программы и приложения",
        }

        category = categories.get(callback.data)

        if category is None:
            await callback.answer("Неизвестная категория")
            return

        await state.update_data(category=category)
        await state.set_state(ConsultationStates.waiting_for_problem)

        await callback.answer()
        await callback.message.answer(
            f"Вы выбрали категорию: {category}.\n\n"
            "Теперь подробно опишите свою проблему."
        )
    @dp.message(ConsultationStates.waiting_for_problem, F.text)
    async def process_problem(message: Message, state: FSMContext):
        problem_description = message.text.strip()

        if len(problem_description) < 5:
            await message.answer(
                "Пожалуйста, опиши проблему немного подробнее."
            )
            return

        await state.update_data(problem_description=problem_description)

        data = await state.get_data()

        consultation_id = save_consultation(
            user_id=message.from_user.id,
            category=data["category"],
            problem_description=data["problem_description"]
        )

        await state.update_data(
            consultation_id=consultation_id,
            step_index=0
        )

        await state.set_state(ConsultationStates.waiting_for_diagnostic)

        steps = DIAGNOSTIC_STEPS[data["category"]]

        await message.answer(
            "Консультация сохранена!\n\n"
            "Давай попробуем решить проблему пошагово.\n\n"
            f"Шаг 1 из {len(steps)}:\n{steps[0]}",
            reply_markup=get_diagnostic_keyboard()
        )
    @dp.callback_query(
        ConsultationStates.waiting_for_diagnostic,
        F.data.startswith("diagnostic:")
    )
    async def process_diagnostic(
        callback: CallbackQuery,
        state: FSMContext
    ):
        action = callback.data.split(":")[1]

        data = await state.get_data()
        steps = DIAGNOSTIC_STEPS[data["category"]]
        step_index = data["step_index"]

        if action == "help":
            await callback.answer()
            await callback.message.answer(
                "Не переживай! Напиши, на каком именно моменте "
                "возникли трудности. Я постараюсь объяснить подробнее."
            )
            return

        if action not in ("done", "failed"):
            await callback.answer("Неизвестное действие")
            return

        await callback.answer()

        if action == "done":
            response = "Отлично, шаг выполнен."
        else:
            response = "Понял, этот шаг не помог."

        step_index += 1

        if step_index >= len(steps):
            await state.update_data(step_index=step_index)
            await state.set_state(ConsultationStates.consultation_ready)

            await callback.message.answer(
                f"{response}\n\n"
                "Мы проверили все доступные шаги.\n"
                "Проблема ещё не решена? Напиши об этом, "
                "и мы попробуем подобрать другой способ."
            )
            return

        await state.update_data(step_index=step_index)

        await callback.message.answer(
            f"{response}\n\n"
            f"Шаг {step_index + 1} из {len(steps)}:\n"
            f"{steps[step_index]}",
            reply_markup=get_diagnostic_keyboard()
        )
    @dp.message(
        ConsultationStates.waiting_for_diagnostic,
        F.text
    )
    @dp.message(
        ConsultationStates.consultation_ready,
        F.text
    )
    async def process_diagnostic_question(
        message: Message,
        state: FSMContext
    ):
        data = await state.get_data()

        if state_data := data.get("category"):
            steps = DIAGNOSTIC_STEPS[state_data]
            step_index = data.get("step_index", 0)

            if step_index < len(steps):
                current_step = steps[step_index]
                current_text = (
                    f"Сейчас мы выполняем:\n{current_step}"
                )
            else:
                current_text = "Все доступные шаги диагностики завершены."
        else:
            current_text = "Активная консультация не найдена."

        await message.answer(
            "Я получил твоё сообщение!\n\n"
            f"{current_text}\n\n"
            "Пока я не подключён к ИИ, поэтому не могу "
            "дать полноценную консультацию.\n"
            "Текущий прогресс сохранён."
        )
               

    await bot.delete_webhook(drop_pending_updates=True)

    print("Бот запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())