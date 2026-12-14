import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram_sqlite_storage.sqlitestore import SQLStorage
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv

from bot.services.diagnostics import DIAGNOSTIC_STEPS
from bot.database.database import DB_PATH, init_db
from bot.database.database import (
    save_consultation,
    cancel_consultation,
    finish_consultation
)

from bot.keyboards.diagnostics import (
    get_diagnostic_keyboard,
    get_consultation_result_keyboard
)
from bot.keyboards.categories import get_categories_keyboard
from bot.states import ConsultationStates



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
    async def cmd_cancel(message: Message, state: FSMContext):
        data = await state.get_data()
        consultation_id = data.get("consultation_id")

        if consultation_id:
            cancel_consultation(consultation_id)

        await state.clear()

        await message.answer(
            "Консультация отменена.\n"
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

            await callback.message.edit_reply_markup(
                reply_markup=None
            )

            await callback.message.answer(
                f"{response}\n\n"
                "Мы проверили все доступные шаги диагностики.\n\n"
                "Удалось ли решить твою проблему?",
                reply_markup=get_consultation_result_keyboard()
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
    @dp.callback_query(F.data == "consultation:cancel")
    async def process_consultation_cancel(
        callback: CallbackQuery,
        state: FSMContext
    ):
        data = await state.get_data()
        consultation_id = data.get("consultation_id")

        if consultation_id:
            cancel_consultation(consultation_id)

        await state.clear()
        await callback.answer("Консультация отменена.")

        await callback.message.edit_text(
            "🗑️ Консультация отменена.\n\n"
            "Чтобы начать заново, отправь /start."
        )

    @dp.callback_query(
    ConsultationStates.consultation_ready,
    F.data.in_({"consultation:solved", "consultation:unresolved"})
    )
    async def process_consultation_result(
        callback: CallbackQuery,
        state: FSMContext
    ):
        data = await state.get_data()
        consultation_id = data.get("consultation_id")

        if not consultation_id:
            await callback.answer("Консультация не найдена.")
            return

        if callback.data == "consultation:solved":
            status = "completed"
            response = (
                "🎉 Отлично! Рад, что проблема решена.\n\n"
                "Консультация успешно завершена.\n"
                "Чтобы начать новую, отправь /start."
            )
        else:
            status = "unresolved"
            response = (
                "Понял. К сожалению, предложенные шаги не помогли.\n\n"
                "Консультация завершена и сохранена в истории.\n"
                "Чтобы начать новую, отправь /start."
            )

        finish_consultation(consultation_id, status)

        await state.clear()
        await callback.answer("Результат сохранён.")

        await callback.message.edit_text(response)


    await bot.delete_webhook(drop_pending_updates=True)

    print("Бот запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())