from flask import Blueprint ,render_template ,request,url_for,session,redirect
from app.models import User,db
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp=Blueprint('auth',__name__,template_folder='templates')

@auth_bp.route('/',methods=['GET','POST'])
def home():
    if request.method=="POST":
        username=request.form.get('user-name')
        pwd=request.form.get('password')
       
        user=User.query.filter_by(email=username).first()
        if user:
            if check_password_hash(user.password,pwd):
                print("Password correct")
                print("Role:", repr(user.role))

                session['uid']=user.id
                session['role']=user.role
                if  user.role=='Admin':
                    return redirect(url_for('admin.dashboard'))
                elif  user.role=='Student':
                   return redirect(url_for('student.dashboard'))
                elif user.role=='Examiner':
                    return 'Examiner'
                else:
                    return 'Not a vaild role'
            else:
                return "incorrect pass"
        else:
            return "No user found"


    return render_template('login.html')
@auth_bp.route('/register',methods=['GET',"POST"])
def register():
    if request.method=="POST":
        username=request.form.get('user-name')
        pwd=request.form.get('pass')
        ph=generate_password_hash(pwd)
        name=request.form.get('full-name')
        role=request.form.get('user-type')
        phone=request.form.get('phone')
        dept=request.form.get('dept')
        user=User(name=name,email=username,password=ph,role=role)
        db.session.add(user)
        db.session.commit()

    return render_template('register.html')
