from flask import Blueprint
from app.auth.decorators import examiner_required
from flask import request, render_template,redirect,url_for,flash,session
from app.models import User,ExaminerProfile,Examination



examiner_bp=Blueprint('examiner',__name__,template_folder='templates')

@examiner_bp.route('/dash')
@examiner_required
def dashboard():
    examiner=User.query.get_or_404(session['uid'])
    profile=ExaminerProfile.query.filter_by(examiner_id=examiner.id).first_or_404()
    exams=profile.assigned_examinations
    return render_template('examiner/dashboard.html',examiner=examiner,exams=exams)