from prometheus_client import Counter, Histogram


PREDICT_REQUESTS_TOTAL = Counter(
    "recsys_predict_requests_total",
    "Total number of predict requests",
)

PREDICT_ERRORS_TOTAL = Counter(
    "recsys_predict_errors_total",
    "Total number of predict errors",
)

PREDICT_LATENCY_SECONDS = Histogram(
    "recsys_predict_latency_seconds",
    "Latency of predict endpoint in seconds",
)

RECOMMENDATION_LIST_SIZE = Histogram(
    "recsys_recommendation_list_size",
    "Number of returned recommendations",
    buckets=(1, 3, 5, 10, 20, 50),
)

