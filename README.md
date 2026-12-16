# Сервис аренды автомобилей

## Предметная область

Проект посвящён информационному сопровождению аренды автомобилей: регистрации и проверке клиентов, учёту автопарка,
обработке заявок, оформлению договоров, бронированию и оплате. Выдача и возврат автомобиля сопровождаются осмотрами,
актами и фотоотчётами. Система предусматривает закрытие договоров, учёт ремонта и выбытия автомобилей, разграничение
доступа и аудит изменений.

## Структура репозитория

```text
 .
├──  assets
│   └──  diagrams
├──  backend
│   ├── 󰣞 src
│   │   ├──  adapters
│   │   │   └──  entrypoints
│   │   │       └──  api
│   │   │           └──  v1
│   │   │               ├──  health
│   │   │               ├──  index
│   │   │               └──  schemas
│   │   │                   ├──  requests
│   │   │                   └──  responses
│   │   ├──  application
│   │   │   ├──  ports
│   │   │   └──  services
│   │   ├──  core
│   │   ├──  domain
│   │   │   └──  models
│   │   └──  infrastructure
│   │       ├──  constants
│   │       └──  database
│   │           ├──  repositories
│   │           └──  statements
│   ├──  static
│   └──  templates
│       └──  includes
├──  docs
└──  frontend
```

- `assets/diagrams` — исходные диаграммы в формате draw.io и их экспорт в PDF: модели данных, потоков данных и
  процессов, архитектура и технический проект.
- `docs/` — отчёт с описанием системы, техническим заданием, моделью качества, программой и методикой испытаний и
  приложениями; доступен в Word и PDF.

## Запуск

Наполнить `.env`-файл необходимыми секретами и выполнить в ./backend:

```shell
docker compose --env-file backend/.env -f backend/docker-compose.yml up --build -d
```

Чтобы сгенерировать _новые_ миграции, из корня проекта выполнить:

```shell
docker compose --env-file backend/.env -f backend/docker-compose.yml \
  run --rm --build -v "$PWD/migrations:/app/migrations" \
  migrations alembic revision --autogenerate -m "ОПИСАНИЕ МИГРАЦИИ (пример: create access table)"
```

### Выдача роли администратора

Команда выполняется от владельца БД. Укажи логин получателя роли и логин инициатора.
Для первой выдачи оператор может указать свой зарегистрированный аккаунт в обоих аргументах.

```shell
docker compose --env-file backend/.env -f backend/docker-compose.yml \
  exec -T db sh -c 'psql -X -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v "admin_login=$1" -v "actor_login=$2"' \
  sh TARGET_LOGIN ACTOR_LOGIN < backend/grant-admin.sql
```

### Очистка S3-хранилища

Команда удаляет только просроченные загрузки из uploads/. Срок берётся из метаданных объекта. Успешный запуск показывает
число удалённых объектов. Постоянные файлы анкет находятся в registration-requests/ и остаются доступны после очистки.

```shell
docker compose --env-file backend/.env -f backend/docker-compose.yml \
  exec -T api python -m backend.src.adapters.entrypoints.api.v1.files.cleanup_uploads
```

### Режимы работы имитатора платёжной системы

Оплата реализована с помощью REST-сервиса `payment-simulator`, не связанного с реальными платёжными системами.

Режим работы задаётся переменной `PAYMENT_SIMULATOR_MODE` в `backend/.env`:

- `success` — успешная оплата (по умолчанию).
- `decline` — отклонение платежа с возможностью повторной оплаты.
- `timeout` — успешная обработка платежа с задержкой ответа, имитирующей потерю связи. Для восстановления результата
  используется эндпоинт `reconcile`.

Задержка ответа задаётся переменной `PAYMENT_SIMULATOR_RESPONSE_DELAY_SECONDS` (10 секунд по умолчанию) и должна
превышать `PAYMENT_PROVIDER_TIMEOUT_SECONDS` (3 секунды по умолчанию) для имитации тайм-аута.

После изменения режима необходимо пересоздать контейнер имитатора:

```bash
docker compose --env-file backend/.env -f backend/docker-compose.yml up -d --no-deps --force-recreate payment-simulator
```

## Исполнители

| ФИО                       |
|---------------------------|
| Болотов Глеб Антонович    |
| Смирнов Кирилл Филиппович |
| Калинин Артем Борисович   |



## Аналитика и демонстрация PostgreSQL

Порядок запуска отчётов, наполнения отдельной учебной БД, проверки транзакций и сравнения планов приведён в [инструкции по требованиям курсовой](docs/database-requirements.md).
