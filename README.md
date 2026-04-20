# FutureTech College Learner Management System

This is a local Flask-based learner management system for FutureTech College.

## What is included
- `app.py` — Flask application and routes for login, registration, dashboard, and profile
- `database.py` — SQL Server database access using `pyodbc`
- `requirements.txt` — Python dependencies
- `templates/` — HTML templates for the site
- `static/` — static CSS and other assets

## Getting started locally
1. Install Git and Python.
2. Create a virtual environment:
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the app:
   ```bash
   python app.py
   ```
5. Open `http://127.0.0.1:5000` in your browser.

## GitHub deployment notes
- This repo can be pushed to GitHub as source code.
- GitHub Pages cannot run this Flask backend.
- For a live site, use a Python host like Render, Railway, Azure App Service, or Google Cloud Run.
