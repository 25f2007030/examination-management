from flask import Blueprint ,render_template ,request,url_for,session,redirect,flash
from app.models import User,db,ExaminerProfile
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp=Blueprint('auth',__name__,template_folder='templates')
@auth_bp.route('/')
def home():
    if 'uid' not in session:
        return redirect(url_for('auth.login'))
    if session['role']=='Admin':
        return redirect(url_for('admin.dashboard'))
    elif session['role']=='Student':
        return redirect(url_for('student.dashboard'))
    elif session['role']=='Examiner':
        return redirect(url_for('examiner.dashboard'))
    session.clear()
    return redirect(url_for('auth.login'))
@auth_bp.route('/login',methods=['GET','POST'])
def login():
    if request.method=="POST":
        username=request.form.get('user-name')
        pwd=request.form.get('password')
       
        user=User.query.filter_by(email=username).first()
        
        if user:
            if check_password_hash(user.password,pwd):
                
                if user.role=='Examiner':
                    examiner=ExaminerProfile.query.filter_by(examiner_id=user.id).first()
                    if  not examiner or not examiner.is_active or not examiner.is_approved:
                        
                        flash('Examiner Not Approved Yet','danger')
                        return redirect(url_for('auth.home'))
                
                session['uid']=user.id
                session['role']=user.role
                print("Login role:", session.get('role'))
                flash('Login Successfull','success')
                                
                if  user.role=='Admin':
                    return redirect(url_for('admin.dashboard'))
                            
                elif  user.role=='Student':
                    return redirect(url_for('student.dashboard'))
                elif user.role=="Examiner":
                    return redirect(url_for('examiner.dashboard'))
            else:

                flash('Incorrect Email or Password','danger')
                return redirect(url_for('auth.login'))
        else:
            flash('Not a valid user','danger')
            return redirect(url_for('auth.login'))


    return render_template('login.html')
@auth_bp.route('/register',methods=['GET',"POST"])
def register():

    if request.method=="POST":
        try:
            username=request.form.get('user-name')
            pwd=request.form.get('pass')
            ph=generate_password_hash(pwd)
            name=request.form.get('full-name')
            role=request.form.get('user-type')
            
            user=User(name=name,email=username,password=ph,role=role)

            
            db.session.add(user)
            db.session.flush()
            uid=user.id
            if role=="Examiner":
                qualification=request.form.get('qualification')
                specialization=request.form.get('specialization')
                examiner=ExaminerProfile(examiner_id=uid,qualification=qualification,specialization=specialization)
                db.session.add(examiner)
                message='Examiner Registered Successfully'
                
            else:
                message= 'Student Registered Successfully'
                
            db.session.commit()
            flash(message,'success')
            return redirect(url_for('auth.home'))
        except Exception as e:
            db.session.rollback()
            print(e)
            flash('Registration failed. Please try again.', 'danger')

    return render_template('register.html')

@auth_bp.route('/logout',methods=['POST'])
def logout():
    session.clear();
    flash('Logout Successfull')
    return redirect(url_for('auth.home'))
