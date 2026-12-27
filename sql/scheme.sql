-- MARKETPLACE ETL
-- Создание таблиц для хранения данных Wildberries и Ozon

-- 1. WILDBERRIES: ТОВАРЫ

CREATE TABLE IF NOT EXISTS wb_products (

    -- nm_id является уникальным идентификатором товара WB.
    nm_id BIGINT PRIMARY KEY,

    vendor_code TEXT,
    name TEXT,
    brand TEXT,

    -- Цена хранится с двумя знаками после запятой.
    price NUMERIC(12, 2),

    -- Дата последнего обновления карточки.
    updated_at TIMESTAMPTZ NOT NULL,

    -- Полный ответ API сохраняем в формате JSONB.
    -- Это позволит при необходимости вернуться к исходным данным.
    raw_json JSONB NOT NULL

);

-- 2. WILDBERRIES: ЗАКАЗЫ

CREATE TABLE IF NOT EXISTS wb_orders (

    -- Идентификатор заказа Wildberries.
    order_id BIGINT PRIMARY KEY,

    -- Идентификатор товара.
    nm_id BIGINT NOT NULL,

    -- Дата оформления заказа.
    date TIMESTAMPTZ NOT NULL,

    -- Статус заказа.
    status TEXT,

    -- Цена товара в заказе.
    price NUMERIC(12, 2),

    -- Склад, с которого обрабатывается заказ.
    warehouse TEXT

);

-- 3. WILDBERRIES: ОСТАТКИ

CREATE TABLE IF NOT EXISTS wb_stocks (

    nm_id BIGINT NOT NULL,

    -- Название склада.
    warehouse TEXT NOT NULL,

    -- Количество товара на складе.
    quantity INTEGER NOT NULL DEFAULT 0,

    updated_at TIMESTAMPTZ NOT NULL,

    -- Один товар может находиться на нескольких складах.
    -- Поэтому используем составной первичный ключ.
    PRIMARY KEY (nm_id, warehouse)

);

-- 4. OZON: ТОВАРЫ

CREATE TABLE IF NOT EXISTS ozon_products (

    -- SKU является идентификатором товара Ozon.
    sku BIGINT PRIMARY KEY,

    name TEXT,

    price NUMERIC(12, 2),

    -- Остаток товара.
    stock INTEGER NOT NULL DEFAULT 0,

    updated_at TIMESTAMPTZ NOT NULL

);

-- 5. OZON: ЗАКАЗЫ

CREATE TABLE IF NOT EXISTS ozon_orders (

    -- Номер отправления или заказа Ozon.
    order_id TEXT NOT NULL,

    -- SKU товара внутри заказа.
    sku BIGINT NOT NULL,

    date TIMESTAMPTZ NOT NULL,

    status TEXT,

    -- Сумма по товару.
    amount NUMERIC(12, 2),

    -- В одном отправлении может быть несколько товаров.
    -- Поэтому используем составной первичный ключ.
    PRIMARY KEY (order_id, sku)

);

-- 6. СЛУЖЕБНАЯ ТАБЛИЦА: СОСТОЯНИЕ ETL

CREATE TABLE IF NOT EXISTS etl_cursors (

    -- Название маркетплейса: wb или ozon.
    platform TEXT NOT NULL,

    -- Название загружаемого набора данных.
    dataset TEXT NOT NULL,

    -- Курсор Wildberries.
    cursor_updated_at TIMESTAMPTZ,
    cursor_nm_id BIGINT,

    -- Универсальное значение курсора для других API.
    cursor_value TEXT,

    -- Когда курсор последний раз обновлялся.
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (platform, dataset)

);

-- 7. ИНДЕКСЫ ДЛЯ БЫСТРОГО ПОИСКА И АНАЛИТИКИ

-- Индекс для поиска заказов по дате.
CREATE INDEX IF NOT EXISTS idx_wb_orders_date
ON wb_orders (date);

CREATE INDEX IF NOT EXISTS idx_ozon_orders_date
ON ozon_orders (date);

-- Индексы для поиска заказов по товарам.
CREATE INDEX IF

NOT EXISTS idx_wb_orders_nm_id
ON wb_orders (nm_id);

CREATE INDEX IF NOT EXISTS idx_ozon_orders_sku
ON ozon_orders (sku);

-- Индекс для поиска остатков по складам 
CREATE INDEX IF NOT EXISTS idx_wb_stocks_warehouse
ON wb_stocks (warehouse);

-- Индекс для поиска товаров по бренду 
CREATE INDEX IF NOT EXISTS idx_wb_products_brand
ON wb_products (brand);

-- КОНЕЦ СОЗДАНИЯ СТРУКТУРЫ БАЗЫ ДАННЫХ

 