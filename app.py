from datetime import datetime, timedelta
import os
import warnings

import numpy as np
import pandas as pd
import requests
import yfinance as yf
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

warnings.filterwarnings("ignore")
load_dotenv()
app = Flask(__name__)
analyzer = SentimentIntensityAnalyzer()

DEMO_HEADLINES = [
    {"title": "Investors watch earnings outlook as markets assess growth prospects", "source": "Demo feed"},
    {"title": "Analysts highlight uncertainty around interest rates and technology demand", "source": "Demo feed"},
    {"title": "Company shares remain in focus ahead of upcoming market updates", "source": "Demo feed"},
]


def get_history(ticker: str, period: str):
    try:
        frame = yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=True)
        if frame is not None and not frame.empty and "Close" in frame:
            frame = frame.dropna(subset=["Close"]).copy()
            frame.index = pd.to_datetime(frame.index).tz_localize(None)
            return frame, "Yahoo Finance"
    except Exception as exc:
        print(f"Market data fetch failed: {exc}")
    # Clearly labelled deterministic demo data so the app remains usable offline.
    seed = sum(ord(ch) for ch in ticker)
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=180)
    changes = rng.normal(0.0005, 0.015, len(dates))
    close = 100 * np.cumprod(1 + changes)
    frame = pd.DataFrame({
        "Open": close * (1 + rng.normal(0, .003, len(dates))),
        "High": close * (1 + abs(rng.normal(.004, .003, len(dates)))),
        "Low": close * (1 - abs(rng.normal(.004, .003, len(dates)))),
        "Close": close,
        "Volume": rng.integers(500_000, 5_000_000, len(dates)),
    }, index=dates)
    return frame, "Generated demo data (live feed unavailable)"


def build_predictors(frame: pd.DataFrame):
    data = frame[["Close", "Volume"]].copy()
    data["return_1d"] = data["Close"].pct_change()
    data["return_5d"] = data["Close"].pct_change(5)
    data["ma_5"] = data["Close"].rolling(5).mean()
    data["ma_10"] = data["Close"].rolling(10).mean()
    data["ma_20"] = data["Close"].rolling(20).mean()
    data["volatility_10"] = data["return_1d"].rolling(10).std()
    data["volume_change"] = data["Volume"].pct_change().replace([np.inf, -np.inf], np.nan)
    columns = ["return_1d", "return_5d", "ma_5", "ma_10", "ma_20", "volatility_10", "volume_change"]
    return data[columns].replace([np.inf, -np.inf], np.nan).dropna()


def build_features(frame: pd.DataFrame):
    predictors = build_predictors(frame)
    target = frame["Close"].shift(-1) / frame["Close"] - 1
    data = predictors.join(target.rename("target"), how="inner")
    return data.dropna()


def predict_next_day(frame: pd.DataFrame):
    features = build_features(frame)
    columns = ["return_1d", "return_5d", "ma_5", "ma_10", "ma_20", "volatility_10", "volume_change"]
    if len(features) < 35:
        raise ValueError("Not enough historical data to train the model. Try a longer period.")
    split = max(20, int(len(features) * .8))
    train, test = features.iloc[:split], features.iloc[split:]
    model = RandomForestRegressor(n_estimators=250, max_depth=5, min_samples_leaf=3, random_state=42)
    model.fit(train[columns], train["target"])
    test_predictions = model.predict(test[columns]) if len(test) else np.array([])
    mae = float(mean_absolute_error(test["target"], test_predictions)) if len(test) else None
    rmse = float(np.sqrt(mean_squared_error(test["target"], test_predictions))) if len(test) else None
    direction = float(np.mean(np.sign(test["target"].values) == np.sign(test_predictions))) if len(test) else None

    # Refit on all available labelled rows, then forecast the next trading session.
    final_model = RandomForestRegressor(n_estimators=250, max_depth=5, min_samples_leaf=3, random_state=42)
    final_model.fit(features[columns], features["target"])
    latest_predictors = build_predictors(frame)
    latest = latest_predictors.iloc[[-1]][columns]
    predicted_return = float(final_model.predict(latest)[0])
    predicted_return = float(np.clip(predicted_return, -0.12, 0.12))
    last_close = float(frame["Close"].iloc[-1])
    return {
        "last_close": last_close,
        "predicted_price": last_close * (1 + predicted_return),
        "predicted_change_pct": predicted_return * 100,
        "mae": mae,
        "rmse": rmse,
        "direction_accuracy": direction,
    }


def get_news(ticker: str):
    api_key = os.getenv("NEWS_API_KEY", "").strip()
    headlines = []
    source = "Demo headlines"
    if api_key:
        try:
            response = requests.get(
                "https://newsapi.org/v2/everything",
                params={"q": ticker, "language": "en", "sortBy": "publishedAt", "pageSize": 12, "apiKey": api_key},
                timeout=12,
            )
            response.raise_for_status()
            articles = response.json().get("articles", [])
            headlines = [{"title": item.get("title", ""), "source": (item.get("source") or {}).get("name", "News")}
                         for item in articles if item.get("title")]
            source = "NewsAPI" if headlines else source
        except Exception as exc:
            print(f"News fetch failed: {exc}")
    if not headlines:
        try:
            items = yf.Ticker(ticker).news or []
            for item in items[:12]:
                content = item.get("content", {})
                title = content.get("title") or item.get("title")
                provider = content.get("provider", {}).get("displayName", "Yahoo Finance")
                if title:
                    headlines.append({"title": title, "source": provider})
            if headlines:
                source = "Yahoo Finance"
        except Exception as exc:
            print(f"Yahoo news fetch failed: {exc}")
    if not headlines:
        headlines = DEMO_HEADLINES
    scored = []
    for item in headlines:
        score = analyzer.polarity_scores(item["title"])["compound"]
        label = "Positive" if score >= .05 else "Negative" if score <= -.05 else "Neutral"
        scored.append({**item, "score": round(score, 3), "sentiment": label})
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    for item in scored:
        counts[item["sentiment"].lower()] += 1
    total = max(1, len(scored))
    percentages = {key: round(value / total * 100) for key, value in counts.items()}
    avg = float(np.mean([item["score"] for item in scored])) if scored else 0
    overall = "Positive" if avg >= .05 else "Negative" if avg <= -.05 else "Neutral"
    return {"items": scored, "counts": counts, "percentages": percentages, "average_score": round(avg, 3), "overall": overall, "source": source}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/analyze")
def analyze():
    ticker = request.args.get("ticker", "AAPL").strip().upper()
    period = request.args.get("period", "6mo").strip()
    allowed_periods = {"3mo", "6mo", "1y", "2y", "5y"}
    if not ticker or len(ticker) > 12 or not ticker.replace(".", "").replace("-", "").isalnum():
        return jsonify({"error": "Enter a valid stock ticker symbol, for example AAPL or MSFT."}), 400
    if period not in allowed_periods:
        period = "6mo"
    try:
        history, market_source = get_history(ticker, period)
        if history.empty:
            raise ValueError("No price history was returned for this ticker.")
        prediction = predict_next_day(history)
        news = get_news(ticker)
        close = history["Close"].astype(float)
        change = float((close.iloc[-1] / close.iloc[-2] - 1) * 100) if len(close) > 1 else 0
        chart = [{"date": idx.strftime("%Y-%m-%d"), "close": round(float(value), 2)} for idx, value in close.tail(100).items()]
        return jsonify({
            "ticker": ticker,
            "period": period,
            "last_updated": history.index[-1].strftime("%Y-%m-%d"),
            "market_source": market_source,
            "currency_note": "Prices are shown in the currency returned by the market data provider.",
            "last_close": round(prediction["last_close"], 2),
            "daily_change_pct": round(change, 2),
            "predicted_price": round(prediction["predicted_price"], 2),
            "predicted_change_pct": round(prediction["predicted_change_pct"], 2),
            "metrics": {
                "mae": round(prediction["mae"], 4) if prediction["mae"] is not None else None,
                "rmse": round(prediction["rmse"], 4) if prediction["rmse"] is not None else None,
                "direction_accuracy": round(prediction["direction_accuracy"] * 100, 1) if prediction["direction_accuracy"] is not None else None,
            },
            "history": chart,
            "sentiment": news,
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 422


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)
