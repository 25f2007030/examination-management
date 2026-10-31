from flask import Blueprint ,render_template 

auth_bp=Blueprint('auth')

@auth_bp.route('/')
def home():
    return render_template('lofi')