import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram_sqlite_storage.sqlitestore import SQLStorage
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv

from bot.services.ai import ask_gigachat, GigaChatError
from bot.services.prompts import SYSTEM_PROMPT

from bot.database.database import (
    DB_PATH,
    init_db,
    save_consultation,
    cancel_consultation,
    finish_consultation,
    get_statistics
)

from bot.keyboards.diagnostics import (
    get_diagnostic_keyboard,
    get_consultation_result_keyboard
)

from bot.keyboards.categories import get_categories_keyboard
from bot.states import ConsultationStates

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()

async def get_ai_response(state: FSMContext, user_text: str):
    data = await state.get_data()

    history = data.get("ai_messages")

    if not history:
        category = data.get("category", "Не указана")

        system_message = (
            SYSTEM_PROMPT
            + f"\n\nКатегория проблемы пользователя: {category}."
        )

        history = [
            {
                "role": "system",
                "content": system_message
            }
        ]

    history.append({
        "role": "user",
        "content": user_text
    })

    history = [history[0]] + history[1:][-20:]

    await state.update_data(ai_messages=history)

    answer = await ask_gigachat(history)

    history.append({
        "role": "assistant",
        "content": answer
    })

    await state.update_data(ai_messages=history)

    return answer

async def main():
    init_db()

    if not BOT_TOKEN:
        raise ValueError("Не найден BOT_TOKEN в файле .env")

    bot = Bot(token=BOT_TOKEN)

    storage = SQLStorage(
        DB_PATH,
        serializing_method="json"
    )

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
    @dp.message(Command("stats"))
    async def cmd_stats(message: Message):
        if not ADMIN_ID or str(message.from_user.id) != ADMIN_ID:
            await message.answer(
                "Команда доступна только администратору."
            )
            return

        stats = get_statistics()

        await message.answer(
            "📊 Статистика работы бота\n\n"
            f"Всего обращений: {stats['total']}\n"
            f"Успешно решено: {stats['completed']}\n"
            f"Отменено: {stats['cancelled']}\n\n"
            f"Процент успешных консультаций: "
            f"{stats['success_rate']}%"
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
    async def process_category(
        callback: CallbackQuery,
        state: FSMContext
    ):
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

        await state.clear()
        await state.update_data(category=category)

        await state.set_state(
            ConsultationStates.waiting_for_problem
        )

        await callback.answer()

        await callback.message.answer(
            f"Вы выбрали категорию: {category}.\n\n"
            "Теперь подробно опишите свою проблему."
        )

    @dp.message(
        ConsultationStates.waiting_for_problem,
        F.text
    )
    async def process_problem(
        message: Message,
        state: FSMContext
    ):
        problem_description = message.text.strip()

        if len(problem_description) < 5:
            await message.answer(
                "Пожалуйста, опиши проблему немного подробнее."
            )
            return

        data = await state.get_data()

        consultation_id = save_consultation(
            user_id=message.from_user.id,
            category=data["category"],
            problem_description=problem_description
        )

        await state.update_data(
            consultation_id=consultation_id,
            problem_description=problem_description
        )

        await state.set_state(
            ConsultationStates.waiting_for_diagnostic
        )

        await message.answer(
            "Консультация сохранена!\n\n"
            "Анализирую твою проблему..."
        )

        try:
            answer = await get_ai_response(
                state,
                f"Моя проблема: {problem_description}. "
                "Начни диагностику. Если информации недостаточно, "
                "задай уточняющий вопрос. Если достаточно, предложи "
                "первый безопасный диагностический шаг."
            )

            await message.answer(
                answer,
                reply_markup=get_diagnostic_keyboard()
            )

        except GigaChatError as error:
            print(f"Ошибка GigaChat: {error}")

            await message.answer(
                "Не удалось связаться с ИИ-помощником.\n"
                "Твоя консультация сохранена. "
                "Попробуй отправить сообщение ещё раз."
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

        await callback.answer()

        if action == "done":
            user_text = (
                "Я выполнил предложенный диагностический шаг. "
                "Уточни у меня результат, если я его ещё не сообщил."
            )

        elif action == "failed":
            user_text = (
                "Предложенный диагностический шаг не помог. "
                "Проанализируй ситуацию и предложи следующий "
                "подходящий шаг."
            )

        elif action == "help":
            user_text = (
                "Я не понимаю, как выполнить текущую инструкцию. "
                "Объясни её более подробно и простыми словами, "
                "по порядку."
            )

        else:
            await callback.answer("Неизвестное действие")
            return

        await callback.message.answer("Подготавливаю ответ...")

        try:
            answer = await get_ai_response(state, user_text)

            await callback.message.answer(
                answer,
                reply_markup=get_diagnostic_keyboard()
            )

        except GigaChatError as error:
            print(f"Ошибка GigaChat: {error}")

            await callback.message.answer(
                "Не удалось получить ответ от ИИ. "
                "Попробуй отправить сообщение ещё раз."
            )

    @dp.message(
        ConsultationStates.waiting_for_diagnostic,
        F.text
    )
    async def process_diagnostic_question(
        message: Message,
        state: FSMContext
    ):
        try:
            answer = await get_ai_response(
                state,
                message.text.strip()
            )

            await message.answer(
                answer,
                reply_markup=get_diagnostic_keyboard()
            )

        except GigaChatError as error:
            print(f"Ошибка GigaChat: {error}")

            await message.answer(
                "Не удалось получить ответ от ИИ. "
                "Попробуй отправить сообщение ещё раз."
            )

    @dp.callback_query(
        ConsultationStates.waiting_for_diagnostic,
        F.data == "consultation:finish"
    )
    async def process_consultation_finish(
        callback: CallbackQuery,
        state: FSMContext
    ):
        await state.set_state(
            ConsultationStates.consultation_ready
        )

        await callback.answer()

        await callback.message.edit_reply_markup(
            reply_markup=None
        )

        await callback.message.answer(
            "Удалось ли решить твою проблему?",
            reply_markup=get_consultation_result_keyboard()
        )

    @dp.callback_query(
        F.data == "consultation:cancel"
    )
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
        F.data.in_({
            "consultation:solved",
            "consultation:unresolved"
        })
    )
    async def process_consultation_result(
        callback: CallbackQuery,
        state: FSMContext
    ):
        data = await state.get_data()
        consultation_id = data.get("consultation_id")

        if not consultation_id:
            await callback.answer(
                "Консультация не найдена."
            )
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
                "Понял. К сожалению, проблема осталась.\n\n"
                "Консультация завершена и сохранена в истории.\n"
                "Чтобы начать новую, отправь /start."
            )

        finish_consultation(
            consultation_id,
            status
        )

        await state.clear()

        await callback.answer("Результат сохранён.")

        await callback.message.edit_text(response)

    await bot.delete_webhook(drop_pending_updates=True)

    print("Бот запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
