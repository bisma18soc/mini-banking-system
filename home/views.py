from django.shortcuts import render, redirect
from django.http import JsonResponse, Http404
from django.contrib import messages
from django.views.decorators.http import require_POST, require_GET
from urllib.parse import urlencode
from .decorators import admin_required
from database import get_connection
import random
import re
from decimal import Decimal, InvalidOperation
from django.views.decorators.cache import never_cache
from django.contrib.auth.hashers import make_password, check_password
from datetime import datetime, timedelta
from django.utils import timezone

PAGE_SIZE = 10
def home(request):
    return render(request, 'home.html')


@never_cache
def register(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone_number = request.POST.get('phone_number', '').strip()
        address = request.POST.get('address', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not name:
            return render(request, 'register.html', {'message': 'Name is required.'})
        if len(name) < 2:
            return render(request, 'register.html', {'message': 'Name must contain at least 2 characters.'})
        if len(name) > 20:
            return render(request, 'register.html', {'message': 'Name must not exceed 20 characters.'})
        if not re.fullmatch(r"[A-Za-z ]+", name):
            return render(request, 'register.html', {'message': 'Name can contain only letters and spaces.'})

        if not email:
            return render(request, 'register.html', {'message': 'Email is required.'})
        if len(email) > 50:
            return render(request, 'register.html', {'message': 'Email must not exceed 50 characters.'})
        email_pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
        if not re.fullmatch(email_pattern, email):
            return render(request, 'register.html', {'message': 'Please enter a valid email address.'})

        if not phone_number:
            return render(request, 'register.html', {'message': 'Phone number is required.'})
        if not re.fullmatch(r"03[0-9]{9}", phone_number):
            return render(request, 'register.html', {'message': 'Phone number must be in format 03XXXXXXXXX.'})

        if not address:
            return render(request, 'register.html', {'message': 'Address is required.'})
        if len(address) < 5:
            return render(request, 'register.html', {'message': 'Please enter a valid address.'})
        if len(address) > 30:
            return render(request, 'register.html', {'message': 'Address must not exceed 30 characters.'})

        if not password:
            return render(request, 'register.html', {'message': 'Password is required.'})
        if len(password) < 8:
            return render(request, 'register.html', {'message': 'Password must contain at least 8 characters.'})
        if len(password) > 128:
            return render(request, 'register.html', {'message': 'Password is too long.'})
        if not re.search(r"[A-Z]", password):
            return render(request, 'register.html', {'message': 'Password must contain at least one uppercase letter.'})
        if not re.search(r"[a-z]", password):
            return render(request, 'register.html', {'message': 'Password must contain at least one lowercase letter.'})
        if not re.search(r"[0-9]", password):
            return render(request, 'register.html', {'message': 'Password must contain at least one number.'})
        if not re.search(r"[^A-Za-z0-9]", password):
            return render(request, 'register.html', {'message': 'Password must contain at least one special character.'})
        if password != confirm_password:
            return render(request, 'register.html', {'message': 'Passwords do not match.'})

        connection = None
        cursor = None
        try:
            connection = get_connection()
            cursor = connection.cursor(buffered=True)

            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                return render(request, 'register.html', {'message': 'This email is already registered.'})

            cursor.execute("SELECT id FROM users WHERE phone_number = %s", (phone_number,))
            if cursor.fetchone():
                return render(request, 'register.html', {'message': 'This phone number is already registered.'})

            hashed_password = make_password(password)

            cursor.execute("""
                INSERT INTO users
                (Name, email, phone_number, address, password)
                VALUES (%s, %s, %s, %s, %s)
            """, (name, email, phone_number, address, hashed_password))

            connection.commit()
            return redirect('create_account')

        except Exception:
            if connection:
                connection.rollback()
            return render(request, 'register.html', {'message': 'Registration failed. Please try again.'})

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    return render(request, 'register.html')


@never_cache
def login_view(request):
    if 'user_id' in request.session:
        if request.session.get('role_id') == 2:
            return redirect('admin_dashboard')
        return redirect('dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        connection = get_connection()
        cursor = connection.cursor(buffered=True)

        try:
            cursor.execute("""
                SELECT users.id, users.Name, users.password,
                       users.role_id, accounts.account_no
                FROM users
                LEFT JOIN accounts ON accounts.user_id = users.id
                WHERE LOWER(users.email) = %s
                LIMIT 1
            """, (email,))

            row = cursor.fetchone()

            if not row:
                return render(request, 'login.html', {'message': 'Invalid Email or Password'})

            db_id, db_name, db_password, db_role_id, account_no = row

            valid = check_password(password, db_password)

            if not valid:
                return render(request, 'login.html', {'message': 'Invalid Email or Password'})

            request.session['user_id'] = db_id
            request.session['user_name'] = db_name
            request.session['role_id'] = db_role_id

            if account_no:
                request.session['account_number'] = account_no
            else:
                request.session.pop('account_number', None)

            if db_role_id == 2:
                return redirect('admin_dashboard')
            return redirect('dashboard')

        finally:
            cursor.close()
            connection.close()

    return render(request, 'login.html')


@never_cache
def dashboard(request):
    if 'user_id' not in request.session:
        return redirect('login')

    user_id = request.session.get('user_id')
    connection = get_connection()
    cursor = connection.cursor(buffered=True)

    try:
        cursor.execute("""
            SELECT users.Name, accounts.account_no, accounts.balance
            FROM users
            LEFT JOIN accounts ON accounts.user_id = users.id
            WHERE users.id = %s
        """, (user_id,))

        user = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    if not user:
        request.session.flush()
        return redirect('login')

    return render(request, 'dashboard.html', {
        'name': user[0],
        'account_number': user[1],
        'balance': user[2] if user[2] is not None else 0
    })


@never_cache
def create_account(request):
    if 'user_id' not in request.session:
        return redirect('/login/')

    user_id = request.session.get('user_id')
    if not user_id:
        return render(request, 'login.html', {'message': 'Please login first'})

    connection = get_connection()
    cursor = connection.cursor(buffered=True)

    try:
        cursor.execute(
            "SELECT account_no FROM accounts WHERE user_id = %s",
            (user_id,)
        )
        existing_account = cursor.fetchone()

        if existing_account:
            request.session['account_number'] = existing_account[0]
            return redirect('dashboard')

        if request.method == 'POST':
            while True:
                account_number = random.randint(1000000, 9999999)
                cursor.execute(
                    "SELECT account_no FROM accounts WHERE account_no = %s",
                    (account_number,)
                )
                if cursor.fetchone() is None:
                    break

            # New account is active by default: status = 1
            cursor.execute("""
                INSERT INTO accounts (account_no, balance, user_id, status)
                VALUES (%s, %s, %s, %s)
            """, (account_number, 0, user_id, 1))

            connection.commit()
            request.session['account_number'] = account_number
            return redirect('dashboard')

    finally:
        cursor.close()
        connection.close()

    return render(request, 'create_account.html')


def balance(request):
    if 'user_id' not in request.session:
        return redirect('/login/')

    account_number = request.session.get('account_number')
    if not account_number:
        return redirect('dashboard')

    connection = get_connection()
    cursor = connection.cursor(buffered=True)

    try:
        cursor.execute(
            "SELECT balance FROM accounts WHERE account_no = %s",
            (account_number,)
        )
        row = cursor.fetchone()
    finally:
        cursor.close()
        connection.close()

    return render(request, 'balance.html', {
        'account_number': account_number,
        'balance': row[0] if row else 0
    })
@never_cache
def deposit(request):
    if 'user_id' not in request.session:
        return redirect('/login/')

    account_number = request.session.get('account_number')
    if not account_number:
        return redirect('dashboard')

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(buffered=True)

        cursor.execute("""
            SELECT balance, status
            FROM accounts
            WHERE account_no = %s
        """, (account_number,))
        account = cursor.fetchone()

        if not account:
            return render(request, 'deposit.html', {
                'status': 'error',
                'message': 'Your account was not found.',
                'show_popup': True
            })

        if str(account[1]) != '1':
            return render(request, 'deposit.html', {
                'status': 'error',
                'message': 'Your account is frozen. Deposits are not allowed.',
                'show_popup': True
            })

        if request.method == 'GET':
            return render(request, 'deposit.html')

        amount_text = request.POST.get('amount', '').strip()

        try:
            amount = Decimal(amount_text)
        except (InvalidOperation, ValueError, TypeError):
            return render(request, 'deposit.html', {
                'status': 'error',
                'message': 'Please enter a valid amount.'
            })

        if not amount.is_finite() or amount <= 0:
            return render(request, 'deposit.html', {
                'status': 'error',
                'message': 'Amount must be greater than 0.'
            })

        cursor.execute("""
            UPDATE accounts
            SET balance = balance + %s
            WHERE account_no = %s AND status = 1
        """, (amount, account_number))

        if cursor.rowcount != 1:
            connection.rollback()
            return render(request, 'deposit.html', {
                'status': 'error',
                'message': 'Your account is frozen. Deposits are not allowed.',
                'show_popup': True
            })

        cursor.execute("""
            INSERT INTO transactions
                (account_no, trans_amount, type, beneficiary_acc_no)
            VALUES (%s, %s, %s, %s)
        """, (account_number, amount, '1', None))

        connection.commit()

        cursor.execute(
            "SELECT balance FROM accounts WHERE account_no = %s",
            (account_number,)
        )
        balance_row = cursor.fetchone()

        return render(request, 'deposit.html', {
            'status': 'success',
            'message': 'Your money has been deposited successfully.',
            'balance': balance_row[0] if balance_row else Decimal('0'),
            'amount': amount
        })

    except Exception as e:
        if connection:
            connection.rollback()
        print("Deposit Error:", e)
        return render(request, 'deposit.html', {
            'status': 'error',
            'message': 'Deposit unsuccessful. Please try again.'
        })

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@never_cache
def withdraw(request):
    if 'user_id' not in request.session:
        return redirect('/login/')

    account_number = request.session.get('account_number')
    if not account_number:
        return redirect('dashboard')

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(buffered=True)

        cursor.execute("""
            SELECT balance, status
            FROM accounts
            WHERE account_no = %s
        """, (account_number,))
        account = cursor.fetchone()

        if not account:
            return render(request, 'withdrawal.html', {
                'status': 'error',
                'message': 'Your account was not found.',
                'show_popup': True
            })

        if str(account[1]) != '1':
            return render(request, 'withdrawal.html', {
                'status': 'error',
                'message': 'Your account is frozen. Withdrawals are not allowed.',
                'show_popup': True,
                'balance': account[0]
            })

        balance_amount = Decimal(str(account[0]))

        if request.method == 'GET':
            return render(request, 'withdrawal.html', {
                'balance': balance_amount
            })

        amount_text = request.POST.get('amount', '').strip()

        try:
            amount = Decimal(amount_text)
        except (InvalidOperation, ValueError, TypeError):
            return render(request, 'withdrawal.html', {
                'status': 'error',
                'message': 'Please enter a valid amount.',
                'balance': balance_amount
            })

        if not amount.is_finite() or amount <= 0:
            return render(request, 'withdrawal.html', {
                'status': 'error',
                'message': 'Amount must be greater than 0.',
                'balance': balance_amount
            })

        if amount > balance_amount:
            return render(request, 'withdrawal.html', {
                'status': 'error',
                'message': 'Insufficient balance!',
                'balance': balance_amount
            })

        cursor.execute("""
            UPDATE accounts
            SET balance = balance - %s
            WHERE account_no = %s
              AND status = 1
              AND balance >= %s
        """, (amount, account_number, amount))

        if cursor.rowcount != 1:
            connection.rollback()
            return render(request, 'withdrawal.html', {
                'status': 'error',
                'message': 'Account is frozen or balance is insufficient.',
                'show_popup': True,
                'balance': balance_amount
            })

        cursor.execute("""
            INSERT INTO transactions
                (account_no, trans_amount, type, beneficiary_acc_no)
            VALUES (%s, %s, %s, %s)
        """, (account_number, amount, '0', None))

        connection.commit()

        cursor.execute(
            "SELECT balance FROM accounts WHERE account_no = %s",
            (account_number,)
        )
        balance_row = cursor.fetchone()

        return render(request, 'withdrawal.html', {
            'status': 'success',
            'message': 'Withdrawal successful!',
            'balance': balance_row[0] if balance_row else 0,
            'amount': amount
        })

    except Exception as e:
        if connection:
            connection.rollback()
        print("Withdrawal Error:", e)
        return render(request, 'withdrawal.html', {
            'status': 'error',
            'message': 'Withdrawal failed. Please try again.'
        })

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
def add_beneficiary(request):
    if request.method != 'POST':
        return redirect('transfer')

    account_number = request.session.get('account_number')
    if not account_number:
        return redirect('dashboard')

    beneficiary_account = request.POST.get('beneficiary_acc_no', '').strip()
    nickname = request.POST.get('nickname', '').strip()

    if not beneficiary_account:
        return redirect('transfer')

    connection = get_connection()
    cursor = connection.cursor(buffered=True, dictionary=True)

    try:
        if str(beneficiary_account) == str(account_number):
            cursor.execute("""
                SELECT id, beneficiary_acc_no, nickname, created_at
                FROM beneficiaries
                WHERE account_no = %s
                ORDER BY id DESC
            """, (account_number,))
            return render(request, 'transfer.html', {
                'message': 'You cannot add your own account as beneficiary.',
                'beneficiaries': cursor.fetchall()
            })

        cursor.execute("""
            SELECT account_no, status
            FROM accounts
            WHERE account_no = %s
        """, (beneficiary_account,))
        beneficiary = cursor.fetchone()

        if not beneficiary:
            cursor.execute("""
                SELECT id, beneficiary_acc_no, nickname, created_at
                FROM beneficiaries
                WHERE account_no = %s
                ORDER BY id DESC
            """, (account_number,))
            return render(request, 'transfer.html', {
                'message': 'Beneficiary account does not exist.',
                'beneficiaries': cursor.fetchall()
            })

        if str(beneficiary['status']) != '1':
            cursor.execute("""
                SELECT id, beneficiary_acc_no, nickname, created_at
                FROM beneficiaries
                WHERE account_no = %s
                ORDER BY id DESC
            """, (account_number,))
            return render(request, 'transfer.html', {
                'error': 'This beneficiary account is frozen.',
                'show_popup': True,
                'beneficiaries': cursor.fetchall()
            })

        cursor.execute("""
            SELECT id
            FROM beneficiaries
            WHERE account_no = %s AND beneficiary_acc_no = %s
        """, (account_number, beneficiary_account))

        if cursor.fetchone():
            cursor.execute("""
                SELECT id, beneficiary_acc_no, nickname, created_at
                FROM beneficiaries
                WHERE account_no = %s
                ORDER BY id DESC
            """, (account_number,))
            return render(request, 'transfer.html', {
                'message': 'This account is already in your beneficiaries.',
                'beneficiaries': cursor.fetchall()
            })

        cursor.execute("""
            INSERT INTO beneficiaries
                (account_no, beneficiary_acc_no, nickname)
            VALUES (%s, %s, %s)
        """, (account_number, beneficiary_account, nickname))

        connection.commit()

    finally:
        cursor.close()
        connection.close()

    return redirect('transfer')


def remove_beneficiary(request):
    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method.'
        })

    beneficiary_id = request.POST.get('beneficiary_id')
    account_number = request.session.get('account_number')

    if not beneficiary_id or not account_number:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request.'
        })

    connection = get_connection()
    cursor = connection.cursor(buffered=True)

    try:
        cursor.execute("""
            DELETE FROM beneficiaries
            WHERE id = %s AND account_no = %s
        """, (beneficiary_id, account_number))

        connection.commit()
        deleted_rows = cursor.rowcount

    finally:
        cursor.close()
        connection.close()

    if deleted_rows > 0:
        return JsonResponse({
            'success': True,
            'message': 'Beneficiary removed successfully.'
        })

    return JsonResponse({
        'success': False,
        'message': 'Beneficiary not found.'
    })


def check_account(request):
    acc_no = request.GET.get('account_no')

    if not acc_no:
        return JsonResponse({'exists': False})

    connection = get_connection()
    cursor = connection.cursor(buffered=True)

    try:
        cursor.execute("""
            SELECT users.Name
            FROM accounts
            JOIN users ON accounts.user_id = users.id
            WHERE accounts.account_no = %s
              AND accounts.status = 1
        """, (acc_no,))
        row = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    if row:
        return JsonResponse({'exists': True, 'name': row[0]})

    return JsonResponse({
        'exists': False,
        'message': 'Account not found or frozen.'
    })


@never_cache
def transaction_history(request):
    if 'user_id' not in request.session:
        return redirect('/login/')

    account_number = request.session.get('account_number')
    if not account_number:
        return redirect('dashboard')

    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')
    trans_type = request.GET.get('trans_type', '')

    connection = get_connection()
    cursor = connection.cursor(dictionary=True, buffered=True)

    try:
        query = """
            SELECT *
            FROM transactions
            WHERE (account_no = %s OR beneficiary_acc_no = %s)
        """
        params = [account_number, account_number]

        if start_date:
            query += " AND DATE(created_at) >= %s"
            params.append(start_date)

        if end_date:
            query += " AND DATE(created_at) <= %s"
            params.append(end_date)

        if trans_type == 'withdrawal':
            query += " AND type = %s"
            params.append('0')
        elif trans_type == 'deposit':
            query += " AND type = %s"
            params.append('1')
        elif trans_type == 'sent':
            query += " AND type IN ('2', 'DB')"
        elif trans_type == 'received':
            query += " AND type IN ('3', 'CR')"

        query += " ORDER BY id DESC"
        cursor.execute(query, tuple(params))
        history = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render(request, 'history.html', {
        'history': history,
        'start_date': start_date,
        'end_date': end_date,
        'trans_type': trans_type
    })


@never_cache
def logout_view(request):
    request.session.flush()
    return render(request, 'login.html', {
        'message': 'Logged out successfully!'
    })
@never_cache
@admin_required
def admin_dashboard(request):
    connection = None
    cursor = None
    notice = None
    error = None

    # Fallback values, used only if the database cannot be reached.
    today = timezone.localdate()
    start_date = today - timedelta(days=29)
    end_date = today
    selected_type = ''

    context = {
        'customer_count': 0,
        'account_count': 0,
        'total_balances': 0,
        'deposits_today': 0,
        'withdrawals_today': 0,
        'transfers_today': 0,
        'recent_transactions': [],
        'money_flow_labels': [],
        'money_in_data': [],
        'money_out_data': [],
        'type_labels': [],
        'type_data': [],
    }

    try:
        connection = get_connection()
        cursor = connection.cursor(buffered=True, dictionary=True)

        # "Today" and all date boundaries use the DATABASE server's clock,
        # because transactions.created_at is saved in database time.
        cursor.execute("SELECT CURDATE() AS today")
        today = cursor.fetchone()['today']

        start_date = today - timedelta(days=29)
        end_date = today

        start_text = request.GET.get('start_date', '').strip()
        end_text = request.GET.get('end_date', '').strip()
        selected_type = request.GET.get('type', '')

        try:
            if start_text:
                start_date = datetime.strptime(start_text, '%Y-%m-%d').date()
        except ValueError:
            notice = 'Invalid start date was ignored.'

        try:
            if end_text:
                end_date = datetime.strptime(end_text, '%Y-%m-%d').date()
        except ValueError:
            notice = 'Invalid end date was ignored.'

        if start_date > end_date:
            start_date, end_date = end_date, start_date
            notice = 'Start date was after end date, so the dates were swapped.'

        if selected_type not in ('deposit', 'withdrawal', 'transfer'):
            selected_type = ''

        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(
            end_date + timedelta(days=1), datetime.min.time()
        )
        today_start = datetime.combine(today, datetime.min.time())
        tomorrow_start = datetime.combine(
            today + timedelta(days=1), datetime.min.time()
        )

        # Customers (admins are not counted)
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM users
            WHERE role_id IS NULL OR role_id <> 2
        """)
        context['customer_count'] = cursor.fetchone()['total']

        # Accounts and the sum of all recorded balances
        cursor.execute("""
            SELECT COUNT(*) AS total,
                   COALESCE(SUM(balance), 0) AS total_balance
            FROM accounts
        """)
        account_data = cursor.fetchone()
        context['account_count'] = account_data['total']
        context['total_balances'] = account_data['total_balance']

        # Today's totals. Transfers = money SENT (type 2 or old 'DB'),
        # so each transfer is counted once.
        cursor.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN type = '1'
                    THEN trans_amount ELSE 0 END), 0) AS deposits,
                COALESCE(SUM(CASE WHEN type = '0'
                    THEN trans_amount ELSE 0 END), 0) AS withdrawals,
                COALESCE(SUM(CASE WHEN type IN ('2', 'DB')
                    THEN trans_amount ELSE 0 END), 0) AS transfers
            FROM transactions
            WHERE created_at >= %s AND created_at < %s
        """, (today_start, tomorrow_start))
        today_data = cursor.fetchone()
        context['deposits_today'] = today_data['deposits']
        context['withdrawals_today'] = today_data['withdrawals']
        context['transfers_today'] = today_data['transfers']

        # Daily money in (deposits) and money out (withdrawals)
        cursor.execute("""
            SELECT
                DATE(created_at) AS transaction_date,
                SUM(CASE WHEN type = '1'
                    THEN trans_amount ELSE 0 END) AS money_in,
                SUM(CASE WHEN type = '0'
                    THEN trans_amount ELSE 0 END) AS money_out
            FROM transactions
            WHERE created_at >= %s
              AND created_at < %s
              AND type IN ('0', '1')
            GROUP BY DATE(created_at)
            ORDER BY transaction_date
        """, (start_datetime, end_datetime))
        daily_data = {
            row['transaction_date']: row for row in cursor.fetchall()
        }

        current_date = start_date
        while current_date <= end_date:
            row = daily_data.get(current_date)
            context['money_flow_labels'].append(current_date.strftime('%b %d'))
            context['money_in_data'].append(
                float(row['money_in'] or 0) if row else 0
            )
            context['money_out_data'].append(
                float(row['money_out'] or 0) if row else 0
            )
            current_date += timedelta(days=1)

        # Breakdown by type (old 'DB' rows count as transfers)
        cursor.execute("""
            SELECT
                CASE
                    WHEN type = '1' THEN 'Deposits'
                    WHEN type = '0' THEN 'Withdrawals'
                    WHEN type IN ('2', 'DB') THEN 'Transfers'
                END AS type_label,
                SUM(trans_amount) AS total
            FROM transactions
            WHERE created_at >= %s
              AND created_at < %s
              AND type IN ('0', '1', '2', 'DB')
            GROUP BY type_label
            ORDER BY FIELD(type_label, 'Deposits', 'Withdrawals', 'Transfers')
        """, (start_datetime, end_datetime))
        type_rows = cursor.fetchall()
        context['type_labels'] = [row['type_label'] for row in type_rows]
        context['type_data'] = [float(row['total'] or 0) for row in type_rows]

        # Recent transactions
        recent_query = """
            SELECT
                id,
                COALESCE(NULLIF(tid, ''), CAST(id AS CHAR)) AS reference,
                created_at,
                CASE
                    WHEN type = '1' THEN 'Deposit'
                    WHEN type = '0' THEN 'Withdrawal'
                    WHEN type IN ('2', 'DB') THEN 'Transfer Sent'
                    WHEN type IN ('3', 'CR') THEN 'Transfer Received'
                    ELSE 'Other'
                END AS type,
                account_no AS account_number,
                trans_amount AS amount,
                beneficiary_acc_no
            FROM transactions
            WHERE created_at >= %s AND created_at < %s
        """
        recent_params = [start_datetime, end_datetime]

        if selected_type == 'deposit':
            recent_query += " AND type = '1'"
        elif selected_type == 'withdrawal':
            recent_query += " AND type = '0'"
        elif selected_type == 'transfer':
            recent_query += " AND type IN ('2', '3', 'DB', 'CR')"

        recent_query += " ORDER BY created_at DESC, id DESC LIMIT 10"

        cursor.execute(recent_query, tuple(recent_params))
        context['recent_transactions'] = cursor.fetchall()

    except Exception as e:
        print("Admin Dashboard Error:", e)
        error = "Could not load all dashboard data. Some values may show as 0."

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    context.update({
        'today': today,
        'start_date': start_date,
        'end_date': end_date,
        'selected_type': selected_type,
        'notice': notice,
        'error': error,
    })

    return render(request, 'admin_dashboard.html', context)
    
@never_cache
def transfer_money(request):
    if 'user_id' not in request.session:
        return redirect('/login/')

    account_number = request.session.get('account_number')
    if not account_number:
        return redirect('dashboard')

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(buffered=True, dictionary=True)

        cursor.execute("""
            SELECT id, beneficiary_acc_no, nickname, created_at
            FROM beneficiaries
            WHERE account_no = %s
            ORDER BY id DESC
        """, (account_number,))
        beneficiaries = cursor.fetchall()

        cursor.execute("""
            SELECT account_no, balance, status
            FROM accounts
            WHERE account_no = %s
        """, (account_number,))
        sender = cursor.fetchone()

        if not sender:
            return render(request, 'transfer.html', {
                'error': 'Your account was not found.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed'
            })

        if str(sender['status']) != '1':
            return render(request, 'transfer.html', {
                'error': 'Your account is frozen. Transfers are not allowed.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed',
                'show_popup': True
            })

        if request.method == 'GET':
            return render(request, 'transfer.html', {
                'beneficiaries': beneficiaries
            })

        receiver = request.POST.get('beneficiary_acc_no', '').strip()
        amount_text = request.POST.get('amount', '').strip()

        if not receiver:
            return render(request, 'transfer.html', {
                'error': 'Please select a receiver account.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed'
            })

        if str(receiver) == str(account_number):
            return render(request, 'transfer.html', {
                'error': 'You cannot transfer money to your own account.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed'
            })

        try:
            amount = Decimal(amount_text)
        except (InvalidOperation, ValueError, TypeError):
            return render(request, 'transfer.html', {
                'error': 'Please enter a valid amount.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed'
            })

        if not amount.is_finite() or amount <= 0:
            return render(request, 'transfer.html', {
                'error': 'Amount must be greater than 0.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed'
            })

        cursor.execute("""
            SELECT account_no, status
            FROM accounts
            WHERE account_no = %s
        """, (receiver,))
        receiver_account = cursor.fetchone()

        if not receiver_account:
            return render(request, 'transfer.html', {
                'error': 'Receiver account does not exist.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed'
            })

        if str(receiver_account['status']) != '1':
            return render(request, 'transfer.html', {
                'error': 'Receiver account is frozen. Transfer is not allowed.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed',
                'show_popup': True
            })

        if Decimal(str(sender['balance'])) < amount:
            return render(request, 'transfer.html', {
                'error': 'Insufficient balance!',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed'
            })

        cursor.execute("""
            UPDATE accounts
            SET balance = balance - %s
            WHERE account_no = %s
              AND status = 1
              AND balance >= %s
        """, (amount, account_number, amount))

        if cursor.rowcount != 1:
            connection.rollback()
            return render(request, 'transfer.html', {
                'error': 'Sender account is frozen or balance is insufficient.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed',
                'show_popup': True
            })

        cursor.execute("""
            UPDATE accounts
            SET balance = balance + %s
            WHERE account_no = %s AND status = 1
        """, (amount, receiver))

        if cursor.rowcount != 1:
            connection.rollback()
            return render(request, 'transfer.html', {
                'error': 'Receiver account is frozen. Transfer is not allowed.',
                'beneficiaries': beneficiaries,
                'transfer_status': 'failed',
                'show_popup': True
            })

        cursor.execute("""
            INSERT INTO transactions
                (account_no, trans_amount, type, beneficiary_acc_no)
            VALUES (%s, %s, %s, %s)
        """, (account_number, amount, '2', receiver))

        cursor.execute("""
            INSERT INTO transactions
                (account_no, trans_amount, type, beneficiary_acc_no)
            VALUES (%s, %s, %s, %s)
        """, (receiver, amount, '3', account_number))

        connection.commit()

        return render(request, 'transfer.html', {
            'beneficiaries': beneficiaries,
            'transfer_status': 'success',
            'transfer_amount': amount,
            'beneficiary_account': receiver,
            'message': 'Transfer successful!'
        })

    except Exception as e:
        if connection:
            connection.rollback()
        print("Transfer Error:", e)
        return render(request, 'transfer.html', {
            'error': 'Transfer failed. No money was transferred.',
            'beneficiaries': beneficiaries if 'beneficiaries' in locals() else [],
            'transfer_status': 'failed'
        })

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
@never_cache
@admin_required
def admin_customers(request):
    q = request.GET.get('q', '').strip()[:50]
 
    try:
        page = max(int(request.GET.get('page', 1)), 1)
    except ValueError:
        page = 1
 
    # Fixed SQL text only; every user-typed value goes in `params`.
    where = "(u.role_id IS NULL OR u.role_id <> 2)"
    params = []
 
    if q:
        like = '%' + q + '%'
        where += " AND (u.name LIKE %s OR u.email LIKE %s OR u.phone_number LIKE %s"
        params += [like, like, like]
        if q.isascii() and q.isdigit():
            where += " OR u.id = %s"
            params.append(int(q))
        where += ")"
 
    customers = []
    total = 0
    error = None
    connection = None
    cursor = None
 
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)
 
        cursor.execute(
            "SELECT COUNT(*) AS total FROM users u WHERE " + where,
            tuple(params)
        )
        total = cursor.fetchone()['total']
 
        total_pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
        page = min(page, total_pages)
        offset = (page - 1) * PAGE_SIZE
 
        cursor.execute(
            """
            SELECT u.id, u.name, u.email, u.phone_number, u.created_at,
                   COUNT(a.id) AS account_count
            FROM users u
            LEFT JOIN accounts a ON a.user_id = u.id
            WHERE """ + where + """
            GROUP BY u.id, u.name, u.email, u.phone_number, u.created_at
            ORDER BY u.id DESC
            LIMIT %s OFFSET %s
            """,
            tuple(params + [PAGE_SIZE, offset])
        )
        customers = cursor.fetchall()
 
    except Exception as e:
        print("Admin Customers Error:", e)
        error = "Could not load customers. Please try again."
        total_pages = 1
 
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
 
    return render(request, 'admin_customers.html', {
        'customers': customers,
        'q': q,
        'total': total,
        'page': page,
        'total_pages': total_pages,
        'has_prev': page > 1,
        'has_next': page < total_pages,
        'prev_page': page - 1,
        'next_page': page + 1,
        'error': error,
    })
 
 
@never_cache
@admin_required
def admin_customer_detail(request, user_id):
    connection = None
    cursor = None
 
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)
 
        # No password column is selected on purpose.
        cursor.execute("""
            SELECT id, name, email, phone_number, address, created_at
            FROM users
            WHERE id = %s AND (role_id IS NULL OR role_id <> 2)
        """, (user_id,))
        customer = cursor.fetchone()
 
        if not customer:
            raise Http404("Customer not found")
 
        cursor.execute("""
            SELECT account_no, balance, status, created_at
            FROM accounts
            WHERE user_id = %s
            ORDER BY id
        """, (user_id,))
        accounts = cursor.fetchall()
 
        cursor.execute("""
            SELECT
                COALESCE(NULLIF(t.tid, ''), CAST(t.id AS CHAR)) AS reference,
                t.created_at,
                t.account_no,
                t.beneficiary_acc_no,
                t.trans_amount,
                CASE
                    WHEN t.type = '1' THEN 'Deposit'
                    WHEN t.type = '0' THEN 'Withdrawal'
                    WHEN t.type IN ('2', 'DB') THEN 'Transfer Sent'
                    WHEN t.type IN ('3', 'CR') THEN 'Transfer Received'
                    ELSE 'Other'
                END AS type_label
            FROM transactions t
            WHERE t.account_no IN (
                SELECT account_no FROM accounts WHERE user_id = %s
            )
            ORDER BY t.created_at DESC, t.id DESC
            LIMIT 10
        """, (user_id,))
        transactions = cursor.fetchall()
 
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
 
    return render(request, 'admin_customer_detail.html', {
        'customer': customer,
        'accounts': accounts,
        'transactions': transactions,
    })
 

@never_cache
@admin_required
def admin_accounts(request):
    q = request.GET.get('q', '').strip()[:50]
    status = request.GET.get('status', '')
    if status not in ('active', 'frozen'):
        status = ''
 
    try:
        page = max(int(request.GET.get('page', 1)), 1)
    except ValueError:
        page = 1
 
    # Fixed SQL text only; every user-typed value goes in `params`.
    where = "1 = 1"
    params = []
 
    if q:
        like = '%' + q + '%'
        where += """ AND (CAST(a.account_no AS CHAR) LIKE %s
                          OR u.name LIKE %s
                          OR u.email LIKE %s)"""
        params += [like, like, like]
 
    if status == 'active':
        where += " AND a.status = 1"
    elif status == 'frozen':
        where += " AND a.status = 0"
 
    accounts = []
    total = 0
    total_pages = 1
    error = None
    connection = None
    cursor = None
 
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)
 
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM accounts a
            JOIN users u ON u.id = a.user_id
            WHERE """ + where,
            tuple(params)
        )
        total = cursor.fetchone()['total']
 
        total_pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
        page = min(page, total_pages)
        offset = (page - 1) * PAGE_SIZE
 
        cursor.execute(
            """
            SELECT a.id, a.account_no, a.balance, a.status, a.created_at,
                   u.id AS owner_id, u.name AS owner_name, u.email AS owner_email
            FROM accounts a
            JOIN users u ON u.id = a.user_id
            WHERE """ + where + """
            ORDER BY a.id DESC
            LIMIT %s OFFSET %s
            """,
            tuple(params + [PAGE_SIZE, offset])
        )
        accounts = cursor.fetchall()
 
    except Exception as e:
        print("Admin Accounts Error:", e)
        error = "Could not load accounts. Please try again."
 
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
 
    return render(request, 'admin_accounts.html', {
        'accounts': accounts,
        'q': q,
        'status': status,
        'total': total,
        'page': page,
        'total_pages': total_pages,
        'has_prev': page > 1,
        'has_next': page < total_pages,
        'prev_page': page - 1,
        'next_page': page + 1,
        'error': error,
    })


@never_cache
@admin_required
@require_GET
def admin_transactions(request):
    account_q = request.GET.get('account', '').strip()[:20]
    trans_type = request.GET.get('type', '')
    start_text = request.GET.get('start_date', '').strip()
    end_text = request.GET.get('end_date', '').strip()

    if trans_type not in ('deposit', 'withdrawal', 'sent', 'received'):
        trans_type = ''

    try:
        page = max(int(request.GET.get('page', 1)), 1)
    except ValueError:
        page = 1

    error = None
    start_date = None
    end_date = None

    try:
        if start_text:
            start_date = datetime.strptime(start_text, '%Y-%m-%d').date()
    except ValueError:
        error = 'Invalid start date. Date filters were ignored.'

    try:
        if end_text:
            end_date = datetime.strptime(end_text, '%Y-%m-%d').date()
    except ValueError:
        error = 'Invalid end date. Date filters were ignored.'

    if error:
        start_date = None
        end_date = None
    elif start_date and end_date and start_date > end_date:
        error = 'Start date must not be after end date. Date filters were ignored.'
        start_date = None
        end_date = None

    # Fixed SQL text only; every user-typed value goes in `params`.
    where = "1 = 1"
    params = []

    if account_q:
        where += " AND CAST(t.account_no AS CHAR) LIKE %s"
        params.append('%' + account_q + '%')

    # Stored type values: 0 withdrawal, 1 deposit,
    # 2 or DB = transfer sent, 3 or CR = transfer received
    if trans_type == 'withdrawal':
        where += " AND t.type = '0'"
    elif trans_type == 'deposit':
        where += " AND t.type = '1'"
    elif trans_type == 'sent':
        where += " AND t.type IN ('2', 'DB')"
    elif trans_type == 'received':
        where += " AND t.type IN ('3', 'CR')"

    if start_date:
        where += " AND t.created_at >= %s"
        params.append(datetime.combine(start_date, datetime.min.time()))
    if end_date:
        where += " AND t.created_at < %s"
        params.append(datetime.combine(end_date + timedelta(days=1),
                                       datetime.min.time()))

    filters = {
        'account': account_q,
        'type': trans_type,
        'start_date': start_date.isoformat() if start_date else '',
        'end_date': end_date.isoformat() if end_date else '',
    }
    query_string = urlencode({k: v for k, v in filters.items() if v})

    transactions = []
    total = 0
    total_pages = 1
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)

        cursor.execute(
            "SELECT COUNT(*) AS total FROM transactions t WHERE " + where,
            tuple(params)
        )
        total = cursor.fetchone()['total']

        total_pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
        page = min(page, total_pages)
        offset = (page - 1) * PAGE_SIZE

        cursor.execute(
            """
            SELECT
                t.id,
                COALESCE(NULLIF(t.tid, ''), CAST(t.id AS CHAR)) AS reference,
                t.created_at,
                t.account_no,
                t.beneficiary_acc_no,
                t.trans_amount,
                a.id AS account_id,
                CASE
                    WHEN t.type = '1' THEN 'Deposit'
                    WHEN t.type = '0' THEN 'Withdrawal'
                    WHEN t.type IN ('2', 'DB') THEN 'Transfer Sent'
                    WHEN t.type IN ('3', 'CR') THEN 'Transfer Received'
                    ELSE 'Other'
                END AS type_label
            FROM transactions t
            LEFT JOIN accounts a ON a.account_no = t.account_no
            WHERE """ + where + """
            ORDER BY t.created_at DESC, t.id DESC
            LIMIT %s OFFSET %s
            """,
            tuple(params + [PAGE_SIZE, offset])
        )
        transactions = cursor.fetchall()

    except Exception as e:
        print("Admin Transactions Error:", e)
        error = "Could not load transactions. Please try again."

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return render(request, 'admin_transactions.html', {
        'transactions': transactions,
        'account_q': account_q,
        'trans_type': trans_type,
        'start_date': start_date,
        'end_date': end_date,
        'total': total,
        'page': page,
        'total_pages': total_pages,
        'has_prev': page > 1,
        'has_next': page < total_pages,
        'prev_page': page - 1,
        'next_page': page + 1,
        'query_string': query_string,
        'error': error,
    })
@never_cache
@admin_required
@require_GET
def admin_audit_logs(request):
    account_q = request.GET.get('account', '').strip()[:20]
    action = request.GET.get('action', '')
    outcome = request.GET.get('outcome', '')
    start_text = request.GET.get('start_date', '').strip()
    end_text = request.GET.get('end_date', '').strip()

    if action not in ('freeze', 'unfreeze'):
        action = ''
    if outcome not in ('success', 'failure'):
        outcome = ''

    try:
        page = max(int(request.GET.get('page', 1)), 1)
    except ValueError:
        page = 1

    error = None
    start_date = None
    end_date = None

    try:
        if start_text:
            start_date = datetime.strptime(start_text, '%Y-%m-%d').date()
    except ValueError:
        error = 'Invalid start date. Date filters were ignored.'

    try:
        if end_text:
            end_date = datetime.strptime(end_text, '%Y-%m-%d').date()
    except ValueError:
        error = 'Invalid end date. Date filters were ignored.'

    if error:
        start_date = None
        end_date = None
    elif start_date and end_date and start_date > end_date:
        error = 'Start date must not be after end date. Date filters were ignored.'
        start_date = None
        end_date = None

    # Fixed SQL text only; every user-typed value goes in `params`.
    where = "1 = 1"
    params = []

    if account_q:
        where += " AND CAST(a.account_no AS CHAR) LIKE %s"
        params.append('%' + account_q + '%')
    if action:
        where += " AND l.action = %s"
        params.append(action)
    if outcome:
        where += " AND l.outcome = %s"
        params.append(outcome)
    if start_date:
        where += " AND l.created_at >= %s"
        params.append(datetime.combine(start_date, datetime.min.time()))
    if end_date:
        where += " AND l.created_at < %s"
        params.append(datetime.combine(end_date + timedelta(days=1),
                                       datetime.min.time()))

    # Used by the Next/Previous links so filters are kept
    filters = {
        'account': account_q,
        'action': action,
        'outcome': outcome,
        'start_date': start_date.isoformat() if start_date else '',
        'end_date': end_date.isoformat() if end_date else '',
    }
    query_string = urlencode({k: v for k, v in filters.items() if v})

    logs = []
    total = 0
    total_pages = 1
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM logs l
            LEFT JOIN accounts a ON a.id = l.account_id
            WHERE """ + where,
            tuple(params)
        )
        total = cursor.fetchone()['total']

        total_pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
        page = min(page, total_pages)
        offset = (page - 1) * PAGE_SIZE

        cursor.execute(
            """
            SELECT l.id, l.created_at, l.action, l.reason, l.outcome,
                   l.account_id, a.account_no,
                   adm.name AS admin_name,
                   own.name AS owner_name
            FROM logs l
            LEFT JOIN accounts a ON a.id = l.account_id
            LEFT JOIN users adm ON adm.id = l.user_id
            LEFT JOIN users own ON own.id = a.user_id
            WHERE """ + where + """
            ORDER BY l.created_at DESC, l.id DESC
            LIMIT %s OFFSET %s
            """,
            tuple(params + [PAGE_SIZE, offset])
        )
        logs = cursor.fetchall()

    except Exception as e:
        print("Admin Audit Logs Error:", e)
        error = "Could not load audit logs. Please try again."

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return render(request, 'admin_audit_logs.html', {
        'logs': logs,
        'account_q': account_q,
        'action': action,
        'outcome': outcome,
        'start_date': start_date,
        'end_date': end_date,
        'total': total,
        'page': page,
        'total_pages': total_pages,
        'has_prev': page > 1,
        'has_next': page < total_pages,
        'prev_page': page - 1,
        'next_page': page + 1,
        'query_string': query_string,
        'error': error,
    })
@never_cache
@admin_required
def admin_account_detail(request, account_id):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True, buffered=True)

        cursor.execute("""
            SELECT a.id, a.account_no, a.balance, a.status, a.created_at,
                   u.id AS owner_id, u.name AS owner_name,
                   u.email AS owner_email
            FROM accounts a
            JOIN users u ON u.id = a.user_id
            WHERE a.id = %s
        """, (account_id,))
        account = cursor.fetchone()

        if not account:
            raise Http404("Account not found")

        # Status-change history for this account (read-only)
        cursor.execute("""
            SELECT l.created_at, l.action, l.reason, l.outcome,
                   u.name AS admin_name
            FROM logs l
            LEFT JOIN users u ON u.id = l.user_id
            WHERE l.account_id = %s
            ORDER BY l.created_at DESC, l.id DESC
            LIMIT 20
        """, (account_id,))
        history = cursor.fetchall()

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return render(request, 'admin_account_detail.html', {
        'account': account,
        'history': history,
    })


@never_cache
@admin_required
@require_POST
def admin_account_status(request, account_id):
    action = request.POST.get('action', '')
    reason = request.POST.get('reason', '').strip()
    back = redirect('admin_account_detail', account_id=account_id)

    if action not in ('freeze', 'unfreeze'):
        messages.error(request, 'Invalid action.')
        return back

    if len(reason) < 5 or len(reason) > 255:
        messages.error(request, 'Please enter a reason (5 to 255 characters).')
        return back

    new_status = 0 if action == 'freeze' else 1
    old_status = 1 if action == 'freeze' else 0
    admin_id = request.session['user_id']

    connection = None
    cursor = None
    not_found = False
    success = False

    try:
        connection = get_connection()
        cursor = connection.cursor(buffered=True)

        cursor.execute("SELECT id FROM accounts WHERE id = %s", (account_id,))
        if not cursor.fetchone():
            not_found = True
        else:
            # Only changes the row if it is currently in the expected state.
            cursor.execute("""
                UPDATE accounts
                SET status = %s
                WHERE id = %s AND status = %s
            """, (new_status, account_id, old_status))
            success = cursor.rowcount == 1

            # Status change and audit record are saved together.
            cursor.execute("""
                INSERT INTO logs (user_id, account_id, action, reason, outcome)
                VALUES (%s, %s, %s, %s, %s)
            """, (admin_id, account_id, action, reason,
                  'success' if success else 'failure'))

            connection.commit()

    except Exception as e:
        if connection:
            connection.rollback()
        print("Account Status Error:", e)
        messages.error(
            request,
            'Could not change the account status. Nothing was changed.'
        )
        return back

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    if not_found:
        raise Http404("Account not found")

    if success:
        if action == 'freeze':
            messages.success(request, 'Account frozen successfully.')
        else:
            messages.success(request, 'Account unfrozen successfully.')
    else:
        state = 'frozen' if action == 'freeze' else 'active'
        messages.error(
            request,
            'The account is already ' + state + '. No change was made.'
        )

    return back