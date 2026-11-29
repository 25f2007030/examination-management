from flask import Blueprint,redirect,render_template,session
from app.auth.decorators import student_required
from app.models import User

student_bp=Blueprint('student',__name__,template_folder='templates')
@student_bp.route('/std_dash')
@student_required
def dashboard():
    student=User.query.get_or_404(session['uid'])
    return render_template('student/dashboard.html',student=student)