# Telegram → MT5 Signal Copier (SaaS)

Automatically copies trading signals from Telegram channels to MetaTrader 5.

## Signal Format Supported

```
GOLD BUY NOW 4560
TP1 4564 / TP2 4568 / TP3 4572 / TP4 4576 / TP5 4580
SL 4547
```
And close signals:
```
#GOLD #SELL
All TARGET COMPLETED ENJOY
```

## Quick Start

### 1. Prerequisites
- Python 3.11+
- Node.js 18+
- MetaTrader 5 (installed and logged in on this PC)

### 2. Start the app
Double-click `start.bat` — it will:
- Install all dependencies
- Open `.env` for you to fill in credentials
- Start backend + frontend

### 3. Configure credentials in `backend/.env`

**Telegram API:**
- Go to https://my.telegram.org/apps
- Create an app → get API ID and API Hash
- Set your phone number

**MT5:**
- Set your MT5 account login, password, and broker server name

### 4. Add channels in the dashboard
- Open http://localhost:5173
- Go to Settings → Add Channel
- Enter the Telegram channel ID (get it with @userinfobot)
- Set lot size and TP preferences

## Architecture

```
Telegram Channel
      │ (Telethon)
      ▼
Signal Parser ──→ Database (SQLite)
      │                │
      ▼                ▼
  MT5 Service    FastAPI + WebSocket
      │                │
      ▼                ▼
MetaTrader 5    React Dashboard
```

## API Docs
Visit http://localhost:8000/docs for interactive Swagger API documentation.

## Features
- Real-time signal monitoring from multiple Telegram channels
- Automatic signal parsing (GOLD/XAUUSD, BUY/SELL, Entry, TP1-5, SL)
- Multi-TP trade splitting (one trade per TP level)
- MT5 trade execution with risk management
- Live dashboard with P&L tracking
- Manual signal testing UI
- WebSocket real-time updates
- Per-channel lot size, TP, and symbol filters
