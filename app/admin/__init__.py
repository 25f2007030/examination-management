from flask import Blueprint,render_template,request,flash,redirect,url_for
from app.models import User ,Course ,Booking,Examination,ExaminationRubric,ExaminerProfile,ExaminationSlot
from app import db
from datetime import datetime
from werkzeug.security import generate_password_hash
from app.auth.decorators import admin_required
from sqlalchemy.orm import aliased
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
admin_bp=Blueprint('admin',__name__,template_folder='templates')

@admin_bp.route('/dash')
@admin_required
def dashboard():
    students=User.query.filter_by(role='Student').all()
    examiners=User.query.filter_by(role='Examiner').all()
    exams=Examination.query.all()
    courses=Course.query.filter_by(is_active=True).all()
    slots=ExaminationSlot.query.all()
    bookings=Booking.query.filter_by(status='Booked').all()
    return render_template('dashboard.html' ,examiners=examiners,students=students,exams=exams,courses=courses,slots=slots,bookings=bookings)


@admin_bp.route('/courses')
@admin_required
def courses():
    courses=Course.query.all()
    
    return render_template('courses.html',courses=courses)


@admin_bp.route('/create',methods=["GET","POST"])
@admin_required
def create_course():
    if request.method=="POST":
        name=request.form.get("name")
        code=request.form.get("course_code")
        description=request.form.get('description')
        existing=Course.query.filter_by(course_code=code).first()
        if existing :
            flash('Course code already exists ','danger')
            return redirect(url_for('admin.courses'))
        course=Course(name=name,course_code=code,description=description)
        db.session.add(course)
        db.session.commit()
        flash('Course Created Successfully','success' )
        return redirect(url_for('admin.courses'))

    return render_template('create_course.html')


@admin_bp.route('/exams')
@admin_required
def exams():
    search=request.args.get('search','')
    query=Examination.query
    if search:
        query=query.filter(Examination.title.ilike(f'%{search}%')|
                           Examination.course.has(
                               Course.name.ilike(f'%{search}%')))

    exams=query.all()
    return render_template('examinations.html',exams=exams)


@admin_bp.route('/createexam',methods=['POST',"GET"])
@admin_required
def create_exam():
    if request.method=="POST":
        cid=request.form.get('course_id')
        title=request.form.get('title')
        exam_type=request.form.get('type')
        description=request.form.get('description')
        duration=request.form.get('duration')
        status=request.form.get('status')
        allowed_statuses = ['Draft', 'Active', 'Inactive']

        if status not in allowed_statuses:
            flash('Invalid examination status', 'danger')
            return redirect(url_for('admin.create_exam'))
        total_marks=request.form.get('total_marks')
        scsd=request.form.get('sc_sd')
        d1=datetime.strptime(scsd,'%Y-%m-%d').date()
        sced=request.form.get('sc_ed') 
        d2=datetime.strptime(sced,'%Y-%m-%d').date()
        sbsd=request.form.get('sb_sd') 
        d3=datetime.strptime(sbsd,'%Y-%m-%d').date()
        sbed=request.form.get('sb_ed')
        d4=datetime.strptime(sbed,'%Y-%m-%d').date()
        existing_exam=Examination.query.filter_by(course_id=cid,title=title).first()
        if existing_exam:
            flash('This Exam for the selected course already exists','danger')
            return redirect(url_for('admin.exams'))
        if d1<=d2 and  d2<=d3 and d3<=d4:
            exam=Examination(course_id=cid,title=title,exam_type=exam_type,description=description,duration=duration,total_marks=total_marks,sc_sd=d1,sc_ed=d2,sb_sd=d3,sb_ed=d4,status=status)
            db.session.add(exam)
            db.session.commit()
            flash("EXAM CREATED SYCCESSFULLY",'success')
            return redirect(url_for('admin.exams'))
        else:
            flash("INVALID TIMELINE",'danger')
            return redirect(url_for('admin.create_exam'))            
    courses=Course.query.filter_by(is_active=True).all()
    return render_template('cr_exam.html',courses=courses)

@admin_bp.route('/edit/exam/<int:eid>', methods=['GET', 'POST'])
@admin_required
def edit_exam(eid):
    exam = Examination.query.get_or_404(eid)

    if request.method == 'POST':

        if exam.status in ['Completed', 'Cancelled']:
            flash('Completed or Cancelled examinations cannot be edited.', 'danger')
            return redirect(url_for('admin.exams'))

        status = request.form.get('status')

        allowed_statuses = ['Draft', 'Active', 'Inactive', 'Completed', 'Cancelled']

        if status not in allowed_statuses:
            flash('Invalid examination status.', 'danger')
            return redirect(url_for('admin.edit_exam', eid=eid))
        if status != 'Active':
            exam.slot_creation_open = False
            exam.booking_open = False

       
        try:
            sc_sd = datetime.strptime(request.form.get('scsd'), '%Y-%m-%d').date()
            sc_ed = datetime.strptime(request.form.get('sced'), '%Y-%m-%d').date()
            sb_sd = datetime.strptime(request.form.get('sbsd'), '%Y-%m-%d').date()
            sb_ed = datetime.strptime(request.form.get('sbed'), '%Y-%m-%d').date()

            if not (sc_sd <= sc_ed <= sb_sd <= sb_ed):
                flash('Invalid examination date sequence.', 'danger')
                return redirect(url_for('admin.edit_exam', eid=eid))

            exam.description = request.form.get('des')
            exam.duration = int(request.form.get('duration'))
            exam.sc_sd = sc_sd
            exam.sc_ed = sc_ed
            exam.sb_sd = sb_sd
            exam.sb_ed = sb_ed
            exam.total_marks = int(request.form.get('marks'))
            exam.status = status
            

            db.session.commit()

            flash('Examination updated successfully.', 'success')
            return redirect(url_for('admin.exams'))

        except ValueError:
            db.session.rollback()
            flash('Please enter valid dates and numbers.', 'danger')
            return redirect(url_for('admin.edit_exam', eid=eid))

    return render_template('edit_exam.html', exam=exam)




@admin_bp.route('/toogle/exam_slot/<int:eid>',methods=['POST'])
@admin_required
def toogle_slot(eid):
    exam=Examination.query.get_or_404(eid)
    if exam.status in ['Completed', 'Cancelled']:
        flash('Cannot modify a completed or cancelled examination.', 'danger')
        return redirect(url_for('admin.exams'))
    exam.slot_creation_open=not exam.slot_creation_open
    db.session.commit()
    flash('Status Changed','success')
    return redirect(url_for('admin.exams'))

@admin_bp.route('/toogle/booking/<int:eid>',methods=['POST'])
@admin_required
def toogle_booking(eid):
    exam=Examination.query.get_or_404(eid)
    if exam.status in ['Completed', 'Cancelled']:
            flash('Cannot modify a completed or cancelled examination.', 'danger')
            return redirect(url_for('admin.exams'))
    exam.booking_open=not exam.booking_open
    db.session.commit()
    flash('Status Changed','success')
    return redirect(url_for('admin.exams'))






@admin_bp.route('/exams/delete/<int:eid>',methods=['POST'])
@admin_required
def del_exam(eid):
    exam=Examination.query.get_or_404(eid)
    bookings = Booking.query.join(ExaminationSlot).filter(
        ExaminationSlot.examination_id == eid
    ).first()

    if bookings:
        flash('This examination has bookings!Exam cannot be deleted','danger')
        return redirect(url_for('admin.exams'))
    #SqlAlchemy will handle everything with on delete cascade
    db.session.delete(exam)
    db.session.commit()
    flash("Examination and all related records delted successfully",'success')
    return redirect(url_for('admin.exams'))

@admin_bp.route('/exams/assign/<int:eid>',methods=["GET","POST"])
@admin_required
def assign_examiners(eid):
    exam=Examination.query.get_or_404(eid)
    examiners=db.session.query(ExaminerProfile,User).join(
        User,ExaminerProfile.examiner_id==User.id).filter(
            ExaminerProfile.is_active==True ,ExaminerProfile.is_approved==True).all()
    if request.method=="POST":
        selected_ids=request.form.getlist('examiners',type=int)
        selected_examiners=ExaminerProfile.query.filter(ExaminerProfile.id.in_(selected_ids),
                        ExaminerProfile.is_approved==True,ExaminerProfile.is_active==True).all()
       
        exam.assigned_examiners=selected_examiners
        db.session.commit()
        flash('Examiners assigned successfully', 'success')
        return redirect(url_for('admin.exams'))
    return render_template('assign_examiners.html',exam=exam, examiners=examiners)







@admin_bp.route('/cedit/<int:cid>',methods=["GET","POST"])
@admin_required
def cedit(cid):
    course=Course.query.get_or_404(cid)

    if request.method=="POST":
        des=request.form.get("des")
        isactive=request.form.get('isactive')
        if isactive not in ['True', 'False']:
            flash('Invalid status', 'danger')
            return redirect(url_for('admin.cedit', cid=cid))
        course.description=des
        course.is_active=(isactive=="True")
        db.session.commit()
        flash('Course Updated Successfully', 'success')
        return redirect(url_for('admin.courses'))
    return render_template('cedit.html',course=course)


@admin_bp.route('/delete/<int:cid>',methods=['POST'])
@admin_required
def cdelete(cid):
    course=Course.query.get_or_404(cid)
    exams=Examination.query.filter_by(course_id=cid).all()
    for exam in exams:
        db.session.delete(exam)
   
    db.session.delete(course)
    db.session.commit()
    flash('Course and all related examinations deleted successfully','success')
    return redirect(url_for('admin.courses'))


@admin_bp.route('/rubrics/<int:eid>')
@admin_required
def rubrics(eid):
    exam=Examination.query.get_or_404(eid)
    cid=exam.course_id
    course=Course.query.get(cid)
    rubrics=ExaminationRubric.query.filter_by(examination_id=eid).all()
    return render_template('rubric.html',exam=exam,rubrics=rubrics,course=course)


@admin_bp.route('/rubrics/create/<int:eid>',methods=["GET","POST"])
@admin_required
def create_rubric(eid):
    exam=Examination.query.get_or_404(eid)
    if request.method=="POST":
        criterion=request.form.get('criterion')
        description=request.form.get('description')
        max_marks=request.form.get('mm',type=int)
        existing_marks = db.session.query(
            db.func.sum(ExaminationRubric.max_marks)
            ).filter_by(examination_id=eid).scalar() or 0

        if existing_marks + max_marks > exam.total_marks:
            flash('Rubric marks exceed examination total marks', 'danger')
            return redirect(url_for('admin.create_rubric', eid=eid))
        rubric=ExaminationRubric(examination_id=eid ,criterion=criterion,description=description,max_marks=max_marks)
        db.session.add(rubric)
        db.session.commit()
        flash("Rubric Created Successfully",'success')
        return redirect(url_for('admin.rubrics',eid=eid))
    return render_template('cr_rubric.html',exam=exam)


@admin_bp.route('/delete/rubric/<int:rid>',methods=["POST"])
@admin_required
def delete_rubric(rid):
    rubric=ExaminationRubric.query.get_or_404(rid)
    db.session.delete(rubric)
    db.session.commit()
    return redirect(url_for('admin.rubrics',eid=rubric.examination_id))





@admin_bp.route('/examiners')
@admin_required
def examiners():
    
    query = db.session.query(User, ExaminerProfile).outerjoin(ExaminerProfile,
            User.id == ExaminerProfile.examiner_id
                ).filter(User.role == 'Examiner')
    search=request.args.get('search','')
    if search:
        query=query.filter(
                User.name.ilike(f'%{search}%')
                
            )
    examiners=query.all()
    return render_template('examiners.html',examiners=examiners)


@admin_bp.route('/examiners/create',methods=["GET","POST"])
@admin_required
def create_examiner():
    if request.method=='POST':
        name=request.form.get('name')
        email=request.form.get('email')
        pwd=request.form.get('pwd')
        ph=generate_password_hash(pwd)
        qualification=request.form.get('qua')
        specialization=request.form.get('spe')
        is_approved=request.form.get('is_approved')=="True"
        is_active=request.form.get('is_active')=="True"
        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash('An account with this email already exists.', 'danger')
            return redirect(url_for('admin.create_examiner'))
        user=User(name=name, email=email,password=ph,role='Examiner')
        db.session.add(user)
        db.session.flush()
        uid=user.id
        examiner=ExaminerProfile(examiner_id=uid,qualification=qualification,specialization=specialization,is_active=is_active,is_approved=is_approved)
        db.session.add(examiner)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash('This email is already registered.', 'danger')
            return redirect(url_for('admin.create_examiner'))
        flash('Examiner created successfully.', 'success')
        return redirect(url_for('admin.examiners'))    
        
    return render_template('cr_examiner.html')


@admin_bp.route('/examiners/approval/<int:uid>',methods=["POST"])
@admin_required
def toogle_approval(uid):
    examiner=ExaminerProfile.query.filter_by(examiner_id=uid).first_or_404()
    examiner.is_approved=not examiner.is_approved
    db.session.commit()
    flash("Examiner approval status updated successfully",'success')
    return redirect(url_for('admin.examiners'))


@admin_bp.route('/examiners/status/<int:uid>',methods=["POST"])
@admin_required
def toogle_status(uid):
    examiner=ExaminerProfile.query.filter_by(examiner_id=uid).first_or_404()
    examiner.is_active=not examiner.is_active
    db.session.commit()
    flash("Examiner status updated successfully",'success')
    return redirect(url_for('admin.examiners'))

@admin_bp.route('/students')
@admin_required
def students():
    search=request.args.get('search','')
    query=User.query.filter_by(role="Student")
    if search:
        if search.isdigit():
            query = query.filter(
                (User.name.ilike(f'%{search}%')) |
                (User.id == int(search))
            )
        else:
            query = query.filter(
                User.name.ilike(f'%{search}%')
            )

    students = query.all()

    return render_template(
        'students.html',
        students=students,
        search=search
    )
@admin_bp.route('/slots')
@admin_required
def slots():
    slots=db.session.query(ExaminationSlot,Examination,User).join(
        Examination,ExaminationSlot.examination_id==Examination.id).join(
            User,ExaminationSlot.examiner_id==User.id).all()
    return render_template('slots.html',slots=slots)
@admin_bp.route('/bookings')
@admin_required
def bookings():
    Student =aliased(User)
    Examiner=aliased(User)
    search=request.args.get('search',"").strip()
    bookings = db.session.query(
            Booking, Student, ExaminationSlot, Examination, Examiner
            ).join(
                Student, Booking.student_id == Student.id
            ).join(
                ExaminationSlot, Booking.slot_id == ExaminationSlot.id
            ).join(
                Examination, ExaminationSlot.examination_id == Examination.id
            ).join(
                Examiner , ExaminationSlot.examiner_id==Examiner.id
                ).filter(Booking.status=='Booked')

    if search:
        bookings=bookings.filter(or_( Student.name.ilike(f'%{search}%'),
                    Examiner.name.ilike(f'%{search}%'),
                Examination.title.ilike(f'%{search}%')
            )
        )

    bookings=bookings.all()

    return render_template('bookings.html',bookings=bookings,search=search)

@admin_bp.route('/bookings/history')
@admin_required
def booking_history():
    Student =aliased(User)
    Examiner=aliased(User)
    search=request.args.get('search',"").strip()
    bookings = db.session.query(
            Booking, Student, ExaminationSlot, Examination, Examiner
            ).join(
                Student, Booking.student_id == Student.id
            ).join(
                ExaminationSlot, Booking.slot_id == ExaminationSlot.id
            ).join(
                Examination, ExaminationSlot.examination_id == Examination.id
            ).join(
                Examiner , ExaminationSlot.examiner_id==Examiner.id
                ).filter(Booking.status.in_(['Completed','Cancelled']))
    if search:
            bookings=bookings.filter(or_( Student.name.ilike(f'%{search}%'),
                        Examiner.name.ilike(f'%{search}%'),
                    Examination.title.ilike(f'%{search}%')
                )
            )
    
    bookings=bookings.all()
    return render_template('book_history.html',bookings=bookings,search=search)




@admin_bp.route('slot/bookings/<int:sid>')
@admin_required
def slot_booking(sid):
    slot=ExaminationSlot.query.get_or_404(sid)
    bookings=slot.bookings
    return render_template('slot_bookings.html',bookings=bookings)


@admin_bp.route('/delete/student/<int:uid>',methods=['POST'])
@admin_required
def delete_student(uid):
    student=User.query.get_or_404(uid)
    db.session.delete(student)
    db.session.commit()
    return redirect(url_for('admin.students'))
