# Ecom RecSys — рекомендации товаров

Проект рекомендательной системы для e-commerce на пользовательских событиях (`view`, `addtocart`, `transaction`).

## Содержание

- Постановка задачи
- Метрики: выбор и влияние на бизнес
- Архитектура репозитория
- Требования и установка
- Данные и порядок работы
- Ноутбуки
- Воспроизводимость
- MLflow
- REST API
- Примеры curl
- Docker
- Мониторинг

## Постановка задачи

**Бизнес-контекст:** повысить эффективность рекомендательной ленты и увеличить число добавлений товаров в корзину, что в дальнейшем влияет на выручку и GMV.

**ML-формулировка:** для каждого пользователя сформировать top-`k` товаров с наибольшей вероятностью события `addtocart`.

В `notebooks/modeling.ipynb` реализованы и сравнены модели:

- **TopPopular**;
- **ALS**;
- **XGBRanker** (reranking кандидатов);
- **XGBRanker + ALS** (гибрид).

## Метрики: выбор и влияние на бизнес

Фиксируем `k = 5` как типичный размер блока рекомендаций в UI.

### Что считаем успехом

Релевантным считается товар, который пользователь добавил в корзину (`addtocart`) в валидационном периоде.

### Связка «метрика — бизнес»

| Метрика | Что измеряет | Влияние на бизнес |
| --- | --- | --- |
| **Precision@k** | Доля релевантных товаров в top-k | Меньше нерелевантных показов, выше конверсия блока |
| **Recall@k** | Доля пойманных релевантных товаров | Ниже потери потенциальных добавлений в корзину |
| **MAP@k** | Качество порядка релевантных товаров | Важные товары поднимаются выше |
| **NDCG@k** | Позиционное качество с дисконтом | Метрика ближе к реальному поведению в ленте |

## Архитектура репозитория

| Путь | Назначение |
| --- | --- |
| `notebooks/eda.ipynb` | EDA, проверка данных и подготовка `events_clean.parquet` |
| `notebooks/modeling.ipynb` | Эксперименты: TopPopular, ALS, XGBRanker, XGBRanker+ALS, MLflow |
| `src/recsys_service/app.py` | FastAPI сервис с `/health`, `/predict`, `/metrics` |
| `src/recsys_service/training.py` | Обучение простого TopPopular baseline |
| `test_recsys_service.py` | Проверка API по разным стратегиям |
| `load_test_recsys.py` | Нагрузочный тест сервиса |
| `mlflow/run_mlflow.sh` | Скрипт запуска MLflow tracking server |
| `dags/retrain_recsys.py` | Airflow DAG дообучения |
| `prometheus/prometheus.yml` | Конфиг сбора метрик Prometheus |
| `grafana/provisioning/` | Автоподключение datasource и дашборда |
| `Dockerfile`, `docker-compose.yml` | Контейнеризация API + мониторинг |
| `MONITORING.md` | Описание эксплуатационных метрик |

## Требования и установка

- **Python:** 3.10+

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

## Данные и порядок работы

Ожидаются файлы в корне проекта:

- `events.csv`
- `category_tree.csv`
- `item_properties_part1.csv`
- `item_properties_part2.csv`

Рекомендуемый порядок:

1. Выполнить `notebooks/eda.ipynb` для первичного анализа и подготовки `data/prepared/events_clean.parquet`.
2. Выполнить `notebooks/modeling.ipynb` для обучения/оценки моделей и логирования в MLflow.
3. Получить артефакты рекомендаций в `data/recommendations/`.
4. Запустить API и проверить онлайн-предсказания.

## Ноутбуки

| Ноутбук | Вход | Выход |
| --- | --- | --- |
| `notebooks/eda.ipynb` | CSV-таблицы событий/категорий/свойств | Базовая аналитика, `data/prepared/events_clean.parquet` |
| `notebooks/modeling.ipynb` | `events_clean.parquet` или `events.csv` | Метрики моделей, MLflow run'ы, parquet-рекомендации |

## Воспроизводимость

- Зафиксированы зависимости в `requirements.txt`.
- Используется `random_state = 42`.
- Параметр ранжирования по умолчанию: `top_k = 5`.
- Артефакты моделей сохраняются в `data/recommendations/`.

## MLflow

По умолчанию используется tracking URI `http://127.0.0.1:5000`.

Быстрый старт:

```bash
chmod +x mlflow/run_mlflow.sh
./mlflow/run_mlflow.sh
```

В `notebooks/modeling.ipynb` создаются отдельные run'ы для:

- `TopPopular`;
- `ALS`;
- `XGBRanker`;
- `XGBRanker+ALS`.

## REST API

Запуск:

```bash
uvicorn src.recsys_service.app:app --host 0.0.0.0 --port 8000
```

Эндпоинты:

- `GET /health`
- `GET /predict`
- `GET /metrics`

Параметры `GET /predict`:

- `visitorid` — id пользователя;
- `k` — длина списка рекомендаций;
- `strategy` — `auto | top | als | xgbranker | hybrid`.

## Примеры curl

```bash
curl -sS http://127.0.0.1:8000/health
curl -sS "http://127.0.0.1:8000/predict?visitorid=257597&k=5&strategy=auto"
curl -sS "http://127.0.0.1:8000/predict?visitorid=257597&k=5&strategy=hybrid"
curl -sS http://127.0.0.1:8000/metrics
```

## Docker

```bash
docker compose build
docker compose up -d
```

Остановка:

```bash
docker compose down
```

Сервисы на хосте:

- `8000` — API;
- `9090` — Prometheus;
- `3000` — Grafana.

## Мониторинг

Экспортируемые метрики:

- `recsys_predict_requests_total`
- `recsys_predict_errors_total`
- `recsys_predict_latency_seconds`
- `recsys_recommendation_list_size`

Для генерации нагрузки:

```bash
python load_test_recsys.py
```

Подробности по интерпретации метрик — в `MONITORING.md`.