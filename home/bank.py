
import mysql.connector
import random
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="mini_bank" 
)
def get_connection():
    return db
from database import get_connection


def create_user(
    name,
    email,
    phone_number,
    address,
    hashed_password
):

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(
            buffered=True
        )

        cursor.execute(
            """
            SELECT id
            FROM users
            WHERE email = %s
            """,
            (email,)
        )

        if cursor.fetchone():

            return {
                'success': False,
                'message': 'This email is already registered.'
            }

        cursor.execute(
            """
            SELECT id
            FROM users
            WHERE phone_number = %s
            """,
            (phone_number,)
        )

        if cursor.fetchone():

            return {
                'success': False,
                'message':
                    'This phone number is already registered.'
            }



        cursor.execute(
            """
            INSERT INTO users
            (
                Name,
                email,
                phone_number,
                address,
                password
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                name,
                email,
                phone_number,
                address,
                hashed_password
            )
        )


        user_id = cursor.lastrowid

        connection.commit()


        return {
            'success': True,
            'user_id': user_id
        }


    except Exception:

        if connection:

            connection.rollback()

        return {
            'success': False,
            'message':
                'Registration failed. Please try again.'
        }


    finally:

        if cursor:

            cursor.close()

        if connection:

            connection.close()
def create_account():
    user_id = int(input("Enter your User ID: "))
    account_number = random.randint(10000000, 99999999)
    cursor = db.cursor()
    query = "INSERT INTO accounts (account_no, balance, user_id) VALUES (%s, %s, %s)"
    values = (account_number, 0, user_id)
    cursor.execute(query, values)
    db.commit()
    print("Account created successfully!")
    print("Your Account Number is:", account_number)
    cursor.close()
def check_balance(account_number):
    cursor = db.cursor()  
    cursor.execute("SELECT users.name, accounts.balance FROM accounts JOIN users ON accounts.user_id = users.id WHERE accounts.account_no = %s", (account_number,))
    account = cursor.fetchone()
    cursor.close()
    if account is None:
        return None
    name, balance = account
    return name, balance
def deposit(account_number, amount):
    cursor = db.cursor()
    cursor.execute("SELECT balance FROM accounts WHERE account_no = %s", (account_number,))
    account = cursor.fetchone()
    if account is None:
        return "Account not found!"
    if amount <= 0:
        return "Amount must be greater than 0!"
    cursor.execute("UPDATE accounts SET balance = balance + %s WHERE account_no = %s", (amount, account_number))
    # FIX: trans_amount, account_no
    cursor.execute("INSERT INTO transactions (account_no, trans_amount, type) VALUES (%s, %s, %s)", (account_number, amount, "deposit"))
    db.commit()
    cursor.close()
    return "Deposit successful!"
def withdraw(account_number, amount):
    cursor = db.cursor()
    cursor.execute("SELECT balance FROM accounts WHERE account_no = %s", (account_number,))
    account = cursor.fetchone()
    if account is None:
        return "Account not found!"
    balance = account[0]
    if amount <= 0:
        return "Amount must be greater than 0!"
    if amount > balance:
        return "Insufficient balance!"
    cursor.execute("UPDATE accounts SET balance = balance - %s WHERE account_no = %s", (amount, account_number))
    cursor.execute("INSERT INTO transactions (account_no, trans_amount, type) VALUES (%s, %s, %s)", (account_number, amount, "withdraw"))
    db.commit()
    cursor.close()
    return "Withdrawal successful!"
def transfer_money(sender, receiver, amount):
    cursor = db.cursor()
    cursor.execute("SELECT balance FROM accounts WHERE account_no = %s", (sender,))
    sender_account = cursor.fetchone()
    if sender_account is None:
        return "Sender account not found!"
    cursor.execute("SELECT * FROM accounts WHERE account_no = %s", (receiver,))
    receiver_account = cursor.fetchone()
    if receiver_account is None:
        return "Receiver account not found!"
    sender_balance = sender_account[0]
    if amount <= 0:
        return "Amount must be greater than 0!"
    if amount > sender_balance:
        return "Insufficient balance!"
    cursor.execute("UPDATE accounts SET balance = balance - %s WHERE account_no = %s", (amount, sender))
    cursor.execute("UPDATE accounts SET balance = balance + %s WHERE account_no = %s", (amount, receiver))
    cursor.execute("INSERT INTO transactions (account_no, trans_amount, type, beneficiary_acc_no) VALUES (%s, %s, %s, %s)", (sender, amount, "transfer", receiver))
    cursor.execute("INSERT INTO transactions (account_no, trans_amount, type, beneficiary_acc_no) VALUES (%s, %s, %s, %s)", (receiver, amount, "transfer", sender))
    db.commit()
    cursor.close()
    return "Transfer successful!"
def transaction_history(account_number):
    cursor = db.cursor()
    cursor.execute(
        "SELECT trans_amount, type, created_at FROM transactions WHERE account_no = %s OR beneficiary_acc_no = %s ORDER BY created_at DESC", 
        (account_number, account_number)
    )
    transactions = cursor.fetchall()
    cursor.close()
    return transactions
def check_account(account_number):
    cursor = db.cursor()
    cursor.execute("SELECT users.name FROM accounts JOIN users ON accounts.user_id = users.id WHERE account_no = %s", (account_number,))
    row = cursor.fetchone()
    cursor.close()
    if row:
        return row[0]
    return None
def add_beneficiary(owner_acc_no, ben_acc_no):
    cursor = db.cursor()
    if str(owner_acc_no) == str(ben_acc_no):
        cursor.close()
        return "You cannot add your own account"
    cursor.execute("SELECT account_no FROM accounts WHERE account_no = %s", (ben_acc_no,))
    if not cursor.fetchone():
        cursor.close()
        return "Receiver account does not exist"
    cursor.execute("SELECT * FROM beneficiaries WHERE account_no = %s AND beneficiary_acc_no = %s", (owner_acc_no, ben_acc_no))
    if cursor.fetchone():
        cursor.close()
        return "Already Added"
    cursor.execute("INSERT INTO beneficiaries (account_no, beneficiary_acc_no) VALUES (%s, %s)", (owner_acc_no, ben_acc_no))
    db.commit()
    cursor.close()
    return "Beneficiary Added"
def get_beneficiaries(owner_acc_no):
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT beneficiary_acc_no FROM beneficiaries WHERE account_no = %s ORDER BY id DESC", (owner_acc_no,))
    data = cursor.fetchall()
    cursor.close()
    return data
