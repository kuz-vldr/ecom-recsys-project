from pathlib import Path

import pandas as pd


RANDOM_STATE = 42
TOP_N_POPULAR = 1000
DATA_PATH = Path("events.csv")
OUTPUT_PATH = Path("data/recommendations/top_popular.parquet")


def build_top_popular_recommendations(events: pd.DataFrame, top_n: int = TOP_N_POPULAR) -> pd.DataFrame:
    add_to_cart = events.loc[events["event"] == "addtocart", ["itemid"]].copy()
    top_items = (
        add_to_cart.value_counts("itemid")
        .rename("score")
        .reset_index()
        .sort_values("score", ascending=False)
        .head(top_n)
    )
    top_items["rank"] = range(1, len(top_items) + 1)
    return top_items[["itemid", "score", "rank"]]


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Input file is not found: {DATA_PATH}")

    events = pd.read_csv(DATA_PATH)
    popular = build_top_popular_recommendations(events)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    popular.to_parquet(OUTPUT_PATH, index=False)

    print(f"Saved recommendations to: {OUTPUT_PATH}")
    print(f"Total rows: {len(popular)}")


if __name__ == "__main__":
    main()

