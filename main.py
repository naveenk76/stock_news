import requests
import os
from twilio.rest import Client

# ================== CONFIG ==================
STOCK_NAME = "TSLA"
COMPANY_NAME = "Tesla Inc"

STOCK_ENDPOINT = "https://www.alphavantage.co/query"
NEWS_ENDPOINT = "https://newsapi.org/v2/everything"

# Load from environment variables (IMPORTANT)
STOCK_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")
NEWS_API_KEY = os.getenv("NEWSAPI_API_KEY")
TWILIO_SID = os.getenv("TWILIO_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
VIRTUAL_TWILIO_NUMBER = os.getenv("TWILIO_PHONE")
VERIFIED_NUMBER = os.getenv("MY_PHONE")

# ================== STEP 1: STOCK DATA ==================
stock_params = {
    "function": "TIME_SERIES_DAILY",
    "symbol": STOCK_NAME,
    "apikey": STOCK_API_KEY,
}

response = requests.get(STOCK_ENDPOINT, params=stock_params)
data_json = response.json()

# Error handling for API limits / bad response
if "Time Series (Daily)" not in data_json:
    print("Error fetching stock data (API limit or invalid key)")
    print(data_json)
    exit()

data = data_json["Time Series (Daily)"]

# Sort by date (latest first)
sorted_data = sorted(data.items(), reverse=True)

# Extract prices
yesterday_closing_price = float(sorted_data[0][1]["4. close"])
day_before_yesterday_closing_price = float(sorted_data[1][1]["4. close"])

print("Yesterday:", yesterday_closing_price)
print("Day before yesterday:", day_before_yesterday_closing_price)

# Calculate difference
difference = yesterday_closing_price - day_before_yesterday_closing_price
up_down = "🔺" if difference > 0 else "🔻"

# Correct percentage calculation
diff_percent = round((difference / day_before_yesterday_closing_price) * 100)

print("Change:", diff_percent, "%")

# ================== STEP 2: GET NEWS ==================
if abs(diff_percent) > 5:
    print("Significant change! Fetching news...")

    news_params = {
        "apiKey": NEWS_API_KEY,
        "qInTitle": COMPANY_NAME,
        "sortBy": "publishedAt",
        "language": "en",
    }

    news_response = requests.get(NEWS_ENDPOINT, params=news_params)
    news_json = news_response.json()

    if "articles" not in news_json:
        print("Error fetching news")
        print(news_json)
        exit()

    articles = news_json["articles"]
    three_articles = articles[:3]

    # Format messages safely
    formatted_articles = []
    for article in three_articles:
        title = article.get("title", "No title")
        description = article.get("description") or "No description available"

        msg = (
            f"{STOCK_NAME}: {up_down}{diff_percent}%\n"
            f"Headline: {title}\n"
            f"Brief: {description}"
        )
        formatted_articles.append(msg)

    # ================== STEP 3: SEND SMS ==================
    client = Client(TWILIO_SID, TWILIO_AUTH_TOKEN)

    for article in formatted_articles:
        message = client.messages.create(
            body=article,
            from_=VIRTUAL_TWILIO_NUMBER,
            to=VERIFIED_NUMBER
        )
        print("✅ Sent:", message.sid)

else:
    print("No significant change. No news sent.")