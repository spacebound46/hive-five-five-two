import os

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

GAMMA = "https://gamma-api.polymarket.com"
DATA = "https://data-api.polymarket.com"
CLOB_WS = "wss://ws-subscriptions-clob.polymarket.com/ws/market"

TOP_MARKETS = int(os.getenv("TOP_MARKETS", "100"))
WHALE_USD = float(os.getenv("WHALE_USD", "2000"))
POLL_SECONDS = float(os.getenv("POLL_SECONDS", "5"))
MIN_WALLET_PNL = float(os.getenv("MIN_WALLET_PNL", "5000"))
DB_PATH = os.getenv("DB_PATH", "/data/hive.db")

# --- Step 2: conviction + risk ---
MIN_SCORE = float(os.getenv("MIN_SCORE", "60"))
PROPOSAL_TTL = float(os.getenv("PROPOSAL_TTL", "60"))       # seconds before a proposal is stale
BANKROLL = float(os.getenv("BANKROLL", "50"))               # paper bankroll in USD
MAX_POS_PCT = float(os.getenv("MAX_POS_PCT", "0.10"))       # max 10% of bankroll per position
MAX_EXPOSURE_PCT = float(os.getenv("MAX_EXPOSURE_PCT", "0.50"))
MAX_OPEN = int(os.getenv("MAX_OPEN", "8"))
MAX_DAILY_LOSS = float(os.getenv("MAX_DAILY_LOSS", "5"))    # USD realized loss/day before halting entries
MAX_SPREAD = float(os.getenv("MAX_SPREAD", "0.05"))
MAX_SLIPPAGE = float(os.getenv("MAX_SLIPPAGE", "0.03"))
STOP_LOSS = float(os.getenv("STOP_LOSS", "0.25"))           # exit if price falls 25% from entry
TAKE_PROFIT = float(os.getenv("TAKE_PROFIT", "0.97"))
MIN_ORDER_USD = float(os.getenv("MIN_ORDER_USD", "1"))

# --- Dashboard ---
DASH_TOKEN = os.getenv("DASH_TOKEN", "")   # if set, required (X-Token header) to flip the killswitch
