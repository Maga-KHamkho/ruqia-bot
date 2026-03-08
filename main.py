import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from dotenv import load_dotenv

from data import (
    MAIN_MENU,
    AUDIO_MENU,
    AUDIO_CATEGORIES,
    CB_MENU_READ_RUQYA,
    CB_MENU_AUDIO,
    CB_MENU_QURAN,
    CB_MENU_SETTINGS,
)
from ruqyah_content import (
    RUQYAH_MENU,
    RUQYAH_AYAT,
    REPEAT_PREFIX,
    CB_RUQYAH_FAVORITES,
)


# ================= ИНСТРУКЦИЯ ПО ЗАПУСКУ =================
# 1) Установите зависимости:
#       pip install -r requirements.txt
# 2) В файле .env укажите ваш токен:
#       BOT_TOKEN=ВАШ_TELEGRAM_BOT_TOKEN_ЗДЕСЬ
# 3) Запустите бота командой:
#       python main.py
# ========================================================


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError(
        "Не найден BOT_TOKEN в .env. "
        "Добавьте строку вида BOT_TOKEN=ВАШ_TELEGRAM_BOT_TOKEN_ЗДЕСЬ"
    )


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


"""
Глобальные структуры для хранения пользовательских настроек и закладок.
Хранятся в памяти только на время работы бота.
"""
user_favorites: dict[int, set[str]] = {}
user_audio_only_mode: dict[int, bool] = {}


# callback-ключи для навигации и настроек
CB_BACK_TO_MAIN = "back_to_main"
CB_BACK_TO_SETTINGS = "back_to_settings"
CB_BACK_TO_RUQYAH = "back_to_ruqyah"

CB_SETTINGS_TIMER = "settings_timer"
CB_SETTINGS_AUDIO_ONLY = "settings_audio_only"

CB_TIMER_10 = "timer_10"
CB_TIMER_20 = "timer_20"
CB_TIMER_40 = "timer_40"

# Префикс для добавления аята в закладки
FAV_PREFIX = "fav_add:"


def build_main_menu() -> InlineKeyboardMarkup:
    """
    Строит главное меню бота на основе данных из data.MAIN_MENU.
    Каждая кнопка — это callback-кнопка.
    """
    keyboard: list[list[InlineKeyboardButton]] = []
    for text, callback_data in MAIN_MENU:
        keyboard.append(
            [InlineKeyboardButton(text=text, callback_data=callback_data)]
        )
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def build_audio_menu() -> InlineKeyboardMarkup:
    """
    Строит подменю для раздела «Слушать Аудио».
    """
    keyboard: list[list[InlineKeyboardButton]] = []
    for text, callback_data in AUDIO_MENU:
        keyboard.append(
            [InlineKeyboardButton(text=text, callback_data=callback_data)]
        )
    # Кнопка «Назад» для возврата в главное меню
    keyboard.append(
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=CB_BACK_TO_MAIN)]
    )
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def build_ruqyah_menu() -> InlineKeyboardMarkup:
    """
    Строит меню аятов для раздела «Читать Руқью».
    """
    keyboard: list[list[InlineKeyboardButton]] = []
    for text, callback_data in RUQYAH_MENU:
        keyboard.append(
            [InlineKeyboardButton(text=text, callback_data=callback_data)]
        )
    # Кнопка «Назад» для возврата в главное меню
    keyboard.append(
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=CB_BACK_TO_MAIN)]
    )
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def build_settings_menu(user_id: int) -> InlineKeyboardMarkup:
    """
    Меню настроек: таймер чтения, режим «Только аудио» и кнопка «Назад».
    """
    audio_only = user_audio_only_mode.get(user_id, False)
    audio_text = (
        "🎙 Режим «Только аудио»: Вкл"
        if audio_only
        else "🎙 Режим «Только аудио»: Выкл"
    )

    keyboard = [
        [InlineKeyboardButton(text="⏱ Таймер чтения", callback_data=CB_SETTINGS_TIMER)],
        [InlineKeyboardButton(text=audio_text, callback_data=CB_SETTINGS_AUDIO_ONLY)],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=CB_BACK_TO_MAIN)],
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def build_timer_menu() -> InlineKeyboardMarkup:
    """
    Меню выбора длительности таймера чтения.
    """
    keyboard = [
        [InlineKeyboardButton(text="10 мин", callback_data=CB_TIMER_10)],
        [InlineKeyboardButton(text="20 мин", callback_data=CB_TIMER_20)],
        [InlineKeyboardButton(text="40 мин", callback_data=CB_TIMER_40)],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=CB_BACK_TO_SETTINGS)],
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def build_favorites_menu(user_id: int) -> InlineKeyboardMarkup:
    """
    Меню «Мои закладки» — показывает сохранённые аята пользователя.
    """
    favorites = user_favorites.get(user_id, set())
    keyboard: list[list[InlineKeyboardButton]] = []

    for ayat_key in favorites:
        ayat = RUQYAH_AYAT.get(ayat_key)
        if not ayat:
            continue
        keyboard.append(
            [InlineKeyboardButton(text=ayat["title"], callback_data=ayat_key)]
        )

    keyboard.append(
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=CB_BACK_TO_RUQYAH)]
    )

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


async def send_ruqyah_ayah(callback: CallbackQuery, ayat_key: str) -> None:
    """
    Отправляет текст выбранного аята Рукъи и соответствующее аудио.
    Под сообщением добавляет кнопки «Повторить аят» и «В закладки».
    Учитывает режим «Только аудио».
    """
    ayat = RUQYAH_AYAT.get(ayat_key)
    if not ayat:
        await callback.answer("Аят не найден.", show_alert=True)
        return

    title = ayat["title"]
    arabic = ayat["arabic"]
    translation = ayat["translation"]
    audio_url = ayat["audio_url"]

    text = f"{title}\n\n{arabic}\n\nПеревод на русский:\n{translation}"

    user_id = callback.from_user.id
    audio_only = user_audio_only_mode.get(user_id, False)

    # Кнопка для повтора аята
    repeat_button = InlineKeyboardButton(
        text="Повторить аят",
        callback_data=f"{REPEAT_PREFIX}{ayat_key}",
    )
    # Кнопка для добавления аята в закладки
    fav_button = InlineKeyboardButton(
        text="⭐ В закладки",
        callback_data=f"{FAV_PREFIX}{ayat_key}",
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[repeat_button, fav_button]],
    )

    if audio_only:
        # В режиме «Только аудио» отправляем только аудио с кнопками
        await callback.message.answer_audio(
            audio_url,
            caption=title,
            reply_markup=keyboard,
        )
    else:
        # Сначала аудио, затем подробный текст с переводом и кнопками
        await callback.message.answer_audio(audio_url, caption=title)
        await callback.message.answer(text, reply_markup=keyboard)

    await callback.answer()


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """
    Обработчик команды /start.
    Показывает приветствие и главное меню.
    """
    text = (
        "Ассаляму алейкум! Добро пожаловать в Ruqia.\n"
        "Выберите раздел из меню ниже:"
    )
    await message.answer(text, reply_markup=build_main_menu())


@dp.callback_query(F.data == CB_MENU_AUDIO)
async def on_menu_audio(callback: CallbackQuery) -> None:
    """
    Нажатие на пункт «🎧 Слушать Аудио» в главном меню.
    Показывает подкатегории аудио-рукъий.
    """
    await callback.message.answer(
        "Выберите категорию аудио рукъи:",
        reply_markup=build_audio_menu(),
    )
    await callback.answer()


@dp.callback_query(F.data == CB_MENU_READ_RUQYA)
async def on_menu_read_ruqya(callback: CallbackQuery) -> None:
    """
    Нажатие на пункт «📖 Читать Руқью» в главном меню.
    Показывает список аятов, используемых в рукъе.
    """
    await callback.message.answer(
        "Выберите аят для чтения Руқьи:",
        reply_markup=build_ruqyah_menu(),
    )
    await callback.answer()


@dp.callback_query(F.data == CB_MENU_QURAN)
async def on_menu_quran(callback: CallbackQuery) -> None:
    """
    Заглушка для раздела «📚 Коран».
    Можно будет добавить выбор сур и аятов.
    """
    await callback.message.answer(
        "Раздел «Коран» пока в разработке.",
        reply_markup=build_main_menu(),
    )
    await callback.answer()


@dp.callback_query(F.data == CB_MENU_SETTINGS)
async def on_menu_settings(callback: CallbackQuery) -> None:
    """
    Раздел «⚙️ Настройки».
    Здесь настраивается таймер чтения и режим «Только аудио».
    """
    await callback.message.answer(
        "Настройки бота Ruqia:",
        reply_markup=build_settings_menu(callback.from_user.id),
    )
    await callback.answer()


@dp.callback_query(F.data == CB_SETTINGS_TIMER)
async def on_settings_timer(callback: CallbackQuery) -> None:
    """
    Открывает меню выбора длительности таймера чтения.
    """
    await callback.message.answer(
        "Выберите длительность таймера для чтения Руқьи:",
        reply_markup=build_timer_menu(),
    )
    await callback.answer()


async def start_timer(chat_id: int, minutes: int) -> None:
    """
    Фоновая задача таймера: ждёт указанное время и отправляет напоминание.
    """
    await asyncio.sleep(minutes * 60)
    try:
        await bot.send_message(
            chat_id,
            f"⏱ Таймер на {minutes} минут завершён. "
            f"Продолжайте Руқью с поминанием Аллаха.",
        )
    except Exception:
        logging.exception("Не удалось отправить сообщение таймера")


@dp.callback_query(F.data.in_({CB_TIMER_10, CB_TIMER_20, CB_TIMER_40}))
async def on_timer_selected(callback: CallbackQuery) -> None:
    """
    Обрабатывает выбор конкретного таймера (10, 20 или 40 минут).
    """
    mapping = {
        CB_TIMER_10: 10,
        CB_TIMER_20: 20,
        CB_TIMER_40: 40,
    }
    minutes = mapping.get(callback.data)
    if not minutes:
        await callback.answer()
        return

    asyncio.create_task(start_timer(callback.message.chat.id, minutes))
    await callback.answer(f"Таймер на {minutes} минут запущен.")


@dp.callback_query(F.data == CB_SETTINGS_AUDIO_ONLY)
async def on_settings_audio_only(callback: CallbackQuery) -> None:
    """
    Переключает режим «Только аудио» для текущего пользователя.
    """
    user_id = callback.from_user.id
    current = user_audio_only_mode.get(user_id, False)
    new_state = not current
    user_audio_only_mode[user_id] = new_state

    state_text = "включён" if new_state else "выключен"

    await callback.message.answer(
        f"Режим «Только аудио» {state_text}.",
        reply_markup=build_settings_menu(user_id),
    )
    await callback.answer()


@dp.callback_query(F.data.in_(list(RUQYAH_AYAT.keys())))
async def on_ruqyah_ayat(callback: CallbackQuery) -> None:
    """
    Обработчик выбора конкретного аята Рукъи из меню.
    """
    await send_ruqyah_ayah(callback, callback.data)


@dp.callback_query(F.data == CB_RUQYAH_FAVORITES)
async def on_ruqyah_favorites(callback: CallbackQuery) -> None:
    """
    Меню «Мои закладки» — показывает сохранённые аята.
    """
    user_id = callback.from_user.id
    favorites = user_favorites.get(user_id, set())

    if not favorites:
        await callback.message.answer(
            "У вас пока нет закладок.",
            reply_markup=build_ruqyah_menu(),
        )
        await callback.answer()
        return

    await callback.message.answer(
        "Ваши закладки:",
        reply_markup=build_favorites_menu(user_id),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith(REPEAT_PREFIX))
async def on_ruqyah_repeat(callback: CallbackQuery) -> None:
    """
    Обработчик нажатия на кнопку «Повторить аят».
    Из callback_data извлекается ключ аята и он отправляется ещё раз.
    """
    prefix = REPEAT_PREFIX
    data = callback.data or ""
    if not data.startswith(prefix):
        await callback.answer()
        return

    ayat_key = data[len(prefix) :]
    await send_ruqyah_ayah(callback, ayat_key)


@dp.callback_query(F.data.startswith(FAV_PREFIX))
async def on_ruqyah_add_favorite(callback: CallbackQuery) -> None:
    """
    Добавляет выбранный аят в закладки пользователя.
    """
    data = callback.data or ""
    if not data.startswith(FAV_PREFIX):
        await callback.answer()
        return

    ayat_key = data[len(FAV_PREFIX) :]
    if ayat_key not in RUQYAH_AYAT:
        await callback.answer("Аят не найден.", show_alert=True)
        return

    user_id = callback.from_user.id
    user_favorites.setdefault(user_id, set()).add(ayat_key)
    await callback.answer("Сура добавлена в закладки.")


@dp.callback_query(F.data.in_(list(AUDIO_CATEGORIES.keys())))
async def on_audio_category(callback: CallbackQuery) -> None:
    """
    Обрабатывает нажатия на кнопки подменю аудио-рукъий.
    По callback_data определяет категорию и отправляет соответствующее аудио.
    """
    category = AUDIO_CATEGORIES.get(callback.data)
    if not category:
        await callback.answer("Неизвестная категория.", show_alert=True)
        return

    title = category["title"]
    url = category["url"]

    await callback.message.answer_audio(
        url,
        caption=title,
    )
    await callback.answer()


@dp.callback_query(F.data == CB_BACK_TO_MAIN)
async def on_back_to_main(callback: CallbackQuery) -> None:
    """
    Обработчик кнопки «Назад» для возврата в главное меню.
    """
    await callback.message.answer(
        "Главное меню:",
        reply_markup=build_main_menu(),
    )
    await callback.answer()


@dp.callback_query(F.data == CB_BACK_TO_SETTINGS)
async def on_back_to_settings(callback: CallbackQuery) -> None:
    """
    Обработчик кнопки «Назад» из меню таймеров в настройки.
    """
    user_id = callback.from_user.id
    await callback.message.answer(
        "Настройки бота Ruqia:",
        reply_markup=build_settings_menu(user_id),
    )
    await callback.answer()


@dp.callback_query(F.data == CB_BACK_TO_RUQYAH)
async def on_back_to_ruqyah(callback: CallbackQuery) -> None:
    """
    Обработчик кнопки «Назад» из меню закладок в меню аятов.
    """
    await callback.message.answer(
        "Выберите аят для чтения Руқьи:",
        reply_markup=build_ruqyah_menu(),
    )
    await callback.answer()


@dp.message(F.text)
async def fallback_text(message: Message) -> None:
    """
    Резервный обработчик текстовых сообщений.
    Подсказывает пользователю воспользоваться меню с кнопками.
    """
    await message.answer(
        "Пожалуйста, используйте кнопки меню ниже для навигации по боту."
    )


async def main() -> None:
    """
    Точка входа для запуска бота.
    """
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

