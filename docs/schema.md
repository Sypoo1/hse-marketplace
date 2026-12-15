# Данные и связи

[Обзор](../README.md) · [Модели SQLAlchemy](../backend/app/models) · [Миграции Alembic](../backend/alembic/versions)

Схема PostgreSQL содержит 14 таблиц. На диаграмме PK обозначает первичный ключ, FK — внешний, UK — уникальное поле. Если несколько полей помечены PK, они вместе образуют ключ. Уникальные пары и ограничения перечислены под диаграммой.

```mermaid
erDiagram
    users ||--o{ refresh_tokens : "открывает сессии"
    users ||--o| sellers : "владеет"
    users ||--o| carts : "собирает"
    users ||--o{ orders : "оплачивает"
    users ||--o{ product_views : "смотрит"
    users ||--o{ reviews : "пишет"
    sellers ||--o{ products : "публикует"
    categories ||--o{ products : "содержит"
    products ||--o{ product_views : "получает просмотры"
    products ||--o{ reviews : "получает отзывы"
    products ||--o| promotions : "попадает на баннер"
    carts ||--o{ cart_items : "содержит"
    products ||--o{ cart_items : "выбран"
    pickup_points ||--o{ orders : "выдаёт"
    orders ||--|{ seller_orders : "делится по магазинам"
    sellers ||--o{ seller_orders : "выполняет"
    seller_orders ||--|{ order_items : "содержит"
    products ||--o{ order_items : "куплен"

    users {
        int id PK
        varchar login UK
        varchar first_name
        varchar last_name
        varchar password_hash
        bool is_admin
    }
    refresh_tokens {
        uuid id PK
        int user_id FK
        varchar digest UK
        timestamptz expires_at
    }
    sellers {
        int id PK
        int owner_id FK, UK
        varchar name UK
    }
    categories {
        int id PK
        varchar name UK
    }
    products {
        int id PK
        int seller_id FK
        int category_id FK
        varchar name
        varchar description
        int price
        int stock
        varchar image_path "допускает NULL"
        bool is_published
        bool is_hidden
        bool is_deleted
    }
    product_views {
        int user_id PK, FK
        int product_id PK, FK
        int visits
        timestamptz viewed_at
    }
    reviews {
        int id PK
        int user_id FK
        int product_id FK
        int stars
        varchar text
        timestamptz created_at
    }
    promotions {
        int id PK
        int product_id FK
        varchar title
        bool is_active
    }
    carts {
        int id PK
        int user_id FK, UK
    }
    cart_items {
        int cart_id PK, FK
        int product_id PK, FK
        int quantity
    }
    pickup_points {
        int id PK
        varchar name
        varchar address
    }
    orders {
        int id PK
        int user_id FK
        int pickup_point_id FK
        varchar recipient
        timestamptz paid_at
        uuid request_key
        varchar cart_version
    }
    seller_orders {
        int id PK
        int order_id FK
        int seller_id FK
        varchar status
    }
    order_items {
        int seller_order_id PK, FK
        int product_id PK, FK
        varchar name
        int price
        int quantity
    }
```

## Ограничения

| Область | Что проверяет PostgreSQL | Что проверяет приложение |
| --- | --- | --- |
| Аккаунт | Уникальны логин и хеш токена. У магазина ровно один владелец, у владельца до одного магазина | Приведение логина к нижнему регистру, хеширование пароля, сроки действия и ротация токена |
| Карточка | Категория и магазин существуют, цена положительна, остаток неотрицателен | Видимость, принадлежность продавцу и доступность для заказа. Цена в целых копейках, одна комплектация на карточку |
| История | Уникальна пара покупателя и товара, число просмотров положительно | Дедупликация в течение 60 секунд через Redis |
| Отзыв | Уникальна пара `(product_id, user_id)`, оценка от 1 до 5 | Нужна полученная покупка у другого продавца |
| Баннер | Единственный допустимый ключ равен 1 | Активный баннер показывается с доступным товаром |
| Корзина | Одна на пользователя, одна строка на пару корзины и товара, количество от 1 до 99 | Итог по всей корзине, отдельная сумма по фильтру, повторная проверка перед оплатой |
| ПВЗ | Уникальна пара `(name, address)` | Один действующий пункт на весь заказ |
| Заказ | Уникальны пары `(user_id, request_key)` и `(order_id, seller_id)`. Допустимы только три статуса. В позиции цена положительна, количество от 1 до 99 | Заказ и поставки непустые. Все позиции одной поставки принадлежат её магазину. Статус можно менять только по цепочке `new → ready → received` |

## Почему схема соответствует 3НФ

- Поля атомарны. Для каждой позиции корзины и заказа есть отдельная строка. В таблицах с составными ключами количество, параметры покупки и сведения о просмотре относятся ко всей паре ключей.
- Магазин, категория и ПВЗ описаны один раз. В связанных сущностях хранятся ссылки. Цена продавца и остаток относятся к конкретной карточке. Два одинаковых товара в разных магазинах независимы.
- Получатель и время оплаты относятся к заказу. Получателем может быть другой человек. Статус относится к паре заказа и магазина. Суммы и рейтинг вычисляются.
- В `order_items` цена и название описывают покупку в момент оплаты. Их нельзя восстановить по текущему `products.id` после правок. Хеш `cart_version` фиксирует подтверждённую покупателем версию корзины для проверки повторов.

Связи и типы проверяет [тест повторного применения миграций](../backend/tests/integration/test_migrations.py). [Тесты оформления](../backend/tests/integration/test_checkout.py) подтверждают сохранность истории, откат при конфликте, защиту от повторной оплаты и одновременную покупку последней единицы.
