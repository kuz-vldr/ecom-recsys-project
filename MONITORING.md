# Мониторинг RecSys сервиса

## Экспортируемые метрики

- `recsys_predict_requests_total` — общее число запросов к `/predict`.
- `recsys_predict_errors_total` — число ошибок в `/predict`.
- `recsys_predict_latency_seconds` — время ответа `/predict`.
- `recsys_recommendation_list_size` — распределение длины выданного списка рекомендаций.

## Где смотреть

- Prometheus: `http://127.0.0.1:9090`
- Grafana: `http://127.0.0.1:3000`

## Что контролировать

- рост ошибок;
- деградацию latency p95;
- резкое падение RPS;
- изменения размера списков рекомендаций (возможный симптом проблем в данных или модели).

