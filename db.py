import psycopg2
from psycopg2.extras import execute_values

from config import (
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD
)

class Database:

    def __init__(self):

        # Пока соединение с базой не установлено.
        # После вызова connect() здесь появится объект подключения.
        self.connection = None

    def connect(self):
        """
        Устанавливает соединение с PostgreSQL.

        Все параметры подключения берутся из config.py.
        Сами пароли и другие секретные данные
        в этом файле не хранятся.
        """
        try:

            # Проверяем, что пароль базы данных указан.
            if not DB_PASSWORD:
                raise ValueError(
                    "Не указан пароль PostgreSQL (DB_PASSWORD)."
                )

            # Устанавливаем соединение с PostgreSQL.
            self.connection = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD
            )

            print("Соединение с PostgreSQL установлено.")

        except psycopg2.Error as error:

            # Если PostgreSQL вернул ошибку,
            # сообщаем о проблеме подключения.
            raise RuntimeError(
                f"Ошибка подключения к PostgreSQL: {error}"
            ) from error

    def execute_query(self, query, params=None):
        """
        Выполняет один SQL-запрос.

        query — SQL-запрос.
        params — значения, которые передаются в запрос.

        Если запрос возвращает данные (например, SELECT),
        метод возвращает список полученных строк.

        Если запрос изменяет данные (INSERT, UPDATE, DELETE),
        изменения подтверждаются через commit().
        """
        # Проверяем, что соединение с базой существует.
        if self.connection is None:
            raise RuntimeError(
                "Нет подключения к PostgreSQL. "
                "Сначала вызовите connect()."
            )

        try:

            # Создаём курсор для выполнения SQL-запросов.
            with self.connection.cursor() as cursor:

                # Выполняем запрос.
                # Параметры передаются отдельно от SQL,
                # чтобы избежать SQL-инъекций.
                cursor.execute(query, params)

                # Если запрос возвращает результат,
                # например SELECT, получаем все строки.
                if cursor.description:
                    result = cursor.fetchall()
                else:
                    # Для запросов без результата возвращаем
                    # количество затронутых строк.
                    result = cursor.rowcount

            # Подтверждаем выполненную транзакцию.
            self.connection.commit()

            return result

        except psycopg2.Error:

            # Если запрос завершился ошибкой,
            # отменяем все изменения текущей транзакции.
            self.connection.rollback()

            raise

    def insert_many(self, query, data):
        """
        Выполняет массовую вставку данных в PostgreSQL.

        Используется execute_values из psycopg2.extras.

        query должен содержать VALUES %s.

        data — список кортежей со значениями для вставки.

        Метод также подходит для INSERT ... ON CONFLICT,
        поэтому в дальнейшем сможем использовать его
        для обновления существующих товаров.
        """
        # Проверяем наличие подключения.
        if self.connection is None:
            raise RuntimeError(
                "Нет подключения к PostgreSQL. "
                "Сначала вызовите connect()."
            )

        # Если данных нет, выполнять запрос бессмысленно.
        if not data:
            return 0

        try:

            with self.connection.cursor() as cursor:

                # Массово передаём данные в PostgreSQL.
                # page_size определяет количество строк,
                # которые отправляются за одну операцию.

                execute_values(
                    cursor,
                    query,
                    data,
                    page_size=1000
                )

                # Запоминаем количество обработанных строк.
                inserted_rows = cursor.rowcount

            # Подтверждаем изменения.
            self.connection.commit()

            return inserted_rows

        except psycopg2.Error:

            # При ошибке отменяем всю текущую транзакцию.
            self.connection.rollback()

            raise

    def close(self):
        """
        Закрывает соединение с PostgreSQL.

        После завершения работы с базой данных
        обязательно освобождаем соединение.
        """
        if self.connection is not None:

            self.connection.close()

            # Убираем ссылку на закрытое соединение.
            self.connection = None

            print("Соединение с PostgreSQL закрыто.")

# ПРОВЕРКА РАБОТЫ ПОДКЛЮЧЕНИЯ

if __name__ == "__main__":

    # Создаём объект для работы с базой данных.
    database = Database()

    try:

        # Подключаемся к PostgreSQL.
        database.connect()

        # Выполняем простой проверочный SQL-запрос.
        result = database.execute_query(
            "SELECT version();"
        )

        # Выводим информацию о версии PostgreSQL.
        print("Версия PostgreSQL:")
        print(result[0][0])

    finally:

        # Закрываем соединение после проверки.
        database.close()











