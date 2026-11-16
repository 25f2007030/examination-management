from flask import Blueprint ,render_template ,request,url_for,session
from app.models import User

auth_bp=Blueprint('auth',__name__,template_folder='templates')

@auth_bp.route('/',methods=['GET','POST'])
def home():
    if request.method=="POST":
        username=request.form.get('user-name')
        pwd=request.form.get('password')
        user=User.query.filter_by(email=username).first()
        if user:
            if user.password==pwd:
                session['uid']=user.id
                session['role']=user.role
                if  user.role=='Admin':
                    return 'Hi Admin'
                elif  user.role=='Student':
                   return 'hi std'
                elif user.role=='Examiner':
                    return 'Examiner'
                else:
                    return 'Not a vaild role'
            else:
                return "incorrect pass"
        else:
            return "No user found"


    return render_template('login.html')