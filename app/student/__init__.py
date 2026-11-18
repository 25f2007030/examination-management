from flask import Blueprint

student_bp=Blueprint('student',__name__,template_folder='template')
@student_bp.route('/std_dash')
def dashboard():
    return "student dash"