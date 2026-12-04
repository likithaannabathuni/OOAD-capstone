# CraveDash — Full-stack Python Food Ordering System

A runnable Flask + SQLite project for the OOAD State and Strategy design-patterns project.

## Features
- Real food photography and recognizable restaurant names: McDonald's, Domino's Pizza, KFC, Subway, Starbucks and Taco Bell.
- User registration, secure password hashing, login and logout.
- Personal order history: each account can view only its own orders.
- Restaurant browsing, search and category filters.
- Restaurant-specific menus and add-to-cart.
- Cart quantity changes/removal, subtotal and delivery fee.
- `FRESH10` promo code (10% discount).
- Checkout form and persistent order history in SQLite.
- Order tracking with Pending → Confirmed → Preparing → Out for delivery → Delivered.
- State Pattern: allowed order-state transitions are controlled in `app.py`.
- Strategy Pattern: pricing strategy can switch between standard and FRESH10 discount.

## Run in VS Code on Windows
1. Extract the ZIP.
2. Open the `CraveDash_Full_Project` folder in VS Code.
3. Open **Terminal → New Terminal**.
4. Run these commands:
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python app.py
   ```
5. Open **http://127.0.0.1:5000** in your browser.

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```
Or double-click `run.bat` to create the virtual environment, install Flask and start the app.

## Demo information
- Python 3.10+ required.
- Photos and Google Fonts load from the internet.
- Checkout/payment is a demonstration only. No real payments are processed.
- Orders are saved in local `cravedash.db` (created automatically).
- Cart is stored in the browser session.
- Create an account from **Sign up**; log in before checkout. Passwords are stored as secure hashes, not plain text.
- Promo code: `FRESH10`.
- Use My orders → open an order → Advance demo order status to simulate delivery.

## Folder structure
```text
CraveDash_Full_Project/
  app.py
  requirements.txt
  run.bat
  README.md
  templates/
  static/css/style.css
  static/js/app.js
  cravedash.db (created automatically)
```
