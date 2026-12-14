from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_categories_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🖥 Компьютер и комплектующие",
                    callback_data="category:computer"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🪟 Windows",
                    callback_data="category:windows"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🌐 Интернет",
                    callback_data="category:internet"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📦 Программы и приложения",
                    callback_data="category:software"
                )
            ],
        ]
    )

    return keyboard
