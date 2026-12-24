import requests
import time

from config import (
    WB_API_TOKEN,
    WB_REQUEST_INTERVAL,
    WB_PAGE_LIMIT,
    MAX_RETRIES,
    RETRY_DELAY
)

class WildberriesClient:

    def __init__(self):

        # Адрес Content API Wildberries.
        self.base_url = "https://content-api.wildberries.ru"

        # Метод получения списка карточек товаров.
        self.cards_url = self.base_url + "/content/v2/get/cards/list"

        # Заголовки используются при отправке запросов.
        # Authorization содержит токен продавца.
        self.headers = {
            "Authorization": WB_API_TOKEN,
            "Content-Type": "application/json"
        }
        # Сохраняем интервал между запроосами.
        self.request_interval = WB_REQUEST_INTERVAL

        # Сохраняем размер одной страницы.
        self.page_limit = WB_PAGE_LIMIT

    def request_with_retry(self, url, request_data):
        """
        Отправляет POST-запрос к API Wildberries.

        Если сервер возвращает ошибку 429 (Too Many Requests),
        повторяет запрос с экспоненциальным увеличением задержки.

        Например:
        первая попытка: задержка 2 секунды;
        вторая попытка: задержка 4 секунды;
        третья попытка: задержка 8 секунд.

        Если количество попыток закончлось, возвращает ошибку.
        """
        for attempt in range(MAX_RETRIES):

            # Соблюдаем интервал между запросами.
            time.sleep(self.request_interval)

            response = requests.post(
                url,
                headers=self.headers,
                json=request_data,
                timeout=30
            )

            # Проверяем, не ограничил ли сервер количество запросов.
            if response.status_code == 429:

                # Рассчитываем время ожидания.
                # С каждой новой попыткой задержка увеличивается вдвое.
                wait_time = RETRY_DELAY * (2 ** attempt)

                print(
                    "Получена ошибка 429. "
                    f"Повторная попытка через {wait_time} секунд."
                )

                time.sleep(wait_time)
                continue

            # Для остальных HTTP-ошибок вызываем исключение.
            response.raise_for_status()

            # Если запрос успешен, возвращаем полученные данные.
            return response.json()

        # Если все попытки закончились ошибкой 429,
        # сообщаем об этом.
        raise Exception(
            "Не удалось выполнить запрос к Wildberries. "
            "Превышено количество повторных попыток."
        )

    def get_cards(self, start_cursor=None):
        """
        Получает все карточки товаров Wildberries
        с использованием пагинации.

        start_cursor позволяет продолжить загрузку
        с ранее сохранённого курсора.

        Метод возвращает страницы по одной.
        Это позволит в дальнейшем сохранять каждую страницу
        в PostgreSQL, не загружая сразу все товары в память.
        """
        # Формируем начальный курсор.
        cursor = {
            "limit": self.page_limit
        }

        # Если передан курсор предыдущей загрузки,
        # добавлчяем его в запрос.
        if start_cursor:
            cursor["updatedAt"] = start_cursor["updatedAt"]
            cursor["nmID"] = start_cursor["nmID"]

        # Подготавливаем тело POST-запроса.
        request_data = {
            "settings": {
                "sort": {
                    "ascending": True
                },
                "filter": {
                    "withPhoto": -1
                },
                "cursor": cursor
            }
        }

        # Сохраняем уже обработанные курсоры.
        # Это нужно для защиты от бесконечного цикла,
        # если API неожиданно вернёт одну и ту же страницу.
        processed_cursors = set()

        while True:

            # Отправляем запрос и получаем ответ API.
            response_data = self.request_with_retry(
                self.cards_url,
                request_data
            )

            # Получаем список карточек товаров.
            cards = response_data.get("cards", [])

            # Получаем информацию о текущей странице.
            response_cursor = response_data.get("cursor", {})

            # Проверяем, что API вернул необходимую информацию.
            if not response_cursor:
                raise ValueError(
                    "В ответе Wildberries отсутствует cursor."
                )

            # Получаем количество карточек на текущей странице.
            total = response_cursor.get("total", 0)

            # Получаем значения курсора для следующей страницы.
            updated_at = response_cursor.get("updatedAt")
            nm_id = response_cursor.get("nmID")

            # Передаём страницу вызывающему коду.
            # В дальнейшем здесь ETL будет сохранять товары в БД.
            yield response_data

            # Если карточек меньше установленного лимита,
            # значит, мы получили последнюю страницу.
            if total < self.page_limit:
                break

            # Для продолжения загрузки необходимы оба значения.
            if updated_at is None or nm_id is None:
                raise ValueError(
                    "Wildberries не вернул updatedAt или nmID "
                    "для продолжения пагинации."
                )

            # Проверяем, не встречался ли такой курсор раньше.
            current_cursor = (updated_at, nm_id)

            if current_cursor in processed_cursors:
                raise ValueError(
                    "Wildberries повторно вернул уже обработанный "
                    "курсор. Загрузка остановлена."
                )

            processed_cursors.add(current_cursor)

            # Обновляем курсор для следующего запроса.
            request_data["settings"]["cursor"] = {
                "limit": self.page_limit,
                "updatedAt": updated_at,
                "nmID": nm_id
            }

# ПРОВЕРКА РАБОТЫ КЛИЕНТА

if __name__ == "__main__":

    # Создаём объект клиента Wildberries.
    wb_client = WildberriesClient()

    # Получаем страницы с карточками товаров.
    for page in wb_client.get_cards():

        cards = page.get("cards", [])

        print(
            f"Получено карточек на странице: {len(cards)}"
        )

        # Выводим несколько названий товаров для проверки.
        for product in cards[:3]:
            print(product.get("title", "Название отсутствует"))





