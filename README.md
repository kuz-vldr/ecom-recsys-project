# Ecom RecSys — рекомендации товаров

Проект по рекомендации товаров в e-commerce на пользовательских событиях `view`, `addtocart`, `transaction`.

## Содержание

- [Постановка задачи](#постановка-задачи)
- [Метрики: выбор и влияние на бизнес](#метрики-выбор-и-влияние-на-бизнес)
- [Архитектура репозитория](#архитектура-репозитория)
- [Требования и установка](#требования-и-установка)
- [Данные и порядок работы](#данные-и-порядок-работы)
- [Ноутбуки](#ноутбуки)
- [Воспроизводимость](#воспроизводимость)
- [MLflow](#mlflow)
- [REST API](#rest-api)
- [Примеры curl](#примеры-curl)
- [Docker](#docker)
- [Мониторинг](#мониторинг)

## Постановка задачи

**Бизнес-контекст:** повысить эффективность рекомендательной ленты и увеличить число целевых действий пользователя (в первую очередь `addtocart`), что влияет на выручку и GMV.

**ML-формулировка:** для каждого пользователя сформировать топ-`k` товаров с наибольшей вероятностью взаимодействия в целевом окне.

Оффлайн в `notebooks/modeling.ipynb` считаются ранжирующие метрики при фиксированном `k` (по умолчанию `5`) для нескольких стратегий рекомендаций.

## Метрики: выбор и влияние на бизнес

Выбор `k = 5` отражает типичный размер рекомендательного блока в интерфейсе; при изменении числа слотов метрики пересчитываются с тем же смыслом.

### Что считаем успехом

Релевантным считается товар, с которым пользователь совершил целевое действие в валидационном периоде (прежде всего `addtocart`).

### Связка «метрика — бизнес»

| Метрика | Что измеряет | Влияние на бизнес-показатели |
|--------|----------------|------------------------------|
| **Precision@k** | Доля релевантных товаров в топ-`k`. | Меньше нерелевантных показов, выше эффективность слота и вероятность конверсии блока. |
| **Recall@k** | Доля релевантных товаров, попавших в топ-`k`. | Ниже риск упустить товары, которые пользователь потенциально добавит в корзину. |
| **MAP@k** | Качество ранжирования с учетом позиции релевантных товаров. | Более ценные товары поднимаются выше, повышая отдачу первых позиций. |
| **NDCG@k** | Позиционное качество с дисконтом по позиции. | Лучше соответствует реальному просмотру ленты и качеству пользовательского опыта. |

### Как читать метрики вместе

- Высокий `precision` и низкий `recall` — точные, но узкие рекомендации.
- Высокий `recall` и низкий `precision` — широкий охват с ростом шума.
- `MAP` и `NDCG` помогают выбрать модель, которая лучше расставляет приоритеты внутри списка.

## Архитектура репозитория

| Путь | Назначение |
|------|------------|
| `notebooks/eda.ipynb` | EDA, анализ всех исходных таблиц, подготовка промежуточных данных |
| `notebooks/modeling.ipynb` | Обучение и оценка `TopPopular`, `i2i`, `ALS_base`, `ALS_feature_enhanced`, логирование в MLflow |
| `src/recsys_service/app.py` | FastAPI сервис: `/health`, `/predict`, `/metrics` |
| `src/recsys_service/training.py` | Скрипт базовой подготовки/обучения TopPopular |
| `test_recsys_service.py` | Smoke-тест API по стратегиям |
| `load_test_recsys.py` | Нагрузочный тест сервиса |
| `prometheus/prometheus.yml` | Конфиг scrape метрик Prometheus |
| `grafana.json` | Дашборд Grafana для ручного импорта |
| `docker-compose.yml`, `Dockerfile` | Контейнеризация API + Prometheus + Grafana |
| `MONITORING.md` | Пояснения по метрикам мониторинга |

## Требования и установка

- **Python:** 3.10.
- Рекомендуется виртуальное окружение:

```bash
cd ecom-recsys-project
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

## Данные и порядок работы

Ожидаются исходные файлы в каталоге проекта (или в `archive/`):

- `events.csv`
- `category_tree.csv`
- `item_properties_part1.csv`
- `item_properties_part2.csv`

Рекомендуемый порядок:

1. Выполнить `notebooks/eda.ipynb` для анализа данных.
2. Выполнить `notebooks/modeling.ipynb` для обучения, оффлайн-оценки и логирования в MLflow.
3. Проверить, что parquet-файлы рекомендаций появились в `data/recommendations/`.
4. Запустить сервис и выполнить проверку `test_recsys_service.py`.

**Экспорт для REST-сервиса.** API читает рекомендации из:

- `data/recommendations/top_popular_recommendations.parquet`
- `data/recommendations/i2i_recommendations.parquet`
- `data/recommendations/als_base_recommendations.parquet`
- `data/recommendations/als_feature_enhanced_recommendations.parquet`

## Ноутбуки

| Ноутбук | Вход | Выход / результат |
|---------|------|-------------------|
| `notebooks/eda.ipynb` | `events.csv`, `category_tree.csv`, `item_properties_part*.csv` | EDA, проверки качества данных, подготовка таблиц для моделинга |
| `notebooks/modeling.ipynb` | Подготовленные данные EDA | Метрики моделей, run'ы MLflow, parquet рекомендаций |


## Воспроизводимость

- В ноутбуках используется фиксированный `random_state = 42`.
- По умолчанию `top_k = 5`.
- Сплит данных выполняется по фиксированным временным границам.
- Артефакты рекомендаций сохраняются в `data/recommendations/`.

## MLflow

По умолчанию используется tracking URI `http://127.0.0.1:5000`.

**Быстрый старт**:

```bash
export $(cat .env | xargs)
sh mlflow/run_flow.sh
```

В `notebooks/modeling.ipynb` создаются отдельные run'ы для:

- `TopPopular`
- `i2i`
- `ALS_base`
- `ALS_feature_enhanced`

Для всех моделей логируются единообразные метрики: `precision_at_k`, `recall_at_k`, `map_at_k`, `ndcg_at_k`.

## REST API

Запуск (из корня `ecom-recsys-project`, с активированным venv):

```bash
uvicorn src.recsys_service.app:app --host 0.0.0.0 --port 8000
```

Проверка (в другом терминале):

```bash
python test_recsys_service.py
```

Переменные окружения для тестов:

| Переменная | По умолчанию | Назначение |
|------------|--------------|------------|
| `RECSYS_SERVICE_BASE_URL` | `http://127.0.0.1:8000` | Базовый URL сервиса |
| `RECSYS_SERVICE_TIMEOUT` | `30` | Таймаут HTTP, сек |
| `RECSYS_TEST_TOP_K` | `5` | Длина списка для smoke-теста |
| `RECSYS_TEST_VISITOR_ID` | авто-поиск | Явный `visitorid` для теста |

### Примеры curl

Проверка здоровья сервиса:

```bash
curl -sS http://127.0.0.1:8000/health
```

Рекомендации (`strategy`: `auto | top | i2i | als | als_base | als_feature_enhanced`):

```bash
curl -sS "http://127.0.0.1:8000/predict?visitorid=257597&k=5&strategy=auto"
```

Метрики Prometheus:

```bash
curl -sS http://127.0.0.1:8000/metrics
```

## Docker

**Требования:** установлены Docker и плагин `docker compose`.

Стек описан в `docker-compose.yml`: FastAPI-приложение, Prometheus и Grafana.

### Состав сервисов

| Сервис | Образ / сборка | Назначение |
|--------|-----------------|------------|
| `recsys-app` | Сборка из `Dockerfile` | REST API рекомендаций |
| `prometheus` | `prom/prometheus:latest` | Скрапинг `http://recsys-app:8000/metrics` |
| `grafana` | `grafana/grafana:latest` | UI мониторинга |

### Сборка и запуск

Из каталога `ecom-recsys-project`:

```bash
docker compose build
docker compose up -d
```

Остановка:

```bash
docker compose down
```

Логи приложения:

```bash
docker compose logs -f recsys-app
```

### Порты на хосте

| Порт | Сервис |
|------|--------|
| `8000` | HTTP API (`/health`, `/predict`, `/metrics`) |
| `9090` | Prometheus UI |
| `3000` | Grafana UI |

## Мониторинг

Ключевые метрики сервиса:

- `recsys_predict_requests_total`
- `recsys_predict_errors_total`
- `recsys_predict_latency_seconds`
- `recsys_recommendation_list_size`

Чтобы увидеть динамику метрик, можно сгенерировать нагрузку:

```bash
python load_test_recsys.py
```

Дашборд можно импортировать из файла `grafana.json` вручную.


## PS

В проекте намерено отсутствует airflow нет времени на его реализацию