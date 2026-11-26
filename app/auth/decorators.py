from functools import wraps
from flask import redirect , url_for,session,flash

def login_required(func):
    @wraps(func)
    def wrapper(*args,**kwargs):
        if 'uid' not in session:
            flash("Please Login First",'warning')
            return redirect(url_for('auth.login'))

        return func(*args, **kwargs)
    return wrapper

def role_required(role):
    def decorator(func):
        @wraps(func)
        def wrapper(*args,**kwargs):
            if 'uid' not in session:
                flash('Please login first.', 'warning')
                return redirect(url_for('auth.login'))
            print("Session role:", session.get('role'))
            print("Required role:", role)
            if session.get('role') != role:
                flash('You are not authorized to access this page.', 'danger')
                return redirect(url_for('auth.login'))

            return func(*args, **kwargs)

        return wrapper
    return decorator


admin_required = role_required('Admin')
student_required = role_required('Student')
examiner_required = role_required('Examiner')