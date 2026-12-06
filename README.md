# Product Management System — Source Code

A starter web application based on the features and technology choices described in the Software Engineering PBL report.

## Technology
- Frontend: HTML, CSS, Bootstrap
- Backend: Python Flask
- Database: MySQL
- ORM: Flask-SQLAlchemy

**Note:** The report lists Django / Flask as backend alternatives. This starter project chooses Flask because it is simpler to understand for a beginner. It retains MySQL as specified in the report.

## Features included
- User registration and login with hashed passwords
- Basic role label (first registered user becomes Administrator)
- Product add, edit, search and deactivate
- Category and supplier records
- Stock-in and stock-out with quantity validation
- Low-stock alerts
- Inventory summary report

## Setup (Windows)
1. Install Python 3.10 or newer and MySQL.
2. Create a MySQL database:
   ```sql
   CREATE DATABASE product_management;
   ```
3. Open a terminal in this folder and create a virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
4. Install packages:
   ```bash
   pip install -r requirements.txt
   ```
5. Set the database connection string. Replace `YOUR_PASSWORD` with your MySQL password:
   ```cmd
   set DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost/product_management
   set SECRET_KEY=replace-with-a-long-random-secret
   ```
6. Create the tables:
   ```bash
   flask --app app init-db
   ```
7. Start the application:
   ```bash
   python app.py
   ```
8. Open `http://127.0.0.1:5000` in your browser and create an account.

## Important project notes
- The first account created becomes Administrator; later accounts are Product Manager accounts in this demo.
- This is an educational starter implementation, not a deployed production system.
- Review and test the code with your team before presenting it as completed project work.
- Do not upload real passwords, API keys, or private database credentials to GitHub.
- This initial version does not implement online payments, barcode scanning, mobile app features, or delivery tracking, consistent with the stated project scope.
