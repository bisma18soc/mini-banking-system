# Mini Banking System: Admin Dashboard & Bank Operations

A web-based banking application built with **Django** and **MySQL**. Customers can register, open an account and manage their money. Bank administrators get a dedicated panel to monitor activity, manage customers and accounts, and freeze or unfreeze accounts with a full audit trail.

> Developed as part of my Software Engineering internship at the **Punjab Information Technology Board (PITB)**. This is an educational project and does not handle real money.

**Demo video:** [Watch the demo](https://drive.google.com/file/d/11VYSNgR7UQliChzFAJtYG5o331Ymc2uq/view?usp=sharing)

## Features

### Customer side
- Registration and secure login (passwords are hashed)
- Create a bank account
- Deposit and withdraw money
- Beneficiary management (add and remove)
- Transfer money between accounts, with balance and account checks
- Balance view and transaction history

### Admin side
- **Dashboard:** summary cards, a daily deposits/withdrawals line chart, a transaction-type doughnut chart, date and type filters, and recent transactions
- **Customers:** search and detailed profile pages
- **Accounts:** search, Active/Frozen filter and account detail pages
- **Freeze / Unfreeze:** a written reason is required, and every action is recorded in the audit log
- **Transactions report:** filters (date, type, account) with pagination
- **Audit logs:** a read-only record of every administrative action

### Security and reliability
- Role-based access: admin pages are restricted to admins, and the role is re-checked in the database on every request
- CSRF protection and POST-only state-changing actions
- Parameterized SQL queries (protection against SQL injection)
- Atomic money transfers: if anything fails, the whole transfer is rolled back
- Automated test suite (50 tests) that runs on a separate, temporary database

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, Django |
| Database | MySQL / MariaDB (raw SQL via `mysql-connector-python`) |
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 (Datta Able admin template) |
| Charts | Chart.js |
| Tools | VS Code, XAMPP, phpMyAdmin |

## Project structure

```
DjangoPractice/
├── manage.py
├── database.py          # MySQL connection helper
├── hello/               # Django project settings and root URLs
├── home/                # Main app: views, urls, templates, tests
│   ├── views.py
│   ├── urls.py
│   ├── tests.py
│   └── templates/
├── static/assets/       # Datta Able CSS, JS and fonts
└── mini_bank.sql        # Database structure
```

## Getting started

### Prerequisites
- Python 3.10 or newer
- XAMPP (MySQL/MariaDB) or any MySQL server

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/bisma18soc/mini-banking-system.git
   cd mini-banking-system
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   source .venv/bin/activate     # macOS / Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up the database**
   - Start MySQL in XAMPP and open phpMyAdmin.
   - Create a database named `mini_bank`.
   - Import `mini_bank.sql` into it.
   - If your MySQL user or password is different, edit `database.py`.

5. **Run the server**
   ```bash
   python manage.py runserver
   ```
   Open http://127.0.0.1:8000/

### Creating an admin user
Register a normal user from the site, then set that user's `role_id` to `2` in the `users` table (phpMyAdmin). Role `1` is a customer and role `2` is an admin. Log in again to open the admin panel.

## Running the tests

```bash
python manage.py test home
```

The tests create a temporary `mini_bank_test` database and remove it afterwards, so your real data is never touched.

## Key learnings
- Designing secure admin features: role checks, CSRF protection and audit logging
- Writing safe, parameterized SQL and using database transactions with rollback
- Presenting data with charts and building a responsive interface
- Testing with Django's test framework and debugging real issues (data-type mismatches, form-field names, time zones)

## Author

**Bisma Fiaz**
Supervisor: Mr. Muhammad Subhan, Punjab Information Technology Board (PITB)
