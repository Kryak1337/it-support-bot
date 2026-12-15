# Установка и запуск

Инструкция рассчитана на Windows и PowerShell.

## Требования

- Python 3.10 или новее и Git.
- Telegram-аккаунт и токен бота от [@BotFather](https://t.me/BotFather).
- Доступ к GigaChat API и учётные данные API.
- Доверенный сертификат для HTTPS-подключения к GigaChat.

## 1. Получение проекта

~~~powershell
git clone https://github.com/Kryak1337/it-support-bot.git
cd it-support-bot
~~~

## 2. Виртуальное окружение и зависимости

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
~~~

Если PowerShell блокирует активацию, используйте командную строку:

~~~cmd
.venv\Scripts\activate.bat
~~~

В проекте используются aiogram 3, python-dotenv, aiogram-sqlite-storage и httpx.

## 3. Переменные окружения

Скопируйте шаблон:

~~~powershell
Copy-Item .env.example .env
~~~

Заполните .env:

~~~env
BOT_TOKEN=your_telegram_bot_token
GIGACHAT_CREDENTIALS=your_gigachat_api_credentials
GIGACHAT_SCOPE=GIGACHAT_API_PERS
GIGACHAT_MODEL=GigaChat-3-Ultra
ADMIN_ID=your_telegram_user_id
~~~

- BOT_TOKEN — токен Telegram-бота от BotFather.
- GIGACHAT_CREDENTIALS — учётные данные для GigaChat API.
- GIGACHAT_SCOPE — область доступа; по умолчанию GIGACHAT_API_PERS.
- GIGACHAT_MODEL — используемая модель; по умолчанию GigaChat-3-Ultra.
- ADMIN_ID — числовой Telegram ID администратора, которому разрешена команда /stats. Значение необязательно для обычной работы бота, но без него команда недоступна.

Получайте учётные данные в официальном кабинете разработчика GigaChat. Узнать свой Telegram ID можно с помощью специального бота для просмотра ID. Не публикуйте токены и ключи и не отправляйте их в переписку.

## 4. Сертификат GigaChat

HTTPX проверяет TLS-соединение с отдельным сертификатом. Получите актуальный доверенный сертификат из официального источника GigaChat и сохраните его по пути:

~~~text
certs/russian_trusted_root_ca_pem.crt
~~~

Путь задан в bot/services/ai.py. Если файла нет, сервис вернёт ошибку. Не отключайте проверку TLS для обхода проблемы. Каталог certs не предназначен для публикации локальных файлов.

## 5. Запуск

~~~powershell
python main.py
~~~

При успешном запуске в терминале появится сообщение «Бот запущен!». Терминал и процесс Python должны оставаться запущенными, пока бот нужен.

## 6. База данных

При запуске функция init_db() создаёт таблицу consultations в SQLite-файле bot/database/bot_data.db. Создавать файл вручную не нужно. В этом же файле хранится FSM-состояние через aiogram-sqlite-storage.

## 7. Проверка

1. Отправьте боту /start и выберите категорию.
2. Опишите проблему (не менее пяти символов).
3. Убедитесь, что обращение сохранено и получен ответ GigaChat.
4. Ответьте на диагностический шаг кнопкой или обычным текстом.
5. Завершите консультацию и выберите результат.
6. Если настроен ADMIN_ID, отправьте /stats от имени указанного администратора и проверьте сводные показатели.

## Решение проблем

- **Не найден BOT_TOKEN.** Проверьте расположение .env и имя переменной.
- **Не найден GIGACHAT_CREDENTIALS.** Проверьте доступ к GigaChat API и значение переменной.
- **Команда /stats недоступна.** Проверьте, что ADMIN_ID содержит ваш числовой Telegram ID без пробелов и что команда отправлена с соответствующего аккаунта.
- **Не найден сертификат.** Проверьте имя и расположение файла в certs.
- **Ошибка HTTP от GigaChat.** Проверьте доступность API, учётные данные и область доступа.
- **ModuleNotFoundError.** Активируйте виртуальное окружение и выполните python -m pip install -r requirements.txt.
- **Бот не отвечает.** Проверьте токен, интернет-соединение и сообщение о запуске. Не запускайте несколько экземпляров с одним токеном.
