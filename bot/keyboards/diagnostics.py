from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_diagnostic_keyboard():
    keyboard = InlineKeyboardMarkup(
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
            ]
        ]
    )

    return keyboard