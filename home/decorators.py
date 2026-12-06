from functools import wraps
from django.shortcuts import redirect
from django.http import HttpResponseForbidden
from database import get_connection


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        user_id = request.session.get('user_id')
        if not user_id:
            return redirect('login')

        # Re-check the role in the database, not only in the session
        conn = get_connection()
        cur = conn.cursor(buffered=True)
        try:
            cur.execute("SELECT role_id FROM users WHERE id = %s", (user_id,))
            row = cur.fetchone()
        finally:
            cur.close()
            conn.close()

        if not row or row[0] != 2:
            return HttpResponseForbidden("Access denied.")

        request.session['role_id'] = row[0]
        return view_func(request, *args, **kwargs)
    return wrapper