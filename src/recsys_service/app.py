from pathlib import Path
from time import perf_counter

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from .metrics import (
    PREDICT_ERRORS_TOTAL,
    PREDICT_LATENCY_SECONDS,
    PREDICT_REQUESTS_TOTAL,
    RECOMMENDATION_LIST_SIZE,
)


RECS_DIR = Path("data/recommendations")
DEFAULT_K = 5
DEFAULT_STRATEGY = "auto"

STRATEGY_TO_PATHS = {
    "top": [
        RECS_DIR / "top_popular_recommendations.parquet",
        RECS_DIR / "top_popular.parquet",
    ],
    "i2i": [RECS_DIR / "i2i_recommendations.parquet"],
    # Keep legacy name for backward compatibility in API contracts.
    "als": [RECS_DIR / "als_base_recommendations.parquet", RECS_DIR / "als_recommendations.parquet"],
    "als_base": [RECS_DIR / "als_base_recommendations.parquet", RECS_DIR / "als_recommendations.parquet"],
    "als_feature_enhanced": [RECS_DIR / "als_feature_enhanced_recommendations.parquet"],
}

app = FastAPI(title="Ecom RecSys Service", version="0.1.0")


def _load_strategy_df(strategy: str) -> pd.DataFrame:
    for candidate_path in STRATEGY_TO_PATHS[strategy]:
        if candidate_path.exists():
            return pd.read_parquet(candidate_path)

    searched = ", ".join(str(path) for path in STRATEGY_TO_PATHS[strategy])
    raise FileNotFoundError(
        f"Recommendations file is not found for strategy='{strategy}'. "
        f"Searched: {searched}"
    )


def _extract_items(df: pd.DataFrame, visitorid: int, k: int) -> list[int]:
    # Personalized format from modeling notebook: visitorid/itemid/rank/model.
    if {"visitorid", "itemid"}.issubset(df.columns):
        user_df = df[df["visitorid"] == visitorid]
        if "rank" in user_df.columns:
            user_df = user_df.sort_values("rank", ascending=True)
        return user_df["itemid"].astype(int).head(k).tolist()

    # Global format from simple baseline training: itemid/score/rank.
    if "itemid" in df.columns:
        sorted_df = df.sort_values("rank", ascending=True) if "rank" in df.columns else df
        return sorted_df["itemid"].astype(int).head(k).tolist()

    return []


def _extract_global_top_items(df: pd.DataFrame, k: int) -> list[int]:
    if "itemid" not in df.columns:
        return []

    base_df = df.copy()
    if "rank" in base_df.columns:
        base_df = base_df.sort_values("rank", ascending=True)

    # Deduplicate items because personalized files often repeat item ids per user.
    return base_df["itemid"].drop_duplicates().astype(int).head(k).tolist()


def _get_recommendations(visitorid: int, k: int, strategy: str) -> tuple[list[int], str]:
    if strategy == "auto":
        ordered = ["als_feature_enhanced", "als_base", "i2i", "top"]
    else:
        ordered = [strategy]

    first_error: Exception | None = None
    for selected in ordered:
        try:
            df = _load_strategy_df(selected)
            items = _extract_items(df, visitorid=visitorid, k=k)
            if not items and selected == "top":
                # Fallback for unseen users: return global top list.
                items = _extract_global_top_items(df, k=k)
            if items:
                return items, selected
        except Exception as exc:  # pragma: no cover
            if first_error is None:
                first_error = exc

    if first_error is not None:
        raise first_error
    return [], "none"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/predict")
def predict(
    visitorid: int = Query(...),
    k: int = Query(DEFAULT_K, ge=1, le=100),
    strategy: str = Query(
        DEFAULT_STRATEGY,
        pattern="^(auto|top|i2i|als|als_base|als_feature_enhanced)$",
    ),
) -> JSONResponse:
    start = perf_counter()
    PREDICT_REQUESTS_TOTAL.inc()
    try:
        recs, selected_strategy = _get_recommendations(visitorid=visitorid, k=k, strategy=strategy)
        RECOMMENDATION_LIST_SIZE.observe(len(recs))
        return JSONResponse(
            content={
                "visitorid": visitorid,
                "strategy_requested": strategy,
                "strategy_used": selected_strategy,
                "recommendations": recs,
            }
        )
    except Exception as exc:  # pragma: no cover
        PREDICT_ERRORS_TOTAL.inc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        PREDICT_LATENCY_SECONDS.observe(perf_counter() - start)


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

