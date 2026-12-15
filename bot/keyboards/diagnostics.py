from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_diagnostic_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Я сделал",
                    callback_data="diagnostic:done"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Не помогло",
                    callback_data="diagnostic:failed"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❓ Не понимаю, куда нажимать",
                    callback_data="diagnostic:help"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏁 Завершить консультацию",
                    callback_data="consultation:finish"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🗑️ Отменить консультацию",
                    callback_data="consultation:cancel"
                )
            ]
        ]
    )


def get_consultation_result_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Да, проблема решена",
                    callback_data="consultation:solved"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Нет, проблема осталась",
                    callback_data="consultation:unresolved"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🗑️ Отменить консультацию",
                    callback_data="consultation:cancel"
                )
            ]
        ]
    )
