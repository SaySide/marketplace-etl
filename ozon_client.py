import requests
import time

from config import (
    OZON_CLIENT_ID,
    OZON_API_KEY,
    OZON_MAX_REQUESTS_PER_SECOND,
    MAX_RETRIES,
    RETRY_DELAY
)

class OzonClient:

    def __init__(self):

        # Базовый адрес Seller API Ozon.
        self.base_url = "https://api-seller.ozon.ru"

        # Заголовки для авторизации.
        # Client-Id и Api-Key выдаются в личном кабинете продавца.
        self.headers = {
            "Client-Id": str(OZON_CLIENT_ID),
            "Api-Key": OZON_API_KEY,
            "Content-Type": "application/json"
        }

        # Рассчитываем интервал между запросами.
        # Например, при 5 запросах в секунду интервал составит 0.2 секунды.
        self.request_interval = 1 / OZON_MAX_REQUESTS_PER_SECOND

    def request_with_retry(self, endpoint, request_data):
        """
        Отправляет POST-запрос к Ozon Seller API.

        При ошибке 429 повторяет запрос с экспоненциальной задержкой.

        Если сервер передал заголовок Retry-After,
        используем указанное им время ожидания.
        """
        url = self.base_url + endpoint

        for attempt in range(MAX_RETRIES):

            # Соблюдаем установленный интервал между запросами.
            time.sleep(self.request_interval)

            try:

                response = requests.post(
                    url,
                    headers=self.headers,
                    json=request_data,
                    timeout=30
                )

                # Проверяем ограничение количества запросов.
                if response.status_code == 429:

                    # Ozon может сообщить, сколько секунд нужно подождать.
                    retry_after = response.headers.get("Retry-After")

                    if retry_after:
                        wait_time = float(retry_after)
                    else:
                        # Если заголовка нет, используем экспоненциальную задержку.
                        wait_time = RETRY_DELAY * (2 ** attempt)

                    print(
                        "Ozon API вернул ошибку 429. "
                        f"Повтор через {wait_time} секунд."
                    )

                    time.sleep(wait_time)

                    continue

                # Проверяем остальные HTTP-ошибки.
                response.raise_for_status()

                # Возвращаем ответ в формате JSON.
                return response.json()

            except requests.exceptions.Timeout:
                print("Превышено время ожидания ответа Ozon.")

            except requests.exceptions.ConnectionError:
                print("Не удалось установить соединение с Ozon.")

            except requests.exceptions.HTTPError:
                # Ошибки 4xx и 5xx, кроме 429, не скрываем.
                raise

        # Если все попытки закончились неудачно,
        # сообщаем об ошибке.
        raise Exception(
            "Не удалось получить ответ от Ozon API "
            "после нескольких попыток."
        )

    def get_products(self):
        """
        Получает список товаров Ozon.

        Для перехода между страницами используется last_id.
        Если API возвращает пустой last_id, загрузка завершается.
        """

        endpoint = "/v3/product/list"

        # В первом запросе last_id оставляем пустым.
        last_id = ""

        # Ограничиваем размер одной страницы.
        limit = 1000

        while True:

            request_data = {
                "filter": {},
                "last_id": last_id,
                "limit": limit
            }

            # Получаем ответ API.
            response_data = self.request_with_retry(
                endpoint,
                request_data
            )

            # Получаем основную часть ответа.
            result = response_data.get("result", {})

            # Получаем список товаров.
            products = result.get("items", [])

            # Передаём страницу товаров вызывающему коду.
            yield response_data


            # Получаем идентификатор последнего товара страницы.
            new_last_id = result.get("last_id", "")

            # Если товаров нет или курсор не изменился,
            # дальнейшая загрузка невозможна.
            if not products or not new_last_id or new_last_id == last_id:
                break

            # Сохраняем идентификатор для следующего запроса.
            last_id = new_last_id

    def get_stocks(self):
        """
        Получает информацию об остатках товаров Ozon.

        Используется метод /v4/product/info/stocks.

        Для пагинации применяется cursor.
        """
        endpoint = "/v4/product/info/stocks"

        # Начальный курсор отсутствует.
        cursor = ""

        # Максимальный размер страницы.
        limit = 1000

        while True:

            request_data = {
                "filter": {},
                "cursor": cursor,
                "limit": limit
            }

            # Отправляем запрос.
            response_data = self.request_with_retry(
                endpoint,
                request_data
            )

            result = response_data.get("result", {})

            # Получаем информацию об остатках.
            products = result.get("items", [])

            # Передаём полученную страницу дальше.
            yield response_data

            # Проверяем, есть ли следующая страница.
            has_next = result.get("has_next", False)

            if not has_next:
                break

            # Получаем курсор следующей страницы.
            new_cursor = result.get("cursor")

            if not new_cursor or new_cursor == cursor:
                raise ValueError(
                    "Ozon не вернул новый cursor для получения остатков."
                )

            cursor = new_cursor

    def get_orders(self, date_from, date_to):
        """
        Получает список отправлений FBS за указанный период.

        date_from и date_to передаются в формате ISO 8601.

        Для перехода между страницами используется cursor.
        """
        endpoint = "/v4/posting/fbs/list"

        # Начальный курсор отсутствует.
        cursor = ""

        # Максимальный размер страницы для этого метода.
        limit = 100

        while True:

            request_data = {
                "dir": "ASC",
                "filter": {
                    "since": date_from,
                    "to": date_to
                },
                "limit": limit,
                "cursor": cursor
            }

            # Получаем ответ API.
            response_data = self.request_with_retry(
                endpoint,
                request_data
            )

            result = response_data.get("result", {})

            # Получаем список отправлений.
            postings = result.get("postings", [])

            # Передаём страницу вызывающему коду.
            yield response_data

            # Проверяем, остались ли ещё страницы.
            has_next = result.get("has_next", False)

            if not has_next:
                break

            # Получаем курсор следующей страницы.
            new_cursor = result.get("cursor")

            if not new_cursor or new_cursor == cursor:
                raise ValueError(
                    "Ozon не вернул новый cursor для заказов."
                )

            cursor = new_cursor

# ПРОВЕРКА РАБОТЫ КЛИЕНТА

if __name__ == "__main__":

    # Создаём объект клиента Ozon.
    ozon_client = OzonClient()

    print("Ozon Client успешно создан.")

    """ 
    Здесь пока не запусаем получение товаров
    заказов и остатков.
    Для этого сначала подготовим остальные части ETL.
    """



