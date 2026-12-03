
import telebot
from telebot import types
import requests
import random
import html

# ==============================
# НАСТРОЙКИ
# ==============================

API_TOKEN = "9206721430:AAFKjy48CQ4Tkzt4HzDowVhVf0OyB0r6uww"

bot = telebot.TeleBot(API_TOKEN)

TRANSLATE_URL = "https://api.mymemory.translated.net/get"

SOURCE_LANG = "ru"

LANGUAGES = {
    "🇬🇧 Английский": "en",
    "🇰🇬 Кыргызский": "ky",
    "🇹🇷 Турецкий": "tr",
    "🇩🇪 Немецкий": "de",
    "🇫🇷 Французский": "fr",
    "🇪🇸 Испанский": "es",
    "🇨🇳 Китайский": "zh-CN",
    "🇯🇵 Японский": "ja",
    "🇰🇷 Корейский": "ko"
}

MENU_BUTTONS = {
    "📝 Перевести текст",
    "📚 История переводов",
    "⏰ Напоминания",
    "🔢 Угадай число",
    "Добавить напоминание",
    "Посмотреть напоминания"
}

translation_history = {}
user_settings = {}
guessing_games = {}


# ==============================
# УПРАВЛЕНИЕ СОСТОЯНИЯМИ
# ==============================

def reset_user_modes(user_id):
    user_settings.setdefault(user_id, {})

    user_settings[user_id]["choosing_language"] = False
    # user_settings[user_id]["awaiting_translation"] = False
    user_settings[user_id]["adding_reminder"] = False

    guessing_games.pop(user_id, None)


# ==============================
# РАЗДЕЛЕНИЕ ДЛИННОГО ТЕКСТА
# ==============================

def split_text_by_bytes(text, max_bytes=450):
    chunks = []
    current = ""
    current_bytes = 0

    for char in text:
        char_size = len(char.encode("utf-8"))

        if current_bytes + char_size > max_bytes:
            chunks.append(current)
            current = char
            current_bytes = char_size
        else:
            current += char
            current_bytes += char_size

    if current:
        chunks.append(current)

    return chunks


# ==============================
# ПЕРЕВОД ЧЕРЕЗ MYMEMORY
# ==============================

def translate_text(text, target_lang):
    chunks = split_text_by_bytes(text)
    translated_parts = []

    for chunk in chunks:
        params = {
            "q": chunk,
            "langpair": f"{SOURCE_LANG}|{target_lang}",
            "mt": "1"
        }

        response = requests.get(
            TRANSLATE_URL,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()
        print("Языковая пара:", params["langpair"])

        print(
            "Ответ переводчика:",
            data.get("responseData", {}).get("translatedText")
        )

        print("Ответ API:", data)

        if str(data.get("responseStatus")) != "200":
            error = data.get(
                "responseDetails",
                "Неизвестная ошибка перевода"
            )
            raise RuntimeError(error)

        translated = data["responseData"]["translatedText"]

        translated_parts.append(
            html.unescape(translated)
        )

    return "".join(translated_parts)


# ==============================
# ОТПРАВКА ДЛИННЫХ СООБЩЕНИЙ
# ==============================

def send_long_text(message, text):
    max_length = 4000

    for start in range(0, len(text), max_length):
        part = text[start:start + max_length]

        bot.send_message(
            message.chat.id,
            part,
            reply_to_message_id=message.message_id if start == 0 else None
        )


# ==============================
# ГЛАВНОЕ МЕНЮ
# ==============================

@bot.message_handler(commands=["start"])
def handle_start(message):
    user_id = message.chat.id

    reset_user_modes(user_id)

    markup = types.ReplyKeyboardMarkup(
        row_width=1,
        resize_keyboard=True
    )

    translate_button = types.KeyboardButton("📝 Перевести текст")
    history_button = types.KeyboardButton("📚 История переводов")
    reminder_button = types.KeyboardButton("⏰ Напоминания")
    guess_number_button = types.KeyboardButton("🔢 Угадай число")

    markup.add(
        translate_button,
        history_button,
        reminder_button,
        guess_number_button
    )

    bot.reply_to(
        message,
        "Привет! Я бот-переводчик и ассистент.\n"
        "Выбери опцию для продолжения:",
        reply_markup=markup
    )


# ==============================
# ВЫБОР ЯЗЫКА
# ==============================

@bot.message_handler(
    func=lambda message: message.text == "📝 Перевести текст"
)
def handle_translate_prompt(message):
    user_id = message.chat.id

    reset_user_modes(user_id)

    user_settings[user_id]["choosing_language"] = True

    markup = types.ReplyKeyboardMarkup(
        row_width=2,
        resize_keyboard=True
    )

    buttons = [
        types.KeyboardButton(language)
        for language in LANGUAGES
    ]

    markup.add(*buttons)

    bot.reply_to(
        message,
        "🌍 Выберите язык перевода:",
        reply_markup=markup
    )


@bot.message_handler(
    func=lambda message: (
        message.text not in MENU_BUTTONS
        and user_settings.get(
            message.chat.id, {}
        ).get("choosing_language", False)
    ),
    content_types=["text"]
)
@bot.message_handler(
    func=lambda message: (
        message.text not in MENU_BUTTONS
        and user_settings.get(
            message.chat.id, {}
        ).get("choosing_language", False)
    ),
    content_types=["text"]
)
def handle_language_choice(message):
    user_id = message.chat.id

    if message.text not in LANGUAGES:
        bot.reply_to(
            message,
            "Пожалуйста, выберите язык с клавиатуры."
        )
        return

    target_lang = LANGUAGES[message.text]

    user_settings[user_id]["target_lang"] = target_lang
    user_settings[user_id]["choosing_language"] = False
    user_settings[user_id]["awaiting_translation"] = True

    # Возвращаем главное меню
    markup = types.ReplyKeyboardMarkup(
        row_width=1,
        resize_keyboard=True
    )

    markup.add(
        types.KeyboardButton("📝 Перевести текст"),
        types.KeyboardButton("📚 История переводов"),
        types.KeyboardButton("⏰ Напоминания"),
        types.KeyboardButton("🔢 Угадай число")
    )

    bot.reply_to(
        message,
        f"✅ Выбран язык: {message.text}\n\n"
        "Теперь отправляйте текст для перевода. "
        "Можете отправлять несколько сообщений подряд.",
        reply_markup=markup
    )


# ==============================
# ПЕРЕВОД ТЕКСТА
# ==============================

@bot.message_handler(
    func=lambda message: (
        message.text not in MENU_BUTTONS
        and user_settings.get(
            message.chat.id, {}
        ).get("awaiting_translation", False)
    ),
    content_types=["text"]
)
def handle_translation(message):
    user_id = message.chat.id
    user_text = message.text.strip()

    if not user_text:
        bot.reply_to(
            message,
            "Отправь непустой текст."
        )
        return

    try:
        target_lang = user_settings[user_id]["target_lang"]

        bot.send_chat_action(
            message.chat.id,
            "typing"
        )

        translated_text = translate_text(
            user_text,
            target_lang
        )

        if not translated_text.strip():
            bot.reply_to(
                message,
                "Сервис вернул пустой перевод."
            )
            return

        user_settings[user_id]["awaiting_translation"] = False

        send_long_text(message, translated_text)

        if user_id not in translation_history:
            translation_history[user_id] = []

        translation_history[user_id].append(
            (user_text, translated_text)
        )

    except requests.RequestException as error:
        print("Ошибка подключения:", error)

        bot.reply_to(
            message,
            "Не удалось подключиться к сервису перевода.\n"
            "Попробуй ещё раз."
        )

    except (RuntimeError, ValueError, KeyError, TypeError) as error:
        print("Ошибка перевода:", error)

        bot.reply_to(
            message,
            "Не удалось перевести текст.\n"
            "Попробуй ещё раз."
        )


# ==============================
# ИСТОРИЯ ПЕРЕВОДОВ
# ==============================

@bot.message_handler(
    func=lambda message: message.text == "📚 История переводов"
)
def handle_history(message):
    user_id = message.chat.id

    reset_user_modes(user_id)

    if user_id in translation_history:
        history = translation_history[user_id]

        history_text = "\n\n".join(
            [
                f"Оригинал: {original}\n"
                f"Перевод: {translated}"
                for original, translated in history[-10:]
            ]
        )

        send_long_text(
            message,
            f"📚 История переводов:\n\n{history_text}"
        )

    else:
        bot.reply_to(
            message,
            "У вас пока нет истории переводов."
        )


# ==============================
# НАПОМИНАНИЯ
# ==============================

@bot.message_handler(
    func=lambda message: message.text == "⏰ Напоминания"
)
def handle_reminders(message):
    user_id = message.chat.id

    reset_user_modes(user_id)

    markup = types.ReplyKeyboardMarkup(
        row_width=1,
        resize_keyboard=True
    )

    add_button = types.KeyboardButton("Добавить напоминание")
    view_button = types.KeyboardButton("Посмотреть напоминания")

    markup.add(
        add_button,
        view_button
    )

    bot.reply_to(
        message,
        "⏰ Выберите действие:",
        reply_markup=markup
    )


@bot.message_handler(
    func=lambda message: message.text == "Добавить напоминание"
)
def handle_add_reminder_prompt(message):
    user_id = message.chat.id

    reset_user_modes(user_id)

    user_settings[user_id]["adding_reminder"] = True

    bot.reply_to(
        message,
        "Введите текст напоминания:"
    )


@bot.message_handler(
    func=lambda message: (
        message.text not in MENU_BUTTONS
        and user_settings.get(
            message.chat.id, {}
        ).get("adding_reminder", False)
    ),
    content_types=["text"]
)
def handle_add_reminder(message):
    user_id = message.chat.id

    reminder_text = message.text.strip()

    if not reminder_text:
        bot.reply_to(
            message,
            "Напоминание не может быть пустым."
        )
        return

    user_settings[user_id]["adding_reminder"] = False

    if "reminders" not in user_settings[user_id]:
        user_settings[user_id]["reminders"] = []

    user_settings[user_id]["reminders"].append(
        reminder_text
    )

    bot.reply_to(
        message,
        "✅ Напоминание добавлено."
    )


@bot.message_handler(
    func=lambda message: message.text == "Посмотреть напоминания"
)
def handle_view_reminders(message):
    user_id = message.chat.id

    reset_user_modes(user_id)

    reminders = user_settings.get(
        user_id, {}
    ).get("reminders", [])

    if reminders:
        reminders_text = "\n".join(
            [
                f"{index + 1}. {reminder}"
                for index, reminder in enumerate(reminders)
            ]
        )

        bot.reply_to(
            message,
            f"Ваши напоминания:\n\n{reminders_text}"
        )

    else:
        bot.reply_to(
            message,
            "У вас пока нет напоминаний."
        )


# ==============================
# ИГРА «УГАДАЙ ЧИСЛО»
# ==============================

@bot.message_handler(
    func=lambda message: message.text == "🔢 Угадай число"
)
def handle_guess_number_prompt(message):
    user_id = message.chat.id

    reset_user_modes(user_id)

    guessing_games[user_id] = {
        "number": random.randint(1, 100),
        "attempts": 0
    }

    bot.reply_to(
        message,
        "🔢 Я загадал число от 1 до 100.\n"
        "Попробуй угадать!"
    )


@bot.message_handler(
    func=lambda message: (
        message.chat.id in guessing_games
        and message.text not in MENU_BUTTONS
    ),
    content_types=["text"]
)
def handle_guess_number(message):
    user_id = message.chat.id

    game = guessing_games[user_id]

    try:
        guess = int(message.text)

    except (ValueError, TypeError):
        bot.reply_to(
            message,
            "Пожалуйста, введи число."
        )
        return

    if guess < 1 or guess > 100:
        bot.reply_to(
            message,
            "Введите число от 1 до 100."
        )
        return

    game["attempts"] += 1

    if guess == game["number"]:
        bot.reply_to(
            message,
            f"🎉 Поздравляю! Ты угадал число "
            f"{game['number']} за {game['attempts']} попыток!"
        )

        del guessing_games[user_id]

    elif guess < game["number"]:
        bot.reply_to(
            message,
            "Моё число больше."
        )

    else:
        bot.reply_to(
            message,
            "Моё число меньше."
        )


# ==============================
# НЕИЗВЕСТНЫЕ СООБЩЕНИЯ
# ==============================

@bot.message_handler(func=lambda message: True)
def handle_default(message):
    bot.reply_to(
        message,
        "Пожалуйста, выбери действие в меню."
    )


# ==============================
# ЗАПУСК БОТА
# ==============================

if __name__ == "__main__":
    print("Бот запущен!")

    bot.infinity_polling()
