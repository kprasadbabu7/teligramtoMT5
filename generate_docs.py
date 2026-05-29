"""
Generate TG->MT5 Copier complete project documentation as PDF.
Run: python generate_docs.py
Output: TG_MT5_Copier_Documentation.pdf
"""
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from datetime import datetime

BRAND    = (99,  102, 241)
ACCENT   = (16,  185, 129)
WARN     = (245, 158,  11)
DANGER   = (239,  68,  68)
DARK     = (18,   18,  25)
LIGHT_BG = (245, 246, 250)
BORDER   = (220, 220, 230)
WHITE    = (255, 255, 255)
GRAY     = (110, 110, 130)
TEXT     = (30,   30,  50)
CODE_BG  = (240, 240, 252)
CODE_FG  = (50,   50, 130)


class PDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=22)
        self.set_margins(18, 18, 18)

    def header(self):
        if self.page_no() == 1:
            return
        self.set_fill_color(*BRAND)
        self.rect(0, 0, 210, 9, 'F')
        self.set_font('Helvetica', 'B', 7.5)
        self.set_text_color(*WHITE)
        self.set_xy(0, 0.5)
        self.cell(210, 8, 'TG->MT5 Signal Copier  --  Complete Technical Documentation', align='C')
        self.set_text_color(*TEXT)
        self.ln(5)

    def footer(self):
        self.set_y(-13)
        self.set_draw_color(*BORDER)
        self.set_line_width(0.3)
        self.line(18, self.get_y(), 192, self.get_y())
        self.set_font('Helvetica', '', 7.5)
        self.set_text_color(*GRAY)
        self.cell(0, 8,
                  f'Page {self.page_no()}  |  TG->MT5 Signal Copier v2.0  |  '
                  f'Generated {datetime.now().strftime("%Y-%m-%d")}',
                  align='C')

    # ---------- typography helpers ----------

    def h1(self, txt):
        self.ln(3)
        self.set_fill_color(*BRAND)
        self.rect(self.l_margin, self.get_y(), self.epw, 11, 'F')
        self.set_font('Helvetica', 'B', 13)
        self.set_text_color(*WHITE)
        self.cell(self.epw, 11, f'  {txt}', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*TEXT)
        self.ln(2)

    def h2(self, txt):
        self.ln(3)
        self.set_font('Helvetica', 'B', 11)
        self.set_text_color(*BRAND)
        self.set_fill_color(*LIGHT_BG)
        self.cell(self.epw, 8, f'  {txt}', fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*BRAND)
        self.set_line_width(0.4)
        self.line(self.l_margin, self.get_y(), self.l_margin + self.epw, self.get_y())
        self.set_text_color(*TEXT)
        self.ln(2)

    def h3(self, txt):
        self.ln(2)
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(*ACCENT)
        self.cell(self.epw, 6, txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*TEXT)

    def body(self, txt):
        self.set_font('Helvetica', '', 9.5)
        self.set_text_color(*TEXT)
        self.multi_cell(self.epw, 5.5, txt)
        self.ln(1)

    def bullet(self, txt, indent=5):
        self.set_font('Helvetica', '', 9.5)
        self.set_text_color(*TEXT)
        ox = self.l_margin
        self.set_x(ox + indent)
        self.set_fill_color(*BRAND)
        self.circle(self.get_x() - 1.5, self.get_y() + 3.2, 1.1, 'F')
        self.set_x(ox + indent + 3.5)
        self.multi_cell(self.epw - indent - 3.5, 5.5, txt)
        self.set_x(ox)

    def sub_bullet(self, txt, indent=12):
        self.set_font('Helvetica', '', 9)
        self.set_text_color(*GRAY)
        ox = self.l_margin
        self.set_x(ox + indent)
        self.cell(3, 5.5, '-')
        self.multi_cell(self.epw - indent - 3, 5.5, txt)
        self.set_x(ox)
        self.set_text_color(*TEXT)

    def code(self, txt):
        lines = txt.strip().split('\n')
        h = len(lines) * 5 + 5
        y0 = self.get_y()
        self.set_fill_color(*CODE_BG)
        self.set_draw_color(*BORDER)
        self.set_line_width(0.2)
        self.rect(self.l_margin, y0, self.epw, h, 'FD')
        self.set_font('Courier', '', 8.5)
        self.set_text_color(*CODE_FG)
        self.set_xy(self.l_margin + 3, y0 + 2.5)
        for line in lines:
            self.cell(self.epw - 3, 5, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_x(self.l_margin + 3)
        self.set_text_color(*TEXT)
        self.ln(2)

    def note(self, title, txt, color=ACCENT):
        self.ln(1)
        y0 = self.get_y()
        self.set_fill_color(*color)
        self.rect(self.l_margin, y0, 3, 0.1, 'F')   # will be redrawn after height known
        self.set_font('Helvetica', 'B', 9)
        self.set_text_color(*color)
        self.cell(self.epw, 6, f'  {title}', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font('Helvetica', '', 9)
        self.set_text_color(*TEXT)
        x0 = self.l_margin
        self.set_x(x0 + 4)
        self.multi_cell(self.epw - 4, 5.5, txt)
        y1 = self.get_y()
        self.set_fill_color(*color)
        self.rect(self.l_margin, y0 + 6, 2.5, y1 - y0 - 6 + 2, 'F')
        self.ln(3)

    def table(self, headers, rows, widths):
        # header row
        self.set_font('Helvetica', 'B', 8.5)
        self.set_fill_color(*BRAND)
        self.set_text_color(*WHITE)
        for h, w in zip(headers, widths):
            self.cell(w, 7, f' {h}', border=1, fill=True)
        self.ln()
        self.set_font('Helvetica', '', 8.5)
        for ri, row in enumerate(rows):
            if ri % 2 == 0:
                self.set_fill_color(*LIGHT_BG)
            else:
                self.set_fill_color(*WHITE)
            self.set_text_color(*TEXT)
            for cell, w in zip(row, widths):
                self.cell(w, 6.5, f' {cell}', border=1, fill=True)
            self.ln()
        self.set_text_color(*TEXT)
        self.ln(2)

    def kv(self, key, val):
        self.set_font('Helvetica', 'B', 9.5)
        self.set_text_color(*BRAND)
        self.cell(48, 6, key + ':')
        self.set_font('Helvetica', '', 9.5)
        self.set_text_color(*TEXT)
        self.multi_cell(self.epw - 48, 6, val)


# =============================================================================
pdf = PDF()

# =============================================================================
# COVER PAGE
# =============================================================================
pdf.add_page()

pdf.set_fill_color(*BRAND)
pdf.rect(0, 0, 210, 85, 'F')

pdf.set_fill_color(*DARK)
pdf.rect(0, 85, 210, 18, 'F')

pdf.set_font('Helvetica', 'B', 30)
pdf.set_text_color(*WHITE)
pdf.set_y(20)
pdf.cell(210, 16, 'TG -> MT5 Signal Copier', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.set_font('Helvetica', '', 14)
pdf.set_y(42)
pdf.cell(210, 10, 'Complete Technical Documentation', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.set_font('Helvetica', '', 10)
pdf.set_y(57)
pdf.cell(210, 8, 'Automated Telegram-to-MT5 Forex Signal Trading System', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.set_text_color(180, 180, 210)
pdf.set_y(88)
pdf.set_font('Helvetica', '', 9.5)
pdf.cell(210, 10, f'Version 2.0  |  {datetime.now().strftime("%B %Y")}  |  FastAPI + React + MongoDB', align='C')

pdf.set_text_color(*TEXT)
pdf.set_y(118)
pdf.set_font('Helvetica', 'B', 12)
pdf.set_text_color(*BRAND)
pdf.cell(210, 8, 'Feature Overview', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(3)

features = [
    ('[TG]',   'Real-Time Telegram Monitoring',  'Listens to multiple channels/groups as a user account (Telethon)'),
    ('[PARSE]','Smart Signal Parser',             'Handles 20+ message formats, Unicode normalisation, custom keywords'),
    ('[MT5]',  'Automated MT5 Execution',         'Market & pending orders, lot splitting across TP levels'),
    ('[TSL]',  'Registry-Based Trailing SL',      'SL moves to entry on TP1, then locks profit per TP hit'),
    ('[SYNC]', '10-Second Position Sync',         'Detects closed trades, updates floating P&L, triggers trailing SL'),
    ('[SAAS]', 'Multi-User SaaS',                 'JWT auth, packages, subscriptions, admin panel, per-user data'),
    ('[DASH]', 'Live React Dashboard',            'Real-time P&L, open positions, date filters, WebSocket updates'),
]
pdf.set_font('Helvetica', '', 9.5)
for tag, title, desc in features:
    y = pdf.get_y()
    pdf.set_fill_color(*LIGHT_BG)
    pdf.rect(18, y, 174, 13, 'FD')
    pdf.set_font('Helvetica', 'B', 9.5)
    pdf.set_text_color(*BRAND)
    pdf.set_xy(23, y + 2)
    pdf.cell(58, 5, f'{tag}  {title}')
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(*GRAY)
    pdf.set_xy(87, y + 2)
    pdf.multi_cell(103, 5, desc)
    pdf.set_y(y + 14)
pdf.set_text_color(*TEXT)

# =============================================================================
# TABLE OF CONTENTS
# =============================================================================
pdf.add_page()
pdf.h1('Table of Contents')
pdf.ln(3)
toc = [
    ('1',  'Project Overview',                       '3'),
    ('2',  'System Architecture',                    '3'),
    ('3',  'Technology Stack',                       '4'),
    ('4',  'Installation & Setup',                   '5'),
    ('5',  'Running the Application',                '6'),
    ('6',  'Signal Parsing Engine',                  '7'),
    ('7',  'Telegram Service',                       '9'),
    ('8',  'MT5 Service',                            '10'),
    ('9',  'Trade Execution Logic',                  '12'),
    ('10', 'Trailing Stop-Loss (Registry-Based)',    '13'),
    ('11', 'Position Sync Loop',                     '14'),
    ('12', 'Channel Configuration',                  '15'),
    ('13', 'Frontend -- Dashboard',                  '16'),
    ('14', 'Frontend -- Signals Page',               '17'),
    ('15', 'Frontend -- Trades Page',                '17'),
    ('16', 'Frontend -- Settings Page',              '18'),
    ('17', 'Frontend -- Connections Page',           '18'),
    ('18', 'WebSocket Real-Time Updates',            '19'),
    ('19', 'SaaS Architecture (MongoDB)',            '19'),
    ('20', 'Admin Panel',                            '20'),
    ('21', 'Security & Authentication',              '21'),
    ('22', 'Complete API Reference',                 '22'),
    ('23', 'Troubleshooting',                        '24'),
]
for num, title, page in toc:
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(*TEXT)
    pdf.cell(10, 8, num + '.')
    pdf.cell(140, 8, title)
    pdf.set_text_color(*GRAY)
    pdf.cell(22, 8, page, align='R')
    pdf.set_draw_color(*BORDER)
    pdf.set_line_width(0.15)
    pdf.line(18, pdf.get_y() + 7.8, 192, pdf.get_y() + 7.8)
    pdf.ln(8)
    pdf.set_text_color(*TEXT)

# =============================================================================
# 1. PROJECT OVERVIEW
# =============================================================================
pdf.add_page()
pdf.h1('1. Project Overview')
pdf.body(
    'TG->MT5 Signal Copier is a full-stack SaaS trading automation platform. '
    'It monitors Telegram channels for trading signals, parses them automatically using a '
    'robust multi-format parser, and executes the corresponding orders on MetaTrader 5 -- '
    'all in real time.\n\n'
    'The system supports multiple Telegram channels simultaneously, smart signal-based trailing '
    'stop-loss (using a persistent registry that survives backend restarts), automatic pending '
    'orders when the signal entry price differs from the live market price, multi-TP lot '
    'splitting, and a complete SaaS subscription model managed from an admin panel.'
)

pdf.h2('End-to-End Signal Flow')
steps = [
    'Telegram message arrives in a monitored group/channel',
    'Telegram service receives it via Telethon NewMessage event handler',
    'Signal parser normalises Unicode, detects action (BUY/SELL/CLOSE), extracts Symbol, Entry, SL, TP1-TP5',
    'Channel is matched by telegram_id or username; custom keywords applied if configured',
    'Signal saved to database (status = pending)',
    'If channel is active and signal is valid -> execute_signal() called automatically',
    'If entry price is far from current price -> pending order (LIMIT or STOP) placed at exact entry',
    'If entry is close to current price -> market order placed immediately (SL pip-distance preserved)',
    'Lot size split equally across TP levels (e.g. 0.10 / 5 TPs = 0.020 per trade)',
    'Each trade stored in DB with its TP level; registry.json records signal metadata by MT5 comment',
    'Every 10 seconds: positions synced with MT5, P&L updated, closed trades detected',
    'When a TP-level trade closes in profit -> trailing SL moves on all remaining sibling trades',
    'All events broadcast to frontend via WebSocket for live updates',
]
for i, s in enumerate(steps, 1):
    pdf.set_font('Helvetica', 'B', 9.5)
    pdf.set_text_color(*BRAND)
    pdf.cell(8, 6, f'{i}.')
    pdf.set_font('Helvetica', '', 9.5)
    pdf.set_text_color(*TEXT)
    pdf.multi_cell(pdf.epw - 8, 6, s)
    pdf.set_x(pdf.l_margin)

# =============================================================================
# 2. SYSTEM ARCHITECTURE
# =============================================================================
pdf.h1('2. System Architecture')
pdf.body('Three-tier architecture: React frontend, FastAPI backend, MongoDB cloud database, plus external integrations with Telegram API and MT5.')

layers = [
    ('Frontend (React + Vite)', 'port 5173',
     'SPA with Dashboard, Signals, Trades, Settings, Connections, Admin pages. '
     'Communicates via REST API and WebSocket. Tailwind CSS, TanStack Query, Lucide icons.'),
    ('Backend (FastAPI + Python)', 'port 8000',
     'Async REST API, WebSocket server, Telegram listener, signal parser, MT5 order manager, '
     'position sync loop (every 10s), trailing SL engine, registry persistence.'),
    ('Database (MongoDB Atlas)', 'cloud',
     'Document store for Users, Packages, Subscriptions, Channels, Signals, Trades. '
     'Accessed via Beanie ODM (async, built on Motor 3.x).'),
    ('MetaTrader 5', 'same Windows machine',
     'Desktop trading platform. Python MetaTrader5 package connects via Windows COM API. '
     'Executes market + pending orders, reads live positions and deal history.'),
    ('Telegram API (Telethon)', 'cloud',
     'User-account mode (not bot). Listens to specified groups/channels. '
     'Fires on_message callback with raw text and channel metadata.'),
]
for title, where, desc in layers:
    y = pdf.get_y()
    pdf.set_fill_color(*BRAND)
    pdf.rect(pdf.l_margin, y, 2.5, 14, 'F')
    pdf.set_xy(pdf.l_margin + 5, y + 1)
    pdf.set_font('Helvetica', 'B', 9.5)
    pdf.set_text_color(*BRAND)
    pdf.cell(62, 5.5, title)
    pdf.set_font('Helvetica', 'I', 8.5)
    pdf.set_text_color(*GRAY)
    pdf.cell(30, 5.5, where)
    pdf.ln(5.5)
    pdf.set_x(pdf.l_margin + 5)
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(*TEXT)
    pdf.multi_cell(pdf.epw - 5, 5, desc)
    pdf.ln(2)

# =============================================================================
# 3. TECHNOLOGY STACK
# =============================================================================
pdf.add_page()
pdf.h1('3. Technology Stack')
pdf.ln(2)
pdf.table(
    ['Layer', 'Technology', 'Version', 'Role'],
    [
        ('Backend Framework', 'FastAPI',        '0.115+',    'Async REST API + WebSocket'),
        ('ASGI Server',       'Uvicorn',         '0.30+',    'Production async server'),
        ('Database ORM',      'Beanie + Motor',  '1.30 / 3.7','Async MongoDB ODM'),
        ('Database',          'MongoDB Atlas',   'Cloud M0',  'Document storage'),
        ('Telegram Client',   'Telethon',        '1.36+',    'User-mode Telegram API'),
        ('MT5 Interface',     'MetaTrader5',     '5.0+',     'Windows COM to MT5'),
        ('Auth / JWT',        'python-jose',     '3.3+',     'Token generation & validation'),
        ('Password Hash',     'bcrypt',          '5.0+',     'Secure password storage'),
        ('Signal Parser',     'regex (stdlib)',  'built-in',  'Unicode-aware regex engine'),
        ('Frontend',          'React + Vite',    '18 / 5.x', 'Single-page application'),
        ('Styling',           'Tailwind CSS',    '3.4+',     'Utility-first CSS'),
        ('Server State',      'TanStack Query',  '5.0+',     'Cache + background refetch'),
        ('HTTP Client',       'Axios',           '1.7+',     'JWT interceptor + API calls'),
        ('Icons',             'Lucide React',    '0.395+',   'Consistent icon set'),
        ('PDF Docs',          'fpdf2',           '2.8+',     'PDF generation'),
    ],
    [42, 40, 26, 66]
)

# =============================================================================
# 4. INSTALLATION & SETUP
# =============================================================================
pdf.h1('4. Installation & Setup')

pdf.h2('Prerequisites')
for req in [
    'Windows 10 or 11  (MetaTrader5 Python package is Windows-only)',
    'Python 3.11 or 3.12 recommended (3.13 has minor package compatibility gaps)',
    'Node.js 18+ with npm',
    'MetaTrader 5 desktop app installed and logged into your broker account',
    'MongoDB Atlas account -- free M0 tier is sufficient',
    'Telegram account -- API credentials from my.telegram.org (not BotFather)',
]:
    pdf.bullet(req)

pdf.h2('Backend Setup')
pdf.code('''cd e:\\Prasad\\TeligramCopyear\\backend

python -m venv venv
.\\venv\\Scripts\\activate

pip install --prefer-binary -r requirements.txt''')

pdf.h2('Frontend Setup')
pdf.code('''cd e:\\Prasad\\TeligramCopyear\\frontend
npm install''')

pdf.h2('Environment File (backend/.env)')
pdf.body('Create backend/.env -- never commit this file to git:')
pdf.code('''# Telegram (from my.telegram.org -> My Applications)
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=abcdef1234567890abcdef1234567890
TELEGRAM_PHONE=+919876543210

# MetaTrader 5
MT5_LOGIN=101234567
MT5_PASSWORD=YourMT5Password
MT5_SERVER=XMGlobal-MT5 5

# MongoDB Atlas  (encode @ in password as %40)
MONGODB_URL=mongodb+srv://user:pass%40word@cluster.mongodb.net/
MONGODB_DB_NAME=tg_mt5_copier

# JWT Auth
JWT_SECRET_KEY=replace_with_64_random_chars_hex_string_here
JWT_EXPIRE_MINUTES=10080

# Admin account (created on first startup)
ADMIN_EMAIL=admin@yourdomain.com
ADMIN_PASSWORD=StrongAdminPass123

# Trade settings
HOST=0.0.0.0
PORT=8000
DEFAULT_LOT_SIZE=0.01
MAGIC_NUMBER=20240101''')

pdf.h2('MongoDB Atlas Setup Steps')
for s in [
    'Create free account at cloud.mongodb.com',
    'Create new cluster -> choose free M0 tier',
    'Database Access -> Add new user with readWrite role',
    'Network Access -> Add IP 0.0.0.0/0 (allow from anywhere)',
    'Connect -> Drivers -> copy connection string into .env MONGODB_URL',
    'Important: if password contains @ encode it as %40 in the URL',
]:
    pdf.bullet(s)

# =============================================================================
# 5. RUNNING THE APPLICATION
# =============================================================================
pdf.add_page()
pdf.h1('5. Running the Application')

pdf.h2('First-Time: Create Admin User')
pdf.code('''cd e:\\Prasad\\TeligramCopyear\\backend
.\\venv\\Scripts\\python.exe reset_admin.py''')

pdf.h2('Start Backend')
pdf.code('''.\\venv\\Scripts\\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload''')

pdf.h2('Expected Startup Output')
pdf.code('''INFO  main - Starting up...
INFO  main - Admin user already exists
INFO  mt5_service - MT5 connected: 101234567 @ XMGlobal-MT5 5
INFO  main - Connecting to Telegram ...
INFO  telethon - Connected!
INFO  main - Monitoring: [-1001234567890, @GoldSignals]
INFO  Application startup complete.''')

pdf.note('Telegram OTP (first run only)',
         'First time the Telegram client connects, it sends an OTP to your phone. '
         'Type the code in the backend terminal. A .session file is then saved and '
         'future startups are fully automatic -- no OTP needed again.', color=WARN)

pdf.h2('Start Frontend')
pdf.code('''cd e:\\Prasad\\TeligramCopyear\\frontend
npm run dev
# Open: http://localhost:5173''')

pdf.h2('Kill Stale Backend (Port 8000 In Use)')
pdf.code('''netstat -ano | findstr :8000
taskkill /PID <pid_from_above> /F''')

# =============================================================================
# 6. SIGNAL PARSING ENGINE
# =============================================================================
pdf.add_page()
pdf.h1('6. Signal Parsing Engine  (signal_parser.py)')
pdf.body(
    'The parser handles 20+ real-world Telegram signal formats using Unicode normalisation, '
    'flexible regex patterns, and multiple fallback strategies. It is channel-keyword-aware: '
    'each channel can override the default patterns with its own keywords.'
)

pdf.h2('Parsing Pipeline')
steps = [
    'Unicode normalisation: Greek/Cyrillic look-alikes -> ASCII, math bold/italic fonts -> plain, superscript digits (TP1) -> TP1',
    'Close signal detection: "TP HIT", "SL HIT", "all targets", "close all", "book profit" -> action=CLOSE, parsed_ok=False (not executed)',
    'Symbol extraction: known aliases (GOLD->XAUUSD, BTC->BTCUSD, NASDAQ->NAS100), 6-letter forex fallback',
    'Action extraction: BUY / SELL variants (BUYNOW, BUY NOW, SELL SHORT, SEEL typo corrected)',
    'Entry price: patterns "BUY 4560", "@ 4560", "ENTRY: 4560", "NOW 4543", "SELL 4690/4695" (range -> midpoint)',
    'TP extraction (5 levels): numbered TP1..TP5, bare list "TP 4495 / TP 4500", slash list "TP 4495/4500/4505", comma list "TARGETS 4525, 4530"',
    'SL extraction: SL / S-L / STOP LOSS / STOP: patterns; pips fallback "100 PIPS" stores sl_pips for later distance calculation',
    'Custom keyword override: channel fields kw_entry, kw_tp1..kw_tp5, kw_sl replace default patterns when set',
    'Returns ParsedSignal dataclass with all fields + parsed_ok flag + notes list for debugging',
]
for i, s in enumerate(steps, 1):
    pdf.set_font('Helvetica', 'B', 9.5)
    pdf.set_text_color(*BRAND)
    pdf.cell(8, 6, f'{i}.')
    pdf.set_font('Helvetica', '', 9.5)
    pdf.set_text_color(*TEXT)
    pdf.multi_cell(pdf.epw - 8, 6, s)
    pdf.set_x(pdf.l_margin)

pdf.h2('Supported Message Formats -- Examples')
pdf.code('''-- Format 1: Standard multi-line --
GOLD SELL NOW 4506
TP1 4502
TP2 4498
TP3 4494
TP4 4490
TP5 4486
SL 4520

-- Format 2: Compact with @ entry --
XAUUSD BUY @ 1920.50
Target 1: 1925  Target 2: 1930  Target 3: 1935
Stop Loss: 1915

-- Format 3: Slash-separated TPs --
EURUSD SELL 1.0850
TP: 1.0820/1.0790/1.0760
SL: 1.0880

-- Format 4: Entry range --
GBPUSD BUY 1.2690/1.2695
TP1 1.2720  SL 1.2660

-- Format 5: Pips SL --
NAS100 BUY NOW
TP1 19500  TP2 19600
SL 150 PIPS''')

pdf.h2('Symbol Alias Map (key examples)')
pdf.table(
    ['Signal Text', 'Resolved Symbol', 'Signal Text', 'Resolved Symbol'],
    [
        ('GOLD',    'XAUUSD',  'SILVER',   'XAGUSD'),
        ('BTC',     'BTCUSD',  'ETH',      'ETHUSD'),
        ('NASDAQ',  'NAS100',  'US30',     'US30'),
        ('OIL',     'USOIL',   'GAS',      'NATGAS'),
        ('SP500',   'SPX500',  'DAX',      'GER40'),
    ],
    [38, 38, 38, 38]
)

pdf.h2('ParsedSignal Dataclass Fields')
pdf.table(
    ['Field', 'Type', 'Description'],
    [
        ('symbol',       'str',            'Resolved broker symbol (e.g. XAUUSD)'),
        ('action',       'str',            'BUY, SELL, or CLOSE'),
        ('entry_price',  'float | None',   'Signal entry price (None = market order)'),
        ('sl',           'float | None',   'Stop-loss price'),
        ('sl_pips',      'float | None',   'Stop-loss in pips (if price not given)'),
        ('tp1..tp5',     'float | None',   'Up to 5 take-profit price levels'),
        ('parsed_ok',    'bool',           'True only if action+symbol both found'),
        ('notes',        'list[str]',      'Debug notes explaining parsing decisions'),
    ],
    [35, 30, 109]
)

pdf.note('Custom Keywords',
         'If a channel uses non-standard labels (e.g. "ENTRY:" instead of the price after BUY), '
         'set kw_entry="ENTRY" in the channel settings. The parser then looks for '
         '"ENTRY: <number>" pattern instead of the default detection logic. '
         'Leave blank to use built-in patterns. All keywords are case-insensitive.',
         color=BRAND)

# =============================================================================
# 7. TELEGRAM SERVICE
# =============================================================================
pdf.add_page()
pdf.h1('7. Telegram Service  (telegram_service.py)')
pdf.body(
    'Uses the Telethon library to connect as a Telegram USER account (not a bot). '
    'This allows monitoring private channels and groups that bots cannot access.'
)

pdf.h2('Connection & Authentication')
for b in [
    'Connects using API_ID + API_HASH + PHONE from .env',
    'First connection: prompts for OTP sent to phone; saves session to telegram_session.session file',
    'Subsequent connections: loads session file, no OTP needed',
    'Session file location: backend/ directory (do NOT commit to git)',
    'If session is invalid/expired: delete the .session file and restart the backend',
]:
    pdf.bullet(b)

pdf.h2('Channel Monitoring')
pdf.bullet('set_monitored_channels(ids_and_usernames): updates the watched list at runtime')
pdf.bullet('Accepts numeric IDs (e.g. -1001234567890) and @usernames (e.g. @GoldSignals)')
pdf.bullet('Automatically joins public channels so the client receives their messages')
pdf.bullet('Numeric ID normalisation: -100XXXXXXXXXX, -XXXXXXXXXX, XXXXXXXXXX all match the same channel')

pdf.h2('Message Filtering')
pdf.bullet('Skips messages shorter than 20 characters')
pdf.bullet('Skips update messages: "TP1 HIT", "SL HIT", "TP REACHED" etc. (is_update_message() check)')
pdf.bullet('Skips messages from channels NOT in the monitored list')
pdf.bullet('Passes raw text + channel metadata (telegram_id, name, username) to on_message callback')

pdf.h2('get_dialogs() Endpoint')
pdf.body(
    'Returns all channels/groups the Telegram account is a member of. '
    'Used in the Connections page to let users pick which channels to monitor '
    'without needing to know the numeric ID.'
)

pdf.h2('Key Methods')
pdf.table(
    ['Method', 'Description'],
    [
        ('start()',                    'Connect to Telegram; register NewMessage event handler'),
        ('stop()',                     'Disconnect client cleanly'),
        ('set_monitored_channels(ids)','Update watched channel list; join public channels async'),
        ('get_dialogs()',              'List all channels/groups with id, name, username, type'),
        ('set_message_callback(fn)',   'Register the function called on each new message'),
    ],
    [68, 106]
)

# =============================================================================
# 8. MT5 SERVICE
# =============================================================================
pdf.add_page()
pdf.h1('8. MT5 Service  (mt5_service.py)')
pdf.body(
    'Wraps the MetaTrader5 Python package. When the package is not installed '
    '(non-Windows dev machines), the service runs in DEMO mode with random tickets.'
)

pdf.h2('Demo Mode')
pdf.body(
    'If "import MetaTrader5" fails, the service sets MT5_AVAILABLE=False. '
    'All methods return realistic dummy data: account balance $10,000, random tickets, '
    'simulated profits. The rest of the application works identically.'
)

pdf.h2('Connection')
pdf.code('''mt5.initialize(login=MT5_LOGIN, password=MT5_PASSWORD, server=MT5_SERVER)
info = mt5.account_info()
# Stores: login, server, balance, equity, margin, free_margin, profit, currency, leverage''')

pdf.h2('place_order() -- Market vs Pending Decision')
pdf.body('The method automatically selects order type based on entry price vs current price:')
pdf.table(
    ['Condition', 'Order Type', 'MT5 Action'],
    [
        ('No entry price / entry within 5 pips',  'Market',      'TRADE_ACTION_DEAL (immediate fill)'),
        ('SELL: entry > current bid',              'SELL LIMIT',  'TRADE_ACTION_PENDING at entry'),
        ('SELL: entry < current bid',              'SELL STOP',   'TRADE_ACTION_PENDING at entry'),
        ('BUY: entry < current ask',               'BUY LIMIT',   'TRADE_ACTION_PENDING at entry'),
        ('BUY: entry > current ask',               'BUY STOP',    'TRADE_ACTION_PENDING at entry'),
    ],
    [68, 38, 68]
)

pdf.h2('SL Distance Preservation (Market Orders)')
pdf.body(
    'When signal says "BUY at 1920, SL 1910" (100 pip distance) but the market fills at 1921.50, '
    'the SL is adjusted to 1911.50 to preserve the same 100 pip risk distance from the actual fill price.'
)
pdf.code('''sl_distance = abs(entry_price - original_sl)   # = 10.0
adjusted_sl = fill_price - sl_distance           # BUY: fill - distance
             # = 1921.50 - 10.0 = 1911.50''')

pdf.h2('_sanitize_stops() -- Prevent Retcode 10016')
pdf.body(
    'Each broker sets a minimum stop distance (trade_stops_level in points). '
    'If SL or TP would violate this, the stop is silently dropped and the order placed without it. '
    'A warning is logged. You can set the stop manually in MT5 after the order fills.'
)

pdf.h2('get_open_positions()')
pdf.body('Returns live MT5 positions with these fields:')
pdf.table(
    ['Field', 'Source', 'Description'],
    [
        ('ticket',        'p.ticket',        'MT5 position ticket number'),
        ('symbol',        'p.symbol',        'Trading symbol'),
        ('type',          'p.type',          'BUY or SELL'),
        ('volume',        'p.volume',        'Lot size'),
        ('open_price',    'p.price_open',    'Actual fill price (not signal entry)'),
        ('current_price', 'p.price_current', 'Live market price'),
        ('sl',            'p.sl',            'Current stop-loss level'),
        ('tp',            'p.tp',            'Current take-profit level'),
        ('profit',        'p.profit',        'Floating P&L in account currency'),
        ('comment',       'p.comment',       'TG{signal_id[-8:]}-TP{level}'),
        ('magic',         'p.magic',         'Magic number (20240101 default)'),
        ('opened_at',     'p.time',          'ISO timestamp of position open'),
    ],
    [35, 35, 104]
)

pdf.h2('Other Key Methods')
pdf.table(
    ['Method', 'Description'],
    [
        ('close_trade(ticket, symbol, action, lot)',   'Execute opposite DEAL to close position'),
        ('modify_trade_sl(ticket, symbol, sl, tp)',    'Update SL/TP on open position (TRADE_ACTION_SLTP)'),
        ('cancel_pending_order(ticket)',               'Remove unfilled pending order (TRADE_ACTION_REMOVE)'),
        ('get_pending_orders()',                       'List all open pending orders with type names'),
        ('get_closed_trade_profit(ticket)',            'Sum profit+swap+commission from deal history'),
        ('get_symbol_info(symbol)',                    'bid, ask, digits, point; auto-tries .a + . + m suffixes'),
    ],
    [75, 99]
)

# =============================================================================
# 9. TRADE EXECUTION LOGIC
# =============================================================================
pdf.add_page()
pdf.h1('9. Trade Execution Logic  (trade_manager.py / main.py)')

pdf.h2('execute_signal() Flow')
steps = [
    'Load signal from database; load associated channel',
    'Determine lot_size: channel.lot_size or DEFAULT_LOT_SIZE from config',
    'If action == CLOSE -> delegate to _handle_close()',
    'Validate parsed_ok and action in (BUY, SELL); skip otherwise',
    'Resolve broker symbol: check channel symbol_overrides, try suffixes, fallback to parsed symbol',
    'Build TP list [tp1, tp2, tp3, tp4, tp5] -- filter out None values',
    'If channel.use_tp1_only: truncate list to [tp1]',
    'Compute lot_per_tp = lot_size / len(tp_levels), minimum 0.01',
    'For each TP level: call mt5_service.place_order() with comment "TG{id[-8:]}-TP{i}"',
    'Insert Trade document with tp_level, status=open/error, mt5_ticket',
    'Register trade in registry: comment -> {signal_id, tp_level, sl, tp1-5, ...}',
    'Update signal status to "executed" or "failed"',
]
for i, s in enumerate(steps, 1):
    pdf.set_font('Helvetica', 'B', 9.5)
    pdf.set_text_color(*BRAND)
    pdf.cell(8, 6, f'{i}.')
    pdf.set_font('Helvetica', '', 9.5)
    pdf.set_text_color(*TEXT)
    pdf.multi_cell(pdf.epw - 8, 6, s)
    pdf.set_x(pdf.l_margin)

pdf.h2('Multi-TP Lot Splitting Example')
pdf.code('''Signal: GOLD SELL NOW 4506
TP1=4502  TP2=4498  TP3=4494  TP4=4490  TP5=4486
Channel lot_size = 0.10

lot_per_tp = 0.10 / 5 = 0.020 (rounded, min 0.01)

Trade 1: SELL 0.020 lots, TP=4502, comment="TGf92c7f8c-TP1"
Trade 2: SELL 0.020 lots, TP=4498, comment="TGf92c7f8c-TP2"
Trade 3: SELL 0.020 lots, TP=4494, comment="TGf92c7f8c-TP3"
Trade 4: SELL 0.020 lots, TP=4490, comment="TGf92c7f8c-TP4"
Trade 5: SELL 0.020 lots, TP=4486, comment="TGf92c7f8c-TP5"''')

pdf.h2('Symbol Resolution')
pdf.code('''def _resolve_broker_symbol(parsed_symbol, channel):
    # 1. Check channel.symbol_overrides (e.g. "XAUUSD=GOLD,XAGUSD=SILVER")
    # 2. Try base symbol (XAUUSD)
    # 3. Try suffixes: XAUUSDm, XAUUSD.a, XAUUSD+
    # 4. Fall back to parsed_symbol unchanged''')

pdf.h2('CLOSE Signal Handling')
pdf.body(
    'When signal action == CLOSE, the system finds all open DB trades for the symbol '
    'and calls mt5_service.close_trade() for each one. This flattens all positions '
    'in that symbol regardless of which TP level they were targeting.'
)

# =============================================================================
# 10. TRAILING STOP-LOSS
# =============================================================================
pdf.add_page()
pdf.h1('10. Trailing Stop-Loss  (Registry-Based)')
pdf.body(
    'The trailing SL is signal-based, not pip-based. When a TP-level trade closes in profit, '
    'the SL of all remaining sibling trades (same signal, still open) is automatically moved '
    'to lock in progressively more profit. The system uses a persistent registry so this '
    'logic survives backend restarts.'
)

pdf.h2('How to Enable')
pdf.bullet('Go to Settings page -> Edit channel -> Toggle "Trailing SL" to ON -> Save')
pdf.bullet('Only channels with trailing_sl=True will have their trades tracked')

pdf.h2('SL Movement Rules')
pdf.table(
    ['Event (TP that closed)', 'New SL for Remaining Trades', 'Result'],
    [
        ('TP1 hit', 'Entry Price',  'Breakeven -- guaranteed no loss on remaining trades'),
        ('TP2 hit', 'TP1 Price',   'Locks in at least TP1 profit per remaining trade'),
        ('TP3 hit', 'TP2 Price',   'Locks in at least TP2 profit per remaining trade'),
        ('TP4 hit', 'TP3 Price',   'Locks in at least TP3 profit per remaining trade'),
        ('TP5 hit', 'N/A',         'Last trade -- no siblings left to modify'),
    ],
    [42, 42, 90]
)

pdf.h2('Registry Design')
pdf.body(
    'Each trade is registered in registry.json (or DB) keyed by its MT5 comment string. '
    'The registry entry stores: signal_id, channel_id, tp_level, entry_price, sl, tp1-tp5. '
    'This design allows the backend to recover full signal context after a restart, '
    'preventing loss of trailing SL state when the server is restarted.'
)

pdf.h2('Signal Isolation')
pdf.body(
    'The system matches siblings by EXACT signal_id. This prevents cross-contamination '
    'when two different signals are open on the same symbol simultaneously. '
    'Each signal manages only its own TP-level trades.'
)

pdf.h2('Step-by-Step Example (GOLD SELL)')
pdf.code('''Signal:  GOLD SELL @ 4506  SL 4520  TP1=4502 TP2=4498 TP3=4494 TP4=4490 TP5=4486
5 trades opened, each 0.002 lots, SL=4520 on all

--- Price drops to 4502 -> TP1 trade closes (profit +$0.40) ---
Siblings remaining: TP2, TP3, TP4, TP5 (still open)
Action: modify_trade_sl(SL -> 4506) on TP2, TP3, TP4, TP5
Effect: SL moved from 4520 to ENTRY (4506) = breakeven

--- Price drops to 4498 -> TP2 trade closes (profit +$0.80) ---
Siblings remaining: TP3, TP4, TP5
Action: modify_trade_sl(SL -> 4502) on TP3, TP4, TP5
Effect: SL locked at TP1 = minimum profit guaranteed

--- Price drops to 4494 -> TP3 trade closes (profit +$1.20) ---
Siblings remaining: TP4, TP5
Action: modify_trade_sl(SL -> 4498) on TP4, TP5
Effect: SL locked at TP2 = even more profit locked in''')

# =============================================================================
# 11. POSITION SYNC LOOP
# =============================================================================
pdf.add_page()
pdf.h1('11. Position Sync Loop  (main.py: _sync_positions)')
pdf.body('Runs every 10 seconds as a background asyncio task. Keeps DB in sync with live MT5 state.')

pdf.h2('Sync Steps')
steps = [
    'Skip if MT5 not connected',
    'Load all open trades from DB where mt5_ticket is not null',
    'Fetch live positions from MT5 -> set of live_tickets',
    'Build live_profit dict: ticket -> current P&L',
    'Pending order fill detection: for positions whose ticket is not in DB, '
    'match by comment string (comment contains last 8 chars of signal_id). '
    'If matched, update DB trade ticket to the new position ticket',
    'For each DB open trade: if ticket in live_tickets -> update floating P&L if changed',
    'For each DB open trade: if ticket NOT in live_tickets -> trade closed; '
    'retrieve final profit from _profit_cache or MT5 deal history; '
    'mark status=closed, set closed_at timestamp',
    'Collect trades that closed in profit this cycle -> sort by tp_level',
    'For each such trade: if channel.trailing_sl -> call _apply_trailing_sl()',
    'Broadcast "positions_updated" WebSocket event if any changes detected',
]
for i, s in enumerate(steps, 1):
    pdf.set_font('Helvetica', 'B', 9.5)
    pdf.set_text_color(*BRAND)
    pdf.cell(8, 6, f'{i}.')
    pdf.set_font('Helvetica', '', 9.5)
    pdf.set_text_color(*TEXT)
    pdf.multi_cell(pdf.epw - 8, 6, s)
    pdf.set_x(pdf.l_margin)

pdf.h2('Pending Order Ticket Matching')
pdf.body(
    'When MT5 fills a pending order, the position ticket is often the same as the order ticket. '
    'However, some brokers assign a new ticket for the position. The sync loop handles this by '
    'scanning positions whose tickets are not in the DB, and matching them to untracked DB trades '
    'by looking for the trade ticket number in the position comment string.'
)

pdf.h2('Profit Cache')
pdf.body(
    '_profit_cache (dict) stores the last known P&L for each ticket. '
    'When a position disappears from MT5 live positions, the cache provides the final '
    'P&L before it is confirmed via deal history. This prevents showing $0 profit briefly.'
)

pdf.h2('Stale Pending Order Cleanup')
pdf.body(
    'A separate loop runs every 60 seconds. Any pending orders older than 30 minutes '
    'that were placed by the copier (identified by comment starting with "TG") are '
    'automatically cancelled. This prevents zombie orders from accumulating.'
)

# =============================================================================
# 12. CHANNEL CONFIGURATION
# =============================================================================
pdf.add_page()
pdf.h1('12. Channel Configuration  (Settings Page)')

pdf.h2('All Channel Settings')
pdf.table(
    ['Setting', 'Default', 'Description'],
    [
        ('Name',             'auto-detected', 'Display label in UI'),
        ('Telegram ID',      'required',      'Numeric ID (-1001234567890) or @username'),
        ('Lot Size',         '0.01',          'Total lots per signal (split across TPs)'),
        ('Max TPs',          '5',             'Maximum number of TP levels to trade'),
        ('Default SL Pips',  '0',             'Fallback SL distance if signal has no SL price'),
        ('Trailing SL',      'off',           'Enable signal-based trailing stop-loss'),
        ('Use TP1 Only',     'off',           'Trade only first TP with full lot size'),
        ('Symbol Overrides', 'none',          'Map signal symbols: XAUUSD=GOLD,XAGUSD=SILVER'),
        ('Allowed Symbols',  'all',           'Whitelist symbols (blank = accept all)'),
        ('Active',           'on',            'Toggle signal processing on/off'),
        ('kw_entry',         'built-in',      'Custom keyword for entry price extraction'),
        ('kw_tp1..kw_tp5',   'built-in',      'Custom keywords for TP1 through TP5'),
        ('kw_sl',            'built-in',      'Custom keyword for stop-loss extraction'),
    ],
    [45, 30, 99]
)

pdf.h2('Finding a Channel Telegram ID')
pdf.bullet('Forward a message from the channel to @userinfobot on Telegram')
pdf.bullet('Use GET /api/telegram/dialogs -- lists all groups the account is in with numeric IDs')
pdf.bullet('The app auto-updates the numeric ID when a message arrives from a username-matched channel')

pdf.h2('Symbol Override Format')
pdf.code('''# In channel settings -> Symbol Overrides field:
XAUUSD=GOLD,XAGUSD=SILVER,BTCUSD=Bitcoin

# Means: when signal says XAUUSD, place order on GOLD
# Multiple overrides separated by commas
# Left side = what the signal says, right side = broker symbol''')

pdf.h2('Adding a Channel')
for s in [
    'Settings page -> click + Add Channel button',
    'Paste the t.me link OR @username OR numeric ID',
    'Set lot size, configure any overrides',
    'Click Save -> channel starts being monitored immediately',
    'Toggle the active switch to pause/resume without deleting',
]:
    pdf.bullet(s)

# =============================================================================
# 13-14. FRONTEND PAGES
# =============================================================================
pdf.add_page()
pdf.h1('13. Frontend -- Dashboard Page')
pdf.body('Real-time overview. Data auto-refreshes every 10-15 seconds. WebSocket invalidates cache on events.')

pdf.h2('Stat Cards')
pdf.table(
    ['Card', 'Data Source', 'Description'],
    [
        ('Balance / Equity',  'MT5 live',     'Account balance and equity from MT5'),
        ('Realized P&L',      'MongoDB',      'Sum of profit from all closed trades'),
        ('Floating P&L',      'MT5 live',     'Sum of current profit from open positions'),
        ('Win Rate',          'MongoDB',      'Closed wins / (wins + losses) x 100%'),
        ('Open Trades',       'MongoDB+MT5',  'Count of open DB trades and MT5 positions'),
    ],
    [42, 38, 94]
)

pdf.h2('Date Range Filter')
pdf.body('Filter stat cards and recent signals by date range. Uses start_date/end_date query params sent to backend.')

pdf.h2('Live MT5 Positions Table')
pdf.body('Pulls from GET /api/mt5/positions every 5 seconds. Shows actual fill prices from MT5, not signal prices.')

pdf.h2('Recent Signals')
pdf.body('Last 10 signals, filtered by channel and date. Each shown as a SignalCard with symbol, action, entry/SL/TPs.')

pdf.h1('14. Frontend -- Signals Page')

pdf.h2('Manual Signal Tester')
pdf.bullet('Paste any raw signal text into the textarea')
pdf.bullet('Parser response shows extracted fields (symbol, action, entry, SL, TPs)')
pdf.bullet('Check "Auto-execute" to send the trade to MT5 live')
pdf.bullet('Sample signal button fills in a GOLD SELL example')

pdf.h2('Status Tabs with Counts')
for t in ['All', 'Pending (parsed but not executed)', 'Needs SL (parsed_ok but no SL)', 'Executed', 'Failed', 'Skipped']:
    pdf.bullet(t)

pdf.h2('Date Range + Channel Filter')
pdf.body('Filter signals by received date and by specific Telegram channel. Params sent as query string to /api/signals.')

# =============================================================================
# 15-16. MORE FRONTEND
# =============================================================================
pdf.add_page()
pdf.h1('15. Frontend -- Trades Page')

pdf.h2('Three Tabs')
pdf.table(
    ['Tab', 'Data Source', 'Refresh', 'Description'],
    [
        ('Open',    'GET /api/mt5/positions',     '5 sec',     'Live MT5 positions -- real fill price, live P&L'),
        ('Pending', 'GET /api/mt5/pending-orders','on demand', 'Unfilled pending orders from MT5'),
        ('History', 'MongoDB trades (closed)',    '15 sec',    'Closed trades with realized profit'),
    ],
    [25, 60, 25, 64]
)

pdf.h2('Statistics Bar')
pdf.bullet('Open (MT5): count of live positions')
pdf.bullet('Closed (DB): total closed trades in database')
pdf.bullet('Win Rate: wins / (wins+losses) percentage')
pdf.bullet('Realized P&L: sum of all closed trade profits')
pdf.bullet('Floating P&L: sum of current profit on open positions')

pdf.h2('Actions')
pdf.bullet('Close button per row: closes single position at market price')
pdf.bullet('Close All (N) button: confirms then closes all open positions')
pdf.bullet('Cancel button on pending orders: removes unfilled order from MT5')

pdf.h1('16. Frontend -- Settings Page')

pdf.h2('Channel Cards')
pdf.body('Each channel shows: name, telegram ID, lot size, active/paused indicator, trailing SL badge, TP1-only badge.')

pdf.h2('Channel Modal')
pdf.body('Opens on Add or Edit. Fields: Name, Telegram ID, Lot Size, Max TPs, Default SL Pips, Symbol Overrides, toggles for Trailing SL and TP1 Only.')

pdf.h2('Keyword Overrides (Collapsible)')
pdf.body('Expandable section at bottom of modal with inputs for kw_entry, kw_tp1-5, kw_sl. Leave blank to use built-in patterns.')

pdf.h1('17. Frontend -- Connections Page')

pdf.h2('MT5 Section')
pdf.bullet('Inputs: Login, Password, Server')
pdf.bullet('Save & Connect button calls PUT /api/settings then POST /api/mt5/connect')
pdf.bullet('Shows account number and balance when connected (green badge)')

pdf.h2('Telegram Section')
pdf.bullet('Inputs: API ID, API Hash, Phone Number')
pdf.bullet('Instructions link to my.telegram.org for credentials')
pdf.bullet('Orange warning banner: "First connection will prompt for OTP in backend terminal"')
pdf.bullet('Shows monitored channel count when connected')

# =============================================================================
# 18. WEBSOCKET
# =============================================================================
pdf.add_page()
pdf.h1('18. WebSocket Real-Time Updates')
pdf.body('Frontend connects to ws://localhost:8000/ws. No polling needed -- data updates automatically.')

pdf.table(
    ['Event', 'Triggered When', 'Frontend Reaction'],
    [
        ('new_signal',          'Telegram message received + parsed',    'Invalidate signals query cache'),
        ('signal_executed',     'Trade(s) placed on MT5',                'Invalidate signals + stats + trades'),
        ('positions_updated',   'Sync loop detects any change',          'Invalidate trades + stats + dashboard'),
        ('telegram_connected',  'Telegram client connects/disconnects',  'Update status in sidebar'),
        ('trailing_sl_applied', 'Trailing SL moved on a trade',          'Show notification; invalidate trades'),
        ('signal_needs_sl',     'Signal parsed but no SL found',         'Show SL input modal in sidebar'),
    ],
    [45, 65, 64]
)

pdf.h2('WebSocket Manager (websocket_manager.py)')
pdf.body('Simple manager that holds a list of active WebSocket connections and broadcasts JSON messages to all of them. Auto-removes disconnected clients on next broadcast.')

# =============================================================================
# 19. SAAS ARCHITECTURE
# =============================================================================
pdf.h1('19. SaaS Architecture (MongoDB)')
pdf.body('The SaaS version uses MongoDB + Beanie ODM instead of JSON files. Adds multi-user support with JWT auth and subscription management.')

pdf.h2('MongoDB Collections (Beanie Documents)')
pdf.table(
    ['Collection', 'Key Fields', 'Purpose'],
    [
        ('users',         'email, hashed_password, is_admin, is_active',      'User accounts'),
        ('packages',      'name, days, price, is_active',                     'Subscription tiers'),
        ('subscriptions', 'user_id, package_id, start_date, end_date, status','User access periods'),
        ('channels',      'user_id, telegram_id, username, lot_size, ...',    'Per-user channel config'),
        ('signals',       'channel_id, user_id, symbol, action, entry, ...',  'Received signals'),
        ('trades',        'signal_id, user_id, mt5_ticket, tp_level, ...',    'Executed MT5 trades'),
    ],
    [32, 72, 70]
)

pdf.h2('Authentication Flow')
for s in [
    'User POSTs to /api/auth/register -> hashed password stored, JWT returned',
    'User POSTs to /api/auth/login -> verify bcrypt hash, return JWT access token',
    'All subsequent requests: Authorization: Bearer <token> header',
    'get_current_user() dependency decodes JWT, loads User from DB',
    'require_subscription() dependency checks for active Subscription document',
    'Admin users bypass require_subscription() completely',
    'Token expiry: 7 days default (JWT_EXPIRE_MINUTES=10080)',
]:
    pdf.bullet(s)

pdf.h2('Beanie Version Compatibility')
pdf.note('Important Version Pin',
         'Use Beanie >=1.26.0,<2.0.0 with Motor 3.7.1. '
         'Beanie 2.x requires Motor features (append_metadata) not yet available in Motor 3.7.1, '
         'causing TypeError on startup. Pin in requirements.txt: "beanie>=1.26.0,<2.0.0"',
         color=DANGER)

# =============================================================================
# 20. ADMIN PANEL
# =============================================================================
pdf.add_page()
pdf.h1('20. Admin Panel  (Admin.jsx + routers/admin.py)')
pdf.body('Accessible only to admin users. Three tabs: Packages, Users, Subscriptions.')

pdf.h2('Packages Tab')
pdf.table(
    ['Field', 'Type', 'Example'],
    [
        ('Name',        'text',    'Monthly Pro'),
        ('Description', 'text',    '30-day full access'),
        ('Days',        'integer', '30'),
        ('Price ($)',   'decimal', '29.00'),
        ('Active',      'toggle',  'Yes -- shows in subscription assignment dropdown'),
    ],
    [40, 30, 104]
)

pdf.h2('Users Tab')
pdf.bullet('View all registered users with email, name, subscription status, expiry date')
pdf.bullet('Toggle account active/inactive (disabled users cannot log in)')
pdf.bullet('Admin accounts cannot be disabled through this toggle')
pdf.bullet('Subscription status shown as: Active (until date), Expired, or None')

pdf.h2('Subscriptions Tab')
pdf.bullet('Select user from dropdown -> select package -> click Assign Subscription')
pdf.bullet('This cancels any existing active subscription and creates a new one immediately')
pdf.bullet('Subscription start = today, end = today + package.days')
pdf.bullet('Click X button to revoke a subscription immediately (status -> cancelled)')

pdf.h2('Admin API Endpoints (all require require_admin)')
pdf.table(
    ['Method', 'Path', 'Description'],
    [
        ('GET',    '/api/admin/packages',            'List all packages'),
        ('POST',   '/api/admin/packages',            'Create new package'),
        ('PATCH',  '/api/admin/packages/{id}',       'Update package fields'),
        ('DELETE', '/api/admin/packages/{id}',       'Delete package'),
        ('GET',    '/api/admin/users',               'List all users with subscription status'),
        ('PATCH',  '/api/admin/users/{id}/toggle',   'Toggle user active/inactive'),
        ('GET',    '/api/admin/subscriptions',       'List all subscriptions'),
        ('POST',   '/api/admin/subscriptions',       'Assign package to user'),
        ('DELETE', '/api/admin/subscriptions/{id}',  'Revoke subscription'),
    ],
    [18, 68, 88]
)

# =============================================================================
# 21. SECURITY
# =============================================================================
pdf.add_page()
pdf.h1('21. Security & Authentication')

pdf.h2('JWT Bearer Tokens')
pdf.bullet('Algorithm: HS256, signed with JWT_SECRET_KEY from .env')
pdf.bullet('All protected endpoints use get_current_user() FastAPI dependency')
pdf.bullet('Token included automatically via Axios request interceptor in frontend')
pdf.bullet('401 response auto-redirects to /login, except for /auth/ routes (prevents login loop)')
pdf.bullet('Default expiry: 7 days (10080 minutes). Change JWT_EXPIRE_MINUTES for shorter sessions.')

pdf.h2('Password Security')
pdf.bullet('Stored as bcrypt hash with random salt (cost factor 12)')
pdf.bullet('Plain text password never stored or logged')
pdf.bullet('bcrypt used directly (not passlib) to avoid Python 3.13 / bcrypt 5.x compatibility issue')

pdf.h2('Subscription Guard')
pdf.body(
    'require_subscription() dependency runs on every protected endpoint. '
    'It checks for a Subscription document with status=active and end_date > now. '
    'Admin users are returned immediately without the subscription check.'
)

pdf.h2('MT5 Comment Format (Security)')
pdf.body(
    'MT5 order comments are limited to 32 characters and must be alphanumeric/hyphen. '
    'The system uses "TG" + last 8 chars of MongoDB ObjectId + "-TP" + level. '
    'Example: "TGf92c7f8c-TP1" (14 chars). This avoids the MT5 "Invalid comment" error '
    'that occurred when using full 24-char ObjectIds.'
)

pdf.h2('Production Security Checklist')
for rec in [
    'Change ADMIN_PASSWORD to a strong password before deploying',
    'Change JWT_SECRET_KEY to a random 64-character hex string',
    'Set JWT_EXPIRE_MINUTES=1440 (1 day) for tighter session control',
    'Use HTTPS: set up nginx reverse proxy with Let\'s Encrypt SSL',
    'Restrict MongoDB Atlas network access to your server IP (not 0.0.0.0/0)',
    'Never commit .env to git -- verify .gitignore includes .env',
    'Delete or rotate the Telegram .session file if the account changes',
    'Set MAGIC_NUMBER to a unique value if running multiple copier instances',
]:
    pdf.bullet(rec)

# =============================================================================
# 22. API REFERENCE
# =============================================================================
pdf.add_page()
pdf.h1('22. Complete API Reference')
pdf.body('Base URL: http://localhost:8000/api  |  All endpoints except /auth/* require Bearer token.')

pdf.h2('Authentication')
pdf.table(
    ['Method', 'Path', 'Auth', 'Description'],
    [
        ('POST', '/auth/register', 'No',  'Create account {name, email, password}'),
        ('POST', '/auth/login',    'No',  'Login {email, password} -> returns JWT token'),
        ('GET',  '/auth/me',       'Yes', 'Current user profile'),
    ],
    [18, 60, 14, 82]
)

pdf.h2('Channels')
pdf.table(
    ['Method', 'Path', 'Auth', 'Description'],
    [
        ('GET',    '/channels/',      'Sub', 'List channels (user-scoped; admin sees all)'),
        ('POST',   '/channels/',      'Sub', 'Create channel'),
        ('PATCH',  '/channels/{id}',  'Sub', 'Update channel settings'),
        ('DELETE', '/channels/{id}',  'Sub', 'Delete channel'),
        ('POST',   '/channels/{id}/toggle', 'Sub', 'Toggle active/paused'),
    ],
    [18, 60, 14, 82]
)

pdf.h2('Signals')
pdf.table(
    ['Method', 'Path', 'Auth', 'Description'],
    [
        ('GET',  '/signals/',            'Sub', 'List signals; params: limit, channel_id, start_date, end_date'),
        ('POST', '/signals/manual',      'Sub', 'Parse + optionally execute manual signal text'),
        ('POST', '/signals/{id}/execute','Sub', 'Execute a pending signal'),
        ('POST', '/signals/{id}/set-sl', 'Sub', 'Set SL from pips value, then execute signal'),
    ],
    [18, 60, 14, 82]
)

pdf.h2('Trades')
pdf.table(
    ['Method', 'Path', 'Auth', 'Description'],
    [
        ('GET',    '/trades/',                'Sub', 'List trades; params: status, channel_id, start_date, end_date'),
        ('GET',    '/trades/stats',           'Sub', 'Aggregate stats: win_rate, total_pnl, floating_pnl, wins, losses'),
        ('POST',   '/trades/{id}/close',      'Sub', 'Close open trade by DB id'),
        ('POST',   '/trades/close-all',       'Sub', 'Close all user open trades'),
        ('DELETE', '/trades/pending/{ticket}','Sub', 'Cancel MT5 pending order by ticket'),
    ],
    [18, 60, 14, 82]
)

pdf.h2('MT5')
pdf.table(
    ['Method', 'Path', 'Auth', 'Description'],
    [
        ('GET',    '/mt5/account',             'Sub', 'Connection status + account info (balance, equity, etc.)'),
        ('POST',   '/mt5/connect',             'Sub', 'Trigger MT5 reconnection'),
        ('GET',    '/mt5/positions',           'Sub', 'Live open positions from MT5'),
        ('GET',    '/mt5/pending-orders',      'Sub', 'Unfilled pending orders from MT5'),
        ('DELETE', '/mt5/pending-orders/{ticket}','Sub', 'Cancel specific pending order'),
    ],
    [18, 65, 14, 77]
)

pdf.h2('Telegram')
pdf.table(
    ['Method', 'Path', 'Auth', 'Description'],
    [
        ('GET', '/telegram/status',  'Sub', 'Connection status + monitored channel count'),
        ('GET', '/telegram/dialogs', 'Sub', 'List all channels/groups account is in'),
    ],
    [18, 55, 14, 87]
)

pdf.h2('Admin (require_admin)')
pdf.table(
    ['Method', 'Path', 'Description'],
    [
        ('GET/POST',   '/admin/packages',            'List or create subscription packages'),
        ('PATCH/DEL',  '/admin/packages/{id}',       'Update or delete a package'),
        ('GET',        '/admin/users',               'All users with subscription status'),
        ('PATCH',      '/admin/users/{id}/toggle',   'Enable/disable user account'),
        ('GET/POST',   '/admin/subscriptions',       'List subscriptions or assign one'),
        ('DELETE',     '/admin/subscriptions/{id}',  'Revoke subscription'),
    ],
    [28, 68, 78]
)

pdf.h2('WebSocket')
pdf.code('''ws://localhost:8000/ws

# Message format:
{"type": "new_signal",        "data": {id, symbol, action, channel, parsed_ok}}
{"type": "signal_executed",   "data": {id, success, trades, broker_symbol}}
{"type": "positions_updated", "data": {open: N}}
{"type": "telegram_connected","data": {connected: true/false}}
{"type": "trailing_sl_applied","data": {ticket, new_sl, tp_level}}
{"type": "signal_needs_sl",   "data": {signal_id, symbol, action}}''')

# =============================================================================
# 23. TROUBLESHOOTING
# =============================================================================
pdf.add_page()
pdf.h1('23. Troubleshooting')

issues = [
    ('Login fails -- "Login failed" or 401 error',
     'Backend may not be running. Ensure uvicorn is started. Run reset_admin.py at least once. '
     'Check .env ADMIN_EMAIL and ADMIN_PASSWORD have no surrounding quotes or extra spaces.'),

    ('MT5 Error Retcode 10016 (Invalid stops)',
     'Broker minimum stop distance exceeded. The system auto-drops invalid SL/TP and logs '
     '"omitting SL/TP" warnings. Set the stop manually in MT5 after the order fills.'),

    ('MT5 Error: Invalid comment argument',
     'Comment too long or contains invalid chars. Current code uses "TG{id[-8:]}-TP{i}" '
     '(14 chars max, alphanumeric + hyphen). Should not occur with current code version.'),

    ('Telegram OTP prompt blocks startup',
     'Expected on first run. Type the OTP sent to your phone in the backend terminal. '
     'Session is saved; future restarts are fully automatic.'),

    ('Channel not found / signals not executing',
     'Check the telegram_id in Settings matches exactly. Use GET /api/telegram/dialogs '
     'to find the correct numeric ID. The app auto-updates IDs when a message arrives '
     'from a username-matched channel.'),

    ('Trades show signal entry price instead of fill price',
     'The DB stores the signal entry price at order creation time. '
     'For accurate fill prices, use the Open tab in Trades page which pulls directly from MT5.'),

    ('beanie TypeError "append_metadata does not exist"',
     'Beanie 2.x is installed but Motor 3.7.1 is not compatible with it. '
     'Fix: pip install "beanie>=1.26.0,<2.0.0"'),

    ('Port 8000 already in use (WinError 10013)',
     'Old backend process is still running. '
     'Run: netstat -ano | findstr :8000  then  taskkill /PID <pid> /F'),

    ('MongoDB connection timeout / AuthenticationFailed',
     'Check MONGODB_URL in .env. Encode @ in password as %40. '
     'Verify MongoDB Atlas network access allows your current IP.'),

    ('Frontend shows blank / Cannot GET /',
     'Run npm install in frontend/. Ensure backend is running before opening protected routes. '
     'Check browser console for 401 errors indicating auth issues.'),

    ('Trailing SL not moving',
     'Check: (1) Channel has trailing_sl=True in Settings. '
     '(2) Signal had TP levels parsed. '
     '(3) A TP-level trade actually closed IN PROFIT (loss closures do not trigger trailing SL).'),

    ('Signal parsed_ok=False, no trade executed',
     'Open the Signals page and look at the signal card notes field for parser debug output. '
     'Common causes: no symbol found, no BUY/SELL keyword, signal is a "TP HIT" update message.'),
]

for problem, solution in issues:
    y = pdf.get_y()
    pdf.set_fill_color(255, 252, 240)
    pdf.set_font('Helvetica', 'B', 9.5)
    pdf.set_text_color(*WARN)
    pdf.set_x(pdf.l_margin)
    pdf.cell(3, 6, '')
    pdf.multi_cell(pdf.epw, 6, f'Problem: {problem}')
    pdf.set_font('Helvetica', '', 9.5)
    pdf.set_text_color(*TEXT)
    pdf.set_x(pdf.l_margin + 4)
    pdf.multi_cell(pdf.epw - 4, 5.5, f'Solution: {solution}')
    pdf.set_draw_color(*WARN)
    pdf.set_line_width(2)
    pdf.line(pdf.l_margin, y, pdf.l_margin, pdf.get_y())
    pdf.set_line_width(0.2)
    pdf.ln(3)

# =============================================================================
# BACK COVER
# =============================================================================
pdf.add_page()
pdf.set_fill_color(*BRAND)
pdf.rect(0, 80, 210, 137, 'F')
pdf.set_fill_color(*DARK)
pdf.rect(0, 80, 210, 12, 'F')

pdf.set_y(110)
pdf.set_font('Helvetica', 'B', 20)
pdf.set_text_color(*WHITE)
pdf.cell(210, 12, 'TG -> MT5 Signal Copier', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font('Helvetica', '', 11)
pdf.set_y(130)
pdf.cell(210, 8, 'Complete Technical Documentation', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font('Helvetica', '', 9)
pdf.set_text_color(200, 200, 255)
pdf.set_y(150)
pdf.cell(210, 7, 'FastAPI  +  React  +  MongoDB  +  MetaTrader 5  +  Telegram', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_y(168)
pdf.cell(210, 7, f'Version 2.0  |  {datetime.now().strftime("%B %Y")}', align='C')

# =============================================================================
out = 'TG_MT5_Copier_Documentation.pdf'
pdf.output(out)
print(f'PDF generated: {out}  ({len(open(out,"rb").read())//1024} KB)')
