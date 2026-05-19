"""
Generate TG->MT5 Copier project documentation as a PDF.
Run from the project root: python generate_docs.py
Output: TG_MT5_Copier_Documentation.pdf
"""
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from datetime import datetime

# --- Color palette ------------------------------------------------------------
DARK      = (18,  18,  25)
BRAND     = (99,  102, 241)   # indigo-500
ACCENT    = (16,  185, 129)   # emerald-500
WARN      = (245, 158,  11)   # amber-500
LIGHT_BG  = (245, 246, 250)
BORDER    = (220, 220, 230)
WHITE     = (255, 255, 255)
GRAY      = (100, 100, 120)
TEXT      = (30,  30,  50)


class DocPDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)
        self.set_margins(18, 18, 18)

    # -- Page header & footer --------------------------------------------------
    def header(self):
        if self.page_no() == 1:
            return
        self.set_fill_color(*BRAND)
        self.rect(0, 0, 210, 10, 'F')
        self.set_font('Helvetica', 'B', 8)
        self.set_text_color(*WHITE)
        self.set_xy(0, 1)
        self.cell(210, 8, 'TG->MT5 Signal Copier  |  Technical Documentation', align='C')
        self.set_text_color(*TEXT)
        self.ln(6)

    def footer(self):
        self.set_y(-14)
        self.set_font('Helvetica', '', 8)
        self.set_text_color(*GRAY)
        self.cell(0, 8, f'Page {self.page_no()}  |  Generated {datetime.now().strftime("%Y-%m-%d")}', align='C')

    # -- Helpers ---------------------------------------------------------------
    def h1(self, txt):
        self.ln(4)
        self.set_fill_color(*BRAND)
        self.rect(self.get_x(), self.get_y(), 174, 10, 'F')
        self.set_font('Helvetica', 'B', 14)
        self.set_text_color(*WHITE)
        self.cell(174, 10, f'  {txt}', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*TEXT)
        self.ln(3)

    def h2(self, txt):
        self.ln(3)
        self.set_font('Helvetica', 'B', 12)
        self.set_text_color(*BRAND)
        self.set_fill_color(*LIGHT_BG)
        self.cell(174, 8, f'  {txt}', fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*BRAND)
        self.set_line_width(0.5)
        self.line(18, self.get_y(), 192, self.get_y())
        self.set_text_color(*TEXT)
        self.ln(2)

    def h3(self, txt):
        self.ln(2)
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(*ACCENT)
        self.cell(174, 6, txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*TEXT)

    def body(self, txt):
        self.set_font('Helvetica', '', 10)
        self.set_text_color(*TEXT)
        self.multi_cell(174, 5.5, txt)
        self.ln(1)

    def bullet(self, txt, indent=6):
        self.set_font('Helvetica', '', 10)
        self.set_text_color(*TEXT)
        x = self.get_x()
        self.set_x(x + indent)
        self.set_fill_color(*BRAND)
        self.circle(self.get_x() - 1, self.get_y() + 3.5, 1.2, 'F')
        self.set_x(x + indent + 4)
        self.multi_cell(174 - indent - 4, 5.5, txt)
        self.set_x(x)

    def code(self, txt):
        self.set_font('Courier', '', 9)
        self.set_fill_color(240, 240, 248)
        self.set_text_color(60, 60, 120)
        self.set_draw_color(*BORDER)
        self.set_line_width(0.3)
        lines = txt.strip().split('\n')
        self.rect(self.get_x(), self.get_y(), 174, len(lines) * 5.5 + 4, 'FD')
        self.set_xy(self.get_x() + 3, self.get_y() + 2)
        for line in lines:
            self.cell(170, 5.5, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_x(21)
        self.set_text_color(*TEXT)
        self.ln(2)

    def info_box(self, title, txt, color=ACCENT):
        self.ln(2)
        self.set_fill_color(*color)
        self.rect(18, self.get_y(), 174, 7, 'F')
        self.set_font('Helvetica', 'B', 9)
        self.set_text_color(*WHITE)
        self.cell(174, 7, f'  {title}', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_fill_color(*LIGHT_BG)
        self.set_font('Helvetica', '', 10)
        self.set_text_color(*TEXT)
        start_y = self.get_y()
        self.set_x(21)
        self.multi_cell(168, 5.5, txt)
        end_y = self.get_y()
        self.rect(18, start_y, 174, end_y - start_y + 2, 'F')
        self.set_xy(21, start_y)
        self.multi_cell(168, 5.5, txt)
        self.ln(3)

    def table_row(self, cols, widths, header=False):
        self.set_font('Helvetica', 'B' if header else '', 9)
        if header:
            self.set_fill_color(*BRAND)
            self.set_text_color(*WHITE)
        else:
            self.set_fill_color(*LIGHT_BG if self.get_y() % 2 < 1 else WHITE)
            self.set_text_color(*TEXT)
        fill = True
        for col, w in zip(cols, widths):
            self.cell(w, 7, f' {col}', border=1, fill=fill)
        self.ln()
        self.set_text_color(*TEXT)

    def kv(self, key, val):
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(*BRAND)
        self.cell(45, 6, key + ':')
        self.set_font('Helvetica', '', 10)
        self.set_text_color(*TEXT)
        self.multi_cell(129, 6, val)


# --- Build document -----------------------------------------------------------
pdf = DocPDF()

# ==============================================================================
# COVER PAGE
# ==============================================================================
pdf.add_page()
pdf.set_fill_color(*BRAND)
pdf.rect(0, 0, 210, 80, 'F')

pdf.set_font('Helvetica', 'B', 28)
pdf.set_text_color(*WHITE)
pdf.set_y(22)
pdf.cell(210, 14, 'TG -> MT5 Signal Copier', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.set_font('Helvetica', '', 14)
pdf.set_y(40)
pdf.cell(210, 10, 'Complete Project Documentation', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.set_font('Helvetica', '', 11)
pdf.set_y(55)
pdf.cell(210, 8, 'Automated Forex Signal Trading System', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)

pdf.set_fill_color(*DARK)
pdf.rect(0, 80, 210, 20, 'F')
pdf.set_font('Helvetica', '', 10)
pdf.set_text_color(180, 180, 200)
pdf.set_y(85)
pdf.cell(210, 10, f'Version 2.0  |  Generated {datetime.now().strftime("%B %d, %Y")}', align='C')

pdf.set_text_color(*TEXT)
pdf.set_y(115)

pdf.set_font('Helvetica', 'B', 13)
pdf.set_text_color(*BRAND)
pdf.cell(210, 8, 'At a Glance', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.ln(4)

glance = [
    ('[TG]', 'Telegram Monitoring', 'Listens to configured Telegram groups/channels in real-time'),
    ('[AI]', 'Smart Signal Parsing', 'Extracts Symbol, Action, Entry, SL, TP1-TP5 with custom keywords'),
    ('[MT5]', 'MT5 Trade Execution', 'Executes BUY/SELL market or pending orders automatically'),
    ('[TSL]', 'Trailing Stop Loss', 'Moves SL to breakeven and locks profit as each TP is hit'),
    ('[SaaS]', 'SaaS Multi-User', 'Admin creates packages, users subscribe, full access control'),
    ('[DASH]', 'Live Dashboard', 'Real-time P&L, open positions, signal history, date filters'),
]
pdf.set_font('Helvetica', '', 10)
pdf.set_text_color(*TEXT)
for icon, title, desc in glance:
    x = pdf.get_x()
    y = pdf.get_y()
    pdf.set_fill_color(*LIGHT_BG)
    pdf.rect(18, y, 174, 14, 'FD')
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*BRAND)
    pdf.set_xy(23, y + 2)
    pdf.cell(60, 5, f'{icon}  {title}')
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(*GRAY)
    pdf.set_xy(90, y + 2)
    pdf.multi_cell(100, 5, desc)
    pdf.set_y(y + 15)
pdf.set_text_color(*TEXT)

# ==============================================================================
# TABLE OF CONTENTS
# ==============================================================================
pdf.add_page()
pdf.h1('Table of Contents')
toc = [
    ('1', 'Project Overview', '3'),
    ('2', 'System Architecture', '3'),
    ('3', 'Technology Stack', '4'),
    ('4', 'Installation & Setup', '4'),
    ('5', 'Running the Application', '5'),
    ('6', 'User Accounts & SaaS Subscription', '6'),
    ('7', 'Admin Panel', '7'),
    ('8', 'Dashboard', '8'),
    ('9', 'Signal Parsing & Format', '9'),
    ('10', 'Telegram Channel Configuration', '10'),
    ('11', 'Trade Execution Logic', '12'),
    ('12', 'Trailing Stop Loss', '13'),
    ('13', 'Trades Page', '14'),
    ('14', 'MT5 Connection & Account', '15'),
    ('15', 'WebSocket Real-Time Updates', '15'),
    ('16', 'Security & Authentication', '16'),
    ('17', 'Troubleshooting', '16'),
]
pdf.ln(4)
for num, title, page in toc:
    pdf.set_font('Helvetica', '', 11)
    pdf.set_text_color(*TEXT)
    pdf.cell(10, 8, num + '.')
    pdf.cell(140, 8, title)
    pdf.set_text_color(*GRAY)
    pdf.cell(24, 8, page, align='R')
    pdf.set_draw_color(*BORDER)
    pdf.set_line_width(0.2)
    pdf.line(18, pdf.get_y() + 7.8, 192, pdf.get_y() + 7.8)
    pdf.ln(8)
    pdf.set_text_color(*TEXT)

# ==============================================================================
# 1. PROJECT OVERVIEW
# ==============================================================================
pdf.add_page()
pdf.h1('1. Project Overview')
pdf.body(
    'TG->MT5 Signal Copier is a full-stack SaaS trading automation platform that monitors '
    'Telegram channels for trading signals, parses them automatically, and executes the '
    'corresponding trades on MetaTrader 5 -- all in real time.\n\n'
    'The system supports multiple Telegram channels (each treated as a separate signal source), '
    'smart trailing stop loss, pending orders when the entry price differs from market price, '
    'and a complete multi-user subscription model where an admin controls access.'
)

pdf.h2('Core Workflow')
steps = [
    'Telegram message arrives in a monitored group/channel',
    'Signal parser extracts Symbol, Action (BUY/SELL), Entry Price, SL, TP1-TP5',
    'If channel has custom keywords, they override the default parser',
    'If entry price differs from current market price -> pending order placed at entry price',
    'If entry price matches market price -> market order executed immediately',
    'Lot size split equally across all TP levels (e.g. 5 TPs = 0.002 each for 0.01 lots)',
    'Every 10 seconds: sync open positions with MT5, update P&L, detect closed trades',
    'When a TP trade closes with profit -> trailing SL moves on remaining open trades',
    'All data (signals, trades, channels) stored in MongoDB Atlas cloud database',
]
for i, step in enumerate(steps, 1):
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*BRAND)
    pdf.cell(10, 6, str(i) + '.')
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(*TEXT)
    pdf.multi_cell(164, 6, step)
    pdf.set_x(18)

# ==============================================================================
# 2. SYSTEM ARCHITECTURE
# ==============================================================================
pdf.h1('2. System Architecture')
pdf.body('The system has three layers: a React frontend, a FastAPI backend, and MongoDB Atlas cloud database.')
pdf.ln(2)

layers = [
    ('Frontend (React + Vite)', 'Runs on port 5173. Provides the dashboard UI. Communicates with the backend over HTTP (REST API) and WebSocket for live updates.'),
    ('Backend (FastAPI + Python)', 'Runs on port 8000. Handles API requests, Telegram monitoring, signal parsing, MT5 order execution, position sync, and trailing SL logic.'),
    ('Database (MongoDB Atlas)', 'Cloud-hosted MongoDB. Stores users, packages, subscriptions, channels, signals, and trades. Accessed via Beanie ODM (async).'),
    ('MetaTrader 5', 'Desktop trading platform on the same Windows machine. The Python MetaTrader5 package connects via COM. Executes orders directly.'),
    ('Telegram (Telethon)', 'Connects to Telegram as a user account (not a bot). Listens to specified groups/channels and fires callbacks on new messages.'),
]
for title, desc in layers:
    pdf.set_fill_color(*BRAND)
    pdf.rect(18, pdf.get_y(), 4, 12, 'F')
    pdf.set_xy(25, pdf.get_y() + 1)
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*BRAND)
    pdf.cell(60, 5, title)
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(*TEXT)
    x = pdf.get_x()
    pdf.multi_cell(100, 5, desc)
    pdf.ln(3)

# ==============================================================================
# 3. TECHNOLOGY STACK
# ==============================================================================
pdf.h1('3. Technology Stack')
pdf.ln(2)
pdf.set_font('Helvetica', 'B', 9)
pdf.table_row(['Component', 'Technology', 'Version', 'Purpose'], [45, 45, 25, 59], header=True)
stack = [
    ('Backend Framework', 'FastAPI', '0.115+', 'Async REST API + WebSocket server'),
    ('ASGI Server', 'Uvicorn', '0.30+', 'Production-grade async server'),
    ('Database ORM', 'Beanie + Motor', '1.30 / 3.7', 'Async MongoDB ODM'),
    ('Database', 'MongoDB Atlas', 'Cloud', 'Document storage (free tier)'),
    ('Telegram Client', 'Telethon', '1.36+', 'User-mode Telegram API'),
    ('MT5 Interface', 'MetaTrader5', '5.0+', 'Windows COM interface to MT5'),
    ('Authentication', 'python-jose', '3.3+', 'JWT token generation & validation'),
    ('Password Hashing', 'bcrypt', '5.0+', 'Secure password storage'),
    ('Signal Parsing', 'regex', '2024+', 'Robust Unicode-aware regex'),
    ('Frontend', 'React + Vite', '18 / 5', 'Single-page application'),
    ('UI Components', 'Tailwind CSS', '3.4+', 'Utility-first CSS framework'),
    ('Data Fetching', 'TanStack Query', '5.0+', 'Server-state management + cache'),
    ('HTTP Client', 'Axios', '1.7+', 'API requests with JWT interceptor'),
    ('Icons', 'Lucide React', '0.395+', 'Consistent icon set'),
]
for row in stack:
    pdf.table_row(row, [45, 45, 25, 59])
pdf.set_text_color(*TEXT)

# ==============================================================================
# 4. INSTALLATION & SETUP
# ==============================================================================
pdf.add_page()
pdf.h1('4. Installation & Setup')

pdf.h2('Prerequisites')
for req in ['Windows 10/11 (MetaTrader5 Python package requires Windows)',
            'Python 3.11 or 3.12 (recommended -- 3.13 has some package compatibility issues)',
            'Node.js 18+ and npm',
            'MetaTrader 5 desktop app installed and logged into your broker account',
            'MongoDB Atlas account (free tier is sufficient)',
            'Telegram account with API credentials from my.telegram.org']:
    pdf.bullet(req)

pdf.h2('Backend Setup')
pdf.code('''# 1. Navigate to backend folder
cd e:\\Prasad\\TeligramCopyear\\backend

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
.\\venv\\Scripts\\activate

# 4. Install dependencies
pip install --prefer-binary -r requirements.txt''')

pdf.h2('Environment Configuration (.env file)')
pdf.body('Create or edit backend/.env with your actual credentials:')
pdf.code('''# === TELEGRAM API ===
TELEGRAM_API_ID=your_api_id_from_my.telegram.org
TELEGRAM_API_HASH=your_api_hash
TELEGRAM_PHONE=+919999999999

# === MT5 SETTINGS ===
MT5_LOGIN=your_account_number
MT5_PASSWORD=your_mt5_password
MT5_SERVER=your_broker_server_name

# === MONGODB ===
# Encode @ in password as %40
MONGODB_URL=mongodb+srv://user:pass%40word@cluster.mongodb.net/
MONGODB_DB_NAME=tg_mt5_copier

# === AUTH ===
JWT_SECRET_KEY=your_random_64_char_secret_key
JWT_EXPIRE_MINUTES=10080
ADMIN_EMAIL=admin@yourdomain.com
ADMIN_PASSWORD=your_secure_admin_password

# === APP SETTINGS ===
HOST=0.0.0.0
PORT=8000
DEFAULT_LOT_SIZE=0.01
MAGIC_NUMBER=20240101''')

pdf.h2('Frontend Setup')
pdf.code('''# Navigate to frontend folder
cd e:\\Prasad\\TeligramCopyear\\frontend

# Install Node dependencies
npm install''')

pdf.h2('MongoDB Atlas Setup')
for step in [
    'Go to cloud.mongodb.com and create a free account',
    'Create a new cluster (free M0 tier)',
    'Create a database user with read/write permissions',
    'Go to Network Access -> Add IP Address -> Allow access from anywhere (0.0.0.0/0)',
    'Copy the connection string and paste in .env MONGODB_URL (encode @ in password as %40)',
]:
    pdf.bullet(step)

# ==============================================================================
# 5. RUNNING THE APPLICATION
# ==============================================================================
pdf.add_page()
pdf.h1('5. Running the Application')

pdf.h2('First-Time Admin Setup')
pdf.body('Before starting the server for the first time, create the admin user:')
pdf.code('''cd e:\\Prasad\\TeligramCopyear\\backend
.\\venv\\Scripts\\python.exe reset_admin.py''')
pdf.body('This creates the admin account using ADMIN_EMAIL and ADMIN_PASSWORD from .env.')

pdf.h2('Starting the Backend')
pdf.code('''.\\venv\\Scripts\\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload''')
pdf.body('Expected startup output:')
pdf.code('''INFO  main - Starting up...
INFO  main - Admin user already exists
INFO  mt5_service - MT5 connected: 101403472 @ XMGlobal-MT5 5
INFO  main - Connecting to Telegram (enter OTP in terminal if prompted)...
INFO  telethon - Connection complete!
INFO  main - Monitoring: [channel_ids...]
INFO  Application startup complete.''')

pdf.info_box('First Run -- Telegram OTP',
    'The first time Telegram connects, it will prompt for a One-Time Password (OTP) '
    'sent to your phone. Enter it in the terminal. After that, a session file is saved '
    'and future starts are automatic.', color=WARN)

pdf.h2('Starting the Frontend')
pdf.code('''cd e:\\Prasad\\TeligramCopyear\\frontend
npm run dev''')
pdf.body('Open http://localhost:5173 in your browser.')

pdf.h2('Stopping the Application')
pdf.body('Press Ctrl+C in each terminal window to stop the backend and frontend servers.')

pdf.h2('Auto-Restart on Boot (Optional)')
pdf.body(
    'To run the backend automatically on Windows startup, create a batch file or use '
    'NSSM (Non-Sucking Service Manager) to register it as a Windows service.'
)

# ==============================================================================
# 6. USER ACCOUNTS & SAAS SUBSCRIPTION
# ==============================================================================
pdf.add_page()
pdf.h1('6. User Accounts & SaaS Subscription')

pdf.h2('Registration Flow')
for step in [
    'User visits the app and clicks "Register"',
    'Fills in Name, Email, Password and submits',
    'Account is created but has NO active subscription',
    'User cannot access any features until admin activates a subscription',
    'Admin goes to Admin Panel -> Subscriptions -> assigns a package to the user',
    'User can now log in and use the full application',
]:
    pdf.bullet(step)

pdf.h2('Login')
pdf.body(
    'Navigate to the login page and enter your email and password. '
    'On success, a JWT token is stored in the browser and used for all API calls. '
    'The session lasts 7 days (configurable via JWT_EXPIRE_MINUTES in .env).'
)

pdf.h2('Admin Account')
pdf.body(
    'The admin account is created automatically from the ADMIN_EMAIL and ADMIN_PASSWORD '
    'values in .env when the backend starts for the first time (or via reset_admin.py). '
    'The admin bypasses subscription checks and has access to all features including the Admin Panel.'
)

pdf.h2('Subscription Model')
pdf.body(
    'The SaaS subscription system works as follows:\n'
    '1. Admin creates Packages (e.g. "Monthly - 30 days - $29")\n'
    '2. Users register and are inactive until subscribed\n'
    '3. Admin assigns a package to a user -- this creates a subscription with start/end dates\n'
    '4. The system checks for an active subscription on every API call\n'
    '5. When the subscription expires, access is blocked until renewed\n'
    '6. Admin can revoke a subscription at any time'
)

pdf.h2('JWT Authentication')
pdf.body(
    'All API endpoints (except /api/auth/login and /api/auth/register) require a valid '
    'Bearer token in the Authorization header. The React frontend automatically includes '
    'the token via an Axios interceptor. If the token expires or is invalid, the user is '
    'automatically redirected to the login page.'
)

# ==============================================================================
# 7. ADMIN PANEL
# ==============================================================================
pdf.add_page()
pdf.h1('7. Admin Panel')
pdf.body('Accessible only to admin users via the "Admin" link in the sidebar.')

pdf.h2('Packages Tab')
pdf.body('Create and manage subscription packages.')
pdf.table_row(['Field', 'Description', 'Example'], [40, 90, 44], header=True)
for row in [
    ('Name', 'Package display name', 'Monthly Pro'),
    ('Description', 'Optional description shown to admin', '30-day full access'),
    ('Duration (days)', 'Number of days the subscription is active', '30'),
    ('Price ($)', 'For record-keeping (not payment processing)', '29.00'),
    ('Active', 'Toggle to show/hide from assignment list', 'Yes/No'),
]:
    pdf.table_row(row, [40, 90, 44])
pdf.set_text_color(*TEXT)

pdf.h2('Users Tab')
pdf.body(
    'View all registered users with their subscription status. '
    'Admin can enable/disable user accounts. Admin accounts cannot be disabled.'
)
pdf.bullet('Green toggle = user account is active')
pdf.bullet('Red toggle = user account is disabled (cannot log in)')
pdf.bullet('Subscription status shows if user has an active subscription and its expiry date')

pdf.h2('Subscriptions Tab')
pdf.body('Assign packages to users and manage existing subscriptions.')
pdf.bullet('Select a user from the dropdown')
pdf.bullet('Select a package from the dropdown')
pdf.bullet('Click "Assign Subscription" -- this cancels any existing active subscription first')
pdf.bullet('The subscription starts immediately and ends after the package duration')
pdf.bullet('Click the X button next to a subscription to revoke it immediately')

# ==============================================================================
# 8. DASHBOARD
# ==============================================================================
pdf.h1('8. Dashboard')
pdf.body(
    'The dashboard provides a real-time overview of your trading activity. '
    'All data auto-refreshes every 10-15 seconds.'
)

pdf.h2('Statistics Cards')
pdf.table_row(['Card', 'Data Source', 'Description'], [40, 55, 79], header=True)
for row in [
    ('Balance', 'MT5 live', 'Current account balance and equity'),
    ('Realized P&L', 'MongoDB', 'Sum of profit from all closed trades'),
    ('Win Rate', 'MongoDB', 'Wins / (Wins + Losses) percentage'),
    ('Open Trades', 'MongoDB + MT5', 'Count of open trades and live positions'),
]:
    pdf.table_row(row, [40, 55, 79])
pdf.set_text_color(*TEXT)

pdf.h2('Date Range Filter')
pdf.body(
    'Filter the Recent Signals section by date range. '
    'Select a start date and/or end date using the date pickers. '
    'Click "Clear" to remove the filter.'
)

pdf.h2('Channel Filter Tabs')
pdf.body(
    'If you have more than one Telegram channel configured, filter tabs appear '
    'above the signals section. Click any channel to see only signals from that channel, '
    'or "All Channels" to see everything.'
)

pdf.h2('Live MT5 Positions')
pdf.body(
    'Shows all currently open positions directly from MT5 in real time. '
    'Displays ticket number, symbol, type (BUY/SELL), volume, and live P&L.'
)

pdf.h2('Recent Signals')
pdf.body(
    'Shows the 10 most recent signals received (with optional channel/date filter). '
    'Each signal card shows the parsed symbol, action, entry/SL/TP levels, '
    'parse status (OK or FAILED), and current execution status.'
)

# ==============================================================================
# 9. SIGNAL PARSING & FORMAT
# ==============================================================================
pdf.add_page()
pdf.h1('9. Signal Parsing & Format')

pdf.h2('Supported Signal Format')
pdf.body('The parser understands a wide variety of message formats. Example:')
pdf.code('''GOLD SELL NOW 4506
TP1 4502
TP2 4498
TP3 4494
TP4 4490
TP5 4486
SL 4520''')

pdf.body('Or more compact formats:')
pdf.code('''XAUUSD BUY @ 1920.50
Target 1: 1925
Target 2: 1930
Stop Loss: 1915''')

pdf.h2('Parsed Fields')
pdf.table_row(['Field', 'How Detected', 'Example'], [30, 100, 44], header=True)
for row in [
    ('Symbol', 'Looks for known pairs: GOLD, XAUUSD, EURUSD, GBPUSD, etc.', 'GOLD'),
    ('Action', 'Keywords: BUY, SELL, BUY NOW, SELL NOW', 'SELL'),
    ('Entry Price', 'Number after BUY/SELL or "@ price" or "entry:" pattern', '4506'),
    ('SL', 'Keywords: SL, Stop Loss, Stop: followed by a number', '4520'),
    ('TP1-TP5', 'Keywords: TP1..TP5, Target 1..5, Take Profit followed by number', '4502..4486'),
]:
    pdf.table_row(row, [30, 100, 44])
pdf.set_text_color(*TEXT)

pdf.h2('Messages That Are Ignored')
pdf.body('The parser automatically skips:')
for skip in [
    'Reply messages (messages replying to another message)',
    '"TP HIT" announcements (e.g. "TP1 HIT +80 PIPS PROFIT")',
    '"SL HIT" notifications',
    'Messages with only text/emojis and no numeric price data',
    'Messages that cannot be parsed (stored in DB with parsed_ok=False, not executed)',
]:
    pdf.bullet(skip)

pdf.h2('Symbol Override Mapping')
pdf.body(
    'Different brokers use different symbol names. For example, XM broker uses "GOLD" '
    'instead of "XAUUSD". Configure symbol overrides per channel in Settings:\n'
    'Format: SOURCE=DESTINATION,SOURCE2=DESTINATION2\n'
    'Example: XAUUSD=GOLD,XAGUSD=SILVER'
)

pdf.h2('Manual Signal Testing')
pdf.body(
    'Go to Signals page -> "Test Signal Parser" section. '
    'Paste any raw signal text to test parsing without executing on MT5, '
    'or check "Auto-execute trade on MT5" to actually trade it.'
)

# ==============================================================================
# 10. TELEGRAM CHANNEL CONFIGURATION
# ==============================================================================
pdf.add_page()
pdf.h1('10. Telegram Channel Configuration')
pdf.body('Go to Settings page to add and configure Telegram channels.')

pdf.h2('Adding a Channel')
for step in [
    'Click the "+" button in the Settings page',
    'Paste the channel t.me link OR username (e.g. @GoldSignals or t.me/GoldSignals)',
    'The username is auto-extracted from t.me links',
    'Configure lot size, risk settings, and any custom keywords',
    'Click "Add Channel" to save',
    'The channel starts being monitored immediately',
]:
    pdf.bullet(step)

pdf.h2('Channel Settings Reference')
pdf.table_row(['Setting', 'Default', 'Description'], [50, 25, 99], header=True)
settings_ref = [
    ('Channel Name', 'Auto', 'Display name for this channel in the UI'),
    ('Telegram ID / Username', 'Required', 'Channel username or numeric ID from Telegram'),
    ('Lot Size', '0.01', 'Total lot size per signal (split across TP levels)'),
    ('Risk Percent', '1.0', 'Risk % of balance (reserved for future use)'),
    ('Use TP1 Only', 'Off', 'If enabled, only the first TP level is traded'),
    ('Max Trades', '5', 'Maximum concurrent trades from this channel'),
    ('Trailing SL', 'Off', 'Enable smart trailing stop loss (see Section 12)'),
    ('Symbol Overrides', 'None', 'Map signal symbols to broker symbols (XAUUSD=GOLD)'),
    ('Allowed Symbols', 'All', 'Comma-separated whitelist of symbols (blank = all)'),
    ('Active Toggle', 'On', 'Pause/resume signal processing for this channel'),
]
for row in settings_ref:
    pdf.table_row(row, [50, 25, 99])
pdf.set_text_color(*TEXT)

pdf.h2('Custom Signal Keywords')
pdf.body(
    'If your signal provider uses non-standard keywords, configure custom patterns '
    'in the "Signal Keywords" section of the channel modal:\n'
)
pdf.table_row(['Keyword Field', 'Default Pattern', 'Example Custom Value'], [45, 65, 64], header=True)
keywords = [
    ('Entry Keyword', 'BUY/SELL followed by number', 'ENTRY'),
    ('TP1 Keyword', 'TP1, Target1, Take Profit 1', 'TARGET 1'),
    ('TP2 Keyword', 'TP2, Target2', 'TARGET 2'),
    ('TP3 Keyword', 'TP3, Target3', 'T3'),
    ('TP4 Keyword', 'TP4, Target4', 'T4'),
    ('TP5 Keyword', 'TP5, Target5', 'T5'),
    ('SL Keyword', 'SL, Stop Loss, Stop:', 'STOPLOSS'),
]
for row in keywords:
    pdf.table_row(row, [45, 65, 64])
pdf.set_text_color(*TEXT)

pdf.info_box('How Custom Keywords Work',
    'When a custom keyword is set (e.g. TP1 = "TARGET 1"), the parser looks for the '
    'pattern "TARGET 1: <number>" in the message. Leave blank to use the default '
    'built-in patterns. Custom keywords are case-insensitive.', color=BRAND)

pdf.h2('Finding Your Channel\'s Telegram ID')
pdf.body('Three ways to get the channel/group ID:')
pdf.bullet('Forward a message from the channel to @userinfobot on Telegram')
pdf.bullet('Use the Telegram dialogs endpoint: GET /api/telegram/dialogs -- lists all your groups')
pdf.bullet('The app auto-detects and updates numeric IDs when a message arrives from a username-matched channel')

# ==============================================================================
# 11. TRADE EXECUTION LOGIC
# ==============================================================================
pdf.add_page()
pdf.h1('11. Trade Execution Logic')

pdf.h2('Market Order vs Pending Order')
pdf.body(
    'The system automatically decides between a market order and a pending order '
    'based on the signal entry price vs current market price:'
)
pdf.table_row(['Condition', 'Order Type', 'Behavior'], [65, 45, 64], header=True)
for row in [
    ('No entry price in signal', 'Market Order', 'Executes at current bid/ask immediately'),
    ('Entry price within 5 pips of market', 'Market Order', 'Executes at current price'),
    ('SELL: entry > current bid', 'SELL LIMIT', 'Waits for price to rise to entry, then sells'),
    ('SELL: entry < current bid', 'SELL STOP', 'Sells when price drops to entry (breakout)'),
    ('BUY: entry < current ask', 'BUY LIMIT', 'Waits for price to drop to entry, then buys'),
    ('BUY: entry > current ask', 'BUY STOP', 'Buys when price rises to entry (breakout)'),
]:
    pdf.table_row(row, [65, 45, 64])
pdf.set_text_color(*TEXT)

pdf.h2('Multi-TP Lot Splitting')
pdf.body(
    'When a signal has multiple TP levels, the lot size is split equally:\n'
    'Example: Lot size = 0.10, Signal has TP1, TP2, TP3\n'
    '-> 3 trades opened: 0.033 lots each, targeting TP1, TP2, TP3 respectively\n\n'
    'If "Use TP1 Only" is enabled, only one trade is opened with the full lot size at TP1.'
)

pdf.h2('SL Adjustment on Market Orders')
pdf.body(
    'When a market order fills at a different price than the signal entry price '
    '(e.g. signal says BUY 1920 but market fills at 1921.50), '
    'the SL is automatically adjusted to preserve the same pip distance:\n'
    'Signal: BUY 1920, SL 1910 -> 100 pip distance\n'
    'Fill price: 1921.50 -> Adjusted SL: 1911.50 (still 100 pips away)'
)

pdf.h2('Invalid Stop Prevention (Retcode 10016)')
pdf.body(
    'Each broker has a minimum stop distance from the current price. '
    'If SL or TP would violate this, the system drops the invalid stop to prevent '
    'the "Invalid stops" error from MT5. The order is placed without SL/TP in that case, '
    'and you can set it manually in MT5 afterward.'
)

pdf.h2('Position Sync (Every 10 Seconds)')
pdf.body('A background task runs every 10 seconds and:')
for item in [
    'Fetches all open trades from MongoDB with mt5_ticket set',
    'Fetches live positions from MT5',
    'Updates floating P&L for all open trades',
    'Marks trades as "closed" if they no longer appear in MT5 positions',
    'Gets final realized profit from MT5 deal history for closed trades',
    'Triggers trailing SL logic for any TP-level trades that closed in profit',
    'Broadcasts a WebSocket update to the frontend',
]:
    pdf.bullet(item)

# ==============================================================================
# 12. TRAILING STOP LOSS
# ==============================================================================
pdf.add_page()
pdf.h1('12. Trailing Stop Loss (Smart)')

pdf.h2('How to Enable')
pdf.bullet('Go to Settings page')
pdf.bullet('Click Edit on the channel')
pdf.bullet('Toggle "Trailing SL" to ON')
pdf.bullet('Save the channel')

pdf.h2('How It Works')
pdf.body(
    'The trailing SL is signal-based (not pip-based). It moves the SL on remaining '
    'open trades each time a TP-level trade from the same signal closes in profit:'
)
pdf.table_row(['Event', 'New SL for Remaining Trades', 'Effect'], [40, 55, 79], header=True)
for row in [
    ('TP1 trade closes in profit', 'Entry Price', 'Breakeven -- cannot lose money now'),
    ('TP2 trade closes in profit', 'TP1 Price', 'Locks in TP1 profit minimum'),
    ('TP3 trade closes in profit', 'TP2 Price', 'Locks in TP2 profit minimum'),
    ('TP4 trade closes in profit', 'TP3 Price', 'Locks in TP3 profit minimum'),
    ('TP5 (last trade)', 'N/A', 'No remaining trades to modify'),
]:
    pdf.table_row(row, [40, 55, 79])
pdf.set_text_color(*TEXT)

pdf.h2('Example with GOLD SELL Signal')
pdf.code('''Signal: GOLD SELL NOW 4506
TP1=4502  TP2=4498  TP3=4494  TP4=4490  TP5=4486
SL=4520

5 trades opened: sell 0.002 lots each at TP1, TP2, TP3, TP4, TP5

--- When TP1 (4502) is hit ---
TP1 trade closes with profit (+$0.80)
Remaining trades (TP2, TP3, TP4, TP5):  SL: 4520 -> 4506 (entry)
Result: Cannot lose on remaining trades

--- When TP2 (4498) is hit ---
TP2 trade closes with profit (+$1.60)
Remaining trades (TP3, TP4, TP5):  SL: 4506 -> 4502 (TP1)
Result: Minimum +$0.80 profit locked per remaining trade

--- When TP3 (4494) is hit ---
TP3 trade closes with profit (+$2.40)
Remaining trades (TP4, TP5):  SL: 4502 -> 4498 (TP2)
Result: Minimum +$1.60 profit locked per remaining trade''')

pdf.info_box('Important',
    'Trailing SL is per-channel. Only trades from signals received on channels with '
    '"Trailing SL" enabled will have their SL moved automatically. '
    'Multiple trades from different signals are tracked independently.', color=ACCENT)

# ==============================================================================
# 13. TRADES PAGE
# ==============================================================================
pdf.add_page()
pdf.h1('13. Trades Page')

pdf.h2('Data Sources')
pdf.body(
    'The Trades page uses two data sources to ensure accuracy:'
)
pdf.bullet('Open tab: Live data from MT5 directly -- shows actual fill price, real SL/TP, and live P&L. Refreshes every 5 seconds.')
pdf.bullet('Closed tab: Historical data from MongoDB -- shows closed trades with realized profit and close time.')
pdf.bullet('Errors tab: Failed trade attempts with MT5 error messages.')

pdf.h2('Filter Options')
pdf.bullet('Status filter: Open / Closed / Errors / All')
pdf.bullet('Channel filter: Filter by specific Telegram channel (when multiple channels exist)')
pdf.bullet('Date range: Filter closed trades by open date (start date to end date)')

pdf.h2('Closing Trades')
pdf.bullet('Individual close: Click the "Close" button on any open position row')
pdf.bullet('Close all: Click the "Close All (N)" button in the header to close all open positions')
pdf.bullet('Both actions execute a market close order on MT5 immediately')

pdf.h2('Pending Orders Table')
pdf.body(
    'If there are MT5 pending orders (from signals where entry price differed from market), '
    'they appear in a separate "MT5 Pending Orders" table above the main trades table. '
    'Each row has a "Cancel" button to remove the pending order from MT5.'
)

pdf.h2('Statistics Bar')
pdf.table_row(['Stat', 'Description'], [50, 124], header=True)
for row in [
    ('Open (MT5)', 'Live count of open positions from MT5'),
    ('Closed (DB)', 'Total closed trades in the database'),
    ('Win Rate', 'Wins / (Wins + Losses) x 100%'),
    ('Realized P&L', 'Sum of profit from all closed trades with known profit'),
    ('Floating P&L', 'Sum of current profit from all live open positions'),
]:
    pdf.table_row(row, [50, 124])
pdf.set_text_color(*TEXT)

# ==============================================================================
# 14. MT5 CONNECTION & ACCOUNT
# ==============================================================================
pdf.h1('14. MT5 Connection & Account')

pdf.h2('Connection Status')
pdf.body(
    'MT5 connection status is shown in the sidebar (green = connected, red = offline). '
    'The account balance, equity and P&L are shown at the bottom of the sidebar and '
    'update every 10 seconds.'
)

pdf.h2('Reconnecting MT5')
pdf.body('If MT5 disconnects, use the Connect button in the sidebar or call the API:')
pdf.code('POST /api/mt5/connect')

pdf.h2('Magic Number')
pdf.body(
    'All trades placed by the copier use the magic number from .env (default: 20240101). '
    'This lets you identify copier trades in MT5 and set up separate risk management. '
    'The magic number is also used to filter positions when listing live positions.'
)

# ==============================================================================
# 15. WEBSOCKET REAL-TIME UPDATES
# ==============================================================================
pdf.h1('15. WebSocket Real-Time Updates')

pdf.body(
    'The frontend connects to ws://localhost:8000/ws for live updates. '
    'No page refresh needed -- data updates automatically.'
)
pdf.table_row(['Event', 'Triggered When', 'Frontend Action'], [40, 70, 64], header=True)
for row in [
    ('new_signal', 'Telegram message received', 'Refreshes signal list'),
    ('signal_executed', 'Trade(s) placed on MT5', 'Refreshes signals + stats'),
    ('positions_updated', 'Sync cycle detects changes', 'Refreshes trades + stats'),
    ('telegram_connected', 'Telegram connects/disconnects', 'Updates status in sidebar'),
]:
    pdf.table_row(row, [40, 70, 64])
pdf.set_text_color(*TEXT)

# ==============================================================================
# 16. SECURITY
# ==============================================================================
pdf.add_page()
pdf.h1('16. Security & Authentication')

pdf.h2('JWT Bearer Tokens')
pdf.body(
    'All API endpoints require a valid JWT token (except login and register). '
    'Tokens are signed with JWT_SECRET_KEY from .env using HS256 algorithm. '
    'Default expiry is 7 days (JWT_EXPIRE_MINUTES=10080).'
)

pdf.h2('Password Security')
pdf.body('Passwords are hashed using bcrypt with a random salt before storage in MongoDB. Plain text passwords are never stored.')

pdf.h2('Subscription Guard')
pdf.body(
    'Every protected endpoint checks for an active subscription before processing the request. '
    'Admin users bypass the subscription check. Non-admin users without an active subscription '
    'receive a 403 Forbidden response.'
)

pdf.h2('Production Security Recommendations')
for rec in [
    'Change ADMIN_PASSWORD to a strong password before deploying',
    'Change JWT_SECRET_KEY to a random 64-character string',
    'Use HTTPS (reverse proxy with nginx + Let\'s Encrypt)',
    'Restrict MongoDB Atlas network access to your server IP instead of 0.0.0.0/0',
    'Never commit .env to git (add it to .gitignore)',
    'Set JWT_EXPIRE_MINUTES to a shorter value (e.g. 1440 = 1 day) for production',
]:
    pdf.bullet(rec)

# ==============================================================================
# 17. TROUBLESHOOTING
# ==============================================================================
pdf.h1('17. Troubleshooting')

issues = [
    ('Login fails with "Login failed"',
     'Backend may not be running. Start it with uvicorn. Check that reset_admin.py was run at least once. Verify ADMIN_EMAIL/ADMIN_PASSWORD in .env have no surrounding quotes.'),
    ('MT5 Error Retcode 10016 (Invalid stops)',
     'Broker has a minimum stop distance. The system automatically drops SL/TP that violate this. Check backend logs for "omitting SL/TP" messages.'),
    ('MT5 Error: Invalid "comment" argument',
     'Comment string too long or contains invalid characters. The system now uses the last 8 chars of the signal ID. Should not occur with current code.'),
    ('Telegram OTP prompt blocks startup',
     'First run only. Enter the OTP in the terminal. Session is saved -- future startups are automatic.'),
    ('Channel not found / signals not executing',
     'The channel telegram_id must match exactly. Use the Telegram dialogs endpoint (GET /api/telegram/dialogs) to find the correct ID. The app auto-updates numeric IDs.'),
    ('Trades show wrong entry price',
     'Normal -- the DB stores the signal entry price. For accurate fill prices, use the Open tab in Trades which pulls from MT5 directly.'),
    ('beanie.odm error on startup',
     'Version mismatch. Run: pip install "beanie>=1.26.0,<2.0.0". Beanie 2.x requires motor features not yet available.'),
    ('Port 8000 already in use',
     'Kill the old process: netstat -ano | findstr :8000, then taskkill /PID <pid> /F'),
    ('MongoDB connection timeout',
     'Check MONGODB_URL in .env. Ensure @ in password is encoded as %40. Check MongoDB Atlas network access allows your IP.'),
    ('Frontend shows blank page',
     'Check browser console for errors. Ensure npm install was run. The backend must be running before refreshing protected pages.'),
]

for i, (problem, solution) in enumerate(issues):
    pdf.set_fill_color(*LIGHT_BG)
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*WARN)
    y = pdf.get_y()
    pdf.rect(18, y, 174, 7, 'F')
    pdf.cell(174, 7, f'  Problem: {problem}', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(*TEXT)
    pdf.set_x(22)
    pdf.multi_cell(168, 5.5, f'Solution: {solution}')
    pdf.ln(2)

# -- Final page ----------------------------------------------------------------
pdf.add_page()
pdf.set_fill_color(*BRAND)
pdf.rect(0, 100, 210, 100, 'F')
pdf.set_font('Helvetica', 'B', 18)
pdf.set_text_color(*WHITE)
pdf.set_y(118)
pdf.cell(210, 12, 'TG -> MT5 Signal Copier', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font('Helvetica', '', 12)
pdf.cell(210, 8, 'Documentation Complete', align='C', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
pdf.set_font('Helvetica', '', 10)
pdf.set_y(148)
pdf.cell(210, 8, f'Version 2.0  |  {datetime.now().strftime("%B %Y")}', align='C')

# -- Save ----------------------------------------------------------------------
out = 'TG_MT5_Copier_Documentation.pdf'
pdf.output(out)
print(f'PDF saved: {out}')
