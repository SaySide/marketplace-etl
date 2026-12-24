import os

# НАСТРОЙКИ WB
# API-токен продавца Wildberries.
# Получаем его из переменных окружения, чтобы не хранить
# секретные даннные непосредственно в коде.
WB_API_TOKEN = os.getenv("WB_API_TOKEN")

# Базовый интервал между запросами к API Wildberries.
# 750 миллисекунд = 0.75 секунды.
WB_REQUEST_INTERVAL = 0.75

# НАСТРОЙКИ OZON
# Client ID и API Key используются для авторизации
# при обращении к Seller API Ozon.
OZON_CLIENT_ID = os.getenv("OZON_CLIENT_ID")
OZON_API_KEY = os.getenv("OZON_API_KEY")

# Максимальное количество запросов к Ozon в секунду.
# Значение можно будет изменить через переменные окружения.
OZON_MAX_REQUESTS_PER_SECOND = float(os.getenv("OZON_MAX_REQUESTS_PER_SECOND", "5"))

# НАСТРОЙКИ POSTGRESQL
# Данные для подключения к базе данных.
# Все значения берутся из переменных окружения.
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "marketplace_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# ОБЩИЕ НАСТРОЙКИ ETL
# Количество повторных попыток при ошибках API.
MAX_RETRIES = 5

# Начальная задержка перед повторным запросом.
# В дальнейшем будем использовать экспоненциальное увеличение.
RETRY_DELAY = 2

# Размер одной страницы при получкении товаров Wildberries.
WB_PAGE_LIMIT = 100

# ПРОВЕРКА ОБЯЗАТЕЛЬНЫХ НАСТРОЕК
# Проверяем, что основные секретные данные указаны.
# Если какой-то настройки нет, сразу сообщаем об этом,
# чтобы не столкнуться с непонятной ошибкой во время ETL.

def check_config():
    required_settings = {
        "WB_API_TOKEN": WB_API_TOKEN,
        "OZON_CLIENT_ID": OZON_CLIENT_ID,
        "OZON_API_KEY": OZON_API_KEY,
        "DB_PASSWORD": DB_PASSWORD
    }

    missing_settings = []

    for setting_name, setting_value in required_settings.items():
        if not setting_value:
            missing_settings.append(setting_name)

    if missing_settings:
        raise ValueError(
            "Не указаны обязательные настройки: "
            + ", ".join(missing_settings)
        )





