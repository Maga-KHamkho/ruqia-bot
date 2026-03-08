"""
data.py

Здесь хранится структура меню и тестовые ссылки на аудио.
Все callback_data вынесены в константы, чтобы было проще поддерживать.
"""

# callback-ключи для главного меню
CB_MENU_READ_RUQYA = "menu_read_ruqya"
CB_MENU_AUDIO = "menu_audio"
CB_MENU_QURAN = "menu_quran"
CB_MENU_SETTINGS = "menu_settings"

# callback-ключи для подменю «Слушать Аудио»
CB_AUDIO_SIHR = "audio_sihir"
CB_AUDIO_JINN = "audio_jinn"
CB_AUDIO_EYEVIL = "audio_eye"
CB_AUDIO_GENERAL = "audio_general"


# Главное меню: текст кнопки + callback_data
MAIN_MENU = [
    ("📖 Читать Руқью", CB_MENU_READ_RUQYA),
    ("🎧 Слушать Аудио", CB_MENU_AUDIO),
    ("📚 Коран", CB_MENU_QURAN),
    ("⚙️ Настройки", CB_MENU_SETTINGS),
]


# Подменю для раздела «Слушать Аудио»
AUDIO_MENU = [
    ("От сихра", CB_AUDIO_SIHR),
    ("От джиннов", CB_AUDIO_JINN),
    ("От сглаза", CB_AUDIO_EYEVIL),
    ("Общая Руқья", CB_AUDIO_GENERAL),
]


# Тестовые ссылки на аудио с mp3quran.net
# В реальном проекте вы можете заменить их на свои подборки.
AUDIO_CATEGORIES = {
    CB_AUDIO_SIHR: {
        "title": "Рукъя от сихра",
        "url": "https://server8.mp3quran.net/afs/001.mp3",
    },
    CB_AUDIO_JINN: {
        "title": "Рукъя от джиннов",
        "url": "https://server8.mp3quran.net/afs/002.mp3",
    },
    CB_AUDIO_EYEVIL: {
        "title": "Рукъя от сглаза",
        "url": "https://server8.mp3quran.net/afs/003.mp3",
    },
    CB_AUDIO_GENERAL: {
        "title": "Общая Рукъя",
        "url": "https://server8.mp3quran.net/afs/004.mp3",
    },
}

