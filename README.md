# MarketMind — Stock Price Prediction & Sentiment Analysis

A beginner-friendly Flask + machine-learning project for exploring historical stock prices, generating an educational next-trading-day estimate, and classifying financial-news headlines by sentiment.

## Features

- Search stock tickers such as `AAPL`, `MSFT`, `GOOGL`, `NVDA`, and `TSLA`.
- Fetch daily historical prices using Yahoo Finance (`yfinance`).
- Train a Random Forest regression model using lagged returns, moving averages, volatility, and volume changes.
- Show a next-trading-day price estimate and held-out test metrics (MAE, RMSE, directional accuracy).
- Score news headlines with VADER sentiment analysis: positive, neutral, or negative.
- Show a sentiment breakdown and interactive historical-price chart.
- Responsive dashboard and a dark/light theme toggle.
- If a live data feed is unavailable, clearly label generated demo price data rather than pretending it is live.
- Optional NewsAPI integration; without a key, the app tries Yahoo Finance headlines and then uses clearly labelled demo headlines.

## Requirements

- Windows 10/11
- Python 3.10 or newer (Python 3.11 recommended)
- VS Code
- Internet connection for live market data and CDN-hosted chart/fonts

## Run on Windows (VS Code)

1. Extract the ZIP file.
2. Open VS Code → **File → Open Folder** → select the extracted `Stock_Price_Prediction_Sentiment` folder.
3. Open **Terminal → New Terminal**.
4. Check Python:

   ```powershell
   py --version
   ```

5. Create a virtual environment:

   ```powershell
   py -m venv .venv
   ```

6. Activate it in PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use Command Prompt terminal instead and run:

   ```cmd
   .venv\Scripts\activate.bat
   ```

7. Install dependencies:

   ```powershell
   py -m pip install --upgrade pip
   py -m pip install -r requirements.txt
   ```

8. Start the app:

   ```powershell
   py app.py
   ```

9. Open this address in your browser: **http://127.0.0.1:5000**
10. To stop the server, return to the terminal and press `Ctrl + C`.

## Optional: use NewsAPI

1. Create a NewsAPI key from https://newsapi.org/.
2. Copy `.env.example` to a new file named `.env` in the project root.
3. Put your key after `NEWS_API_KEY=` in `.env`.
4. Stop and restart the app. Keep `.env` private; do not upload it to GitHub.

NewsAPI access and article availability depend on its plan and limits. Yahoo Finance may also change or limit its unofficial data endpoints.

## Project structure

```text
Stock_Price_Prediction_Sentiment/
├── app.py                 # Flask routes, data retrieval, ML and sentiment logic
├── requirements.txt       # Python dependencies
├── .env.example           # Optional news API configuration template
├── .gitignore
├── README.md
├── templates/
│   └── index.html         # Dashboard layout
└── static/
    ├── app.js             # Dashboard interactions and charts
    └── style.css          # Responsive styling and themes
```

## How the model works

1. Historical daily closing price and volume data are downloaded.
2. Features are calculated: 1-day and 5-day returns, 5/10/20-day moving averages, 10-day volatility, and volume change.
3. The target is the next day's percentage price change.
4. The earlier 80% of the prepared rows train a Random Forest model; the later 20% are used for a simple chronological holdout evaluation.
5. A final model is fitted on all prepared rows to estimate the next trading session.

The dashboard reports MAE and RMSE in return units, plus directional accuracy. These are historical test metrics, not a guarantee of future performance. This is a learning prototype, not a trading system.

## How sentiment works

VADER scores the text of each headline. Compound scores of `>= 0.05` are labelled Positive, scores of `<= -0.05` are labelled Negative, and scores in between are labelled Neutral. VADER is a general-purpose lexicon and can misunderstand financial language, sarcasm, or context. For stronger finance-specific results, a finance-trained transformer model could be added as a separate extension.

## Troubleshooting

- **`py` is not recognized:** install Python 3.10+ from https://www.python.org/downloads/ and enable **Add Python to PATH** during setup.
- **PowerShell activation is blocked:** switch the VS Code terminal profile to Command Prompt and use the activation command above. You can also run `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe app.py` without activating.
- **`ModuleNotFoundError`:** make sure the virtual environment is active and rerun `py -m pip install -r requirements.txt`.
- **Market data unavailable:** check your internet connection and try another ticker or a longer period. The app will use clearly labelled generated demo prices if Yahoo Finance cannot return data.
- **News is labelled Demo headlines:** live news could not be fetched. Configure a NewsAPI key or retry later.
- **Chart is blank:** check your internet connection because Chart.js is loaded from a CDN.

## Disclaimer

This project is for educational and research purposes only. Stock forecasts and sentiment scores can be wrong, incomplete, delayed, or based on demo data. They are not financial advice or a recommendation to buy or sell any security.

## Quick start (recommended)

### Windows

1. Install Python 3.10 or newer. During installation, tick **Add Python to PATH**.
2. Extract the project ZIP completely.
3. Open the extracted `Stock_Price_Prediction_Sentiment` folder.
4. Double-click **`run_windows.bat`**. The first run creates a virtual environment and installs the required packages. This can take a few minutes and needs an internet connection.
5. When the Flask server starts, open **http://127.0.0.1:5000** in a browser.
6. Keep the black terminal window open while using the website. Press **Ctrl+C** in that window to stop it.

You can also open the folder in VS Code and run `run_windows.bat` from its terminal.

### macOS / Linux

Open a terminal in the extracted project folder and run:

```bash
chmod +x run_mac_linux.sh
./run_mac_linux.sh
```

Then open **http://127.0.0.1:5000** in a browser.

### Important notes

- The first setup requires internet access to install Python packages. Live share prices/news also require internet access.
- If live market data is unavailable, the app uses clearly labelled generated demo prices and demo headlines.
- The `.venv` folder is created automatically on each computer and should not be copied between different operating systems or computers.
- No NewsAPI key is required for the basic project. `.env` is optional.
- This is an educational prediction demo, not investment advice.
