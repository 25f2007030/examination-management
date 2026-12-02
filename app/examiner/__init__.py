from flask import Blueprint
from app.auth.decorators import examiner_required
from flask import request, render_template,redirect,url_for,flash,session
from app.models import User,ExaminerProfile,Examination,exam_examiner,ExaminationSlot
from datetime import datetime,date,time
from app import db


examiner_bp=Blueprint('examiner',__name__,template_folder='templates')

@examiner_bp.route('/dash')
@examiner_required
def dashboard():
    examiner=User.query.get_or_404(session['uid'])
    profile=ExaminerProfile.query.filter_by(examiner_id=examiner.id).first_or_404()
    slots=ExaminationSlot.query.filter_by(examiner_id=session['uid']).all()
    exams=profile.assigned_examinations
    return render_template('examiner/dashboard.html',examiner=examiner,exams=exams, slots=slots)

@examiner_bp.route('/view')
@examiner_required
def view():
    eid=session['uid']
    examiner=db.session.query(User,ExaminerProfile).join(
        ExaminerProfile,User.id==ExaminerProfile.examiner_id).filter(User.id==eid).first()
    return render_template('examiner/examiner.html',examiner=examiner)


@examiner_bp.route('/update',methods=['GET','POST'])
@examiner_required
def update():
    eid=session['uid']
    examiner=db.session.query(User,ExaminerProfile).join(
            ExaminerProfile,User.id==ExaminerProfile.examiner_id).filter(User.id==eid).first()
    if request.method=="POST":
        examiner[0].email=request.form.get('email')
        examiner[1].qualification=request.form.get('qua')
        examiner[1].specialization=request.form.get('spe')
        examiner[1].is_active=request.form.get('status')=='True'
        db.session.commit()
        return redirect('/examiner/dash')

    return render_template('examiner/update_examiner.html',examiner=examiner)




@examiner_bp.route('/assigned_exams')
@examiner_required
def assigned_exams():
    user=User.query.get_or_404(session['uid'])
    profile=ExaminerProfile.query.filter_by(examiner_id=user.id).first_or_404()
    
    exams=profile.assigned_examinations
    return render_template('examiner/assigned_exams.html',exams=exams)


@examiner_bp.route('/create_slots/<int:eid>',methods=['GET','POST'])
@examiner_required
def create_slots(eid):
    exam=Examination.query.get_or_404(eid)
    profile = ExaminerProfile.query.filter_by(
                examiner_id=session['uid']
            ).first_or_404()

    if profile not in exam.assigned_examiners:
        flash('You are not assigned to this examination.', 'danger')
        return redirect(url_for('examiner.assigned_exams'))
    today=date.today()
    print(today)
    if not (exam.sc_sd<=today<=exam.sc_ed):
        flash('Slot creation is currently closed','danger')
        return redirect(url_for('examiner.assigned_exams'))
    if request.method=='POST':
        slot_date=request.form.get('date')
        d=datetime.strptime(slot_date,'%Y-%m-%d').date()
        stime=time.fromisoformat(request.form.get('stime'))
        etime= time.fromisoformat(request.form.get('etime'))
        capacity=int(request.form.get('capacity'))
        if stime >= etime:
            flash('End time must be later than start time.', 'danger')
            return redirect(url_for('examiner.create_slots', eid=eid))
        
        if not (exam.sc_sd <= today <= exam.sc_ed):
            flash('Selected date is outside the permitted slot creation period.', 'danger')
            return redirect(url_for('examiner.create_slots', eid=eid))
        if d< exam.sb_ed:
            flash("Exam cannot be scheduled before end of booking  ",'danger')
            return redirect(url_for('examiner.create_slots',eid=exam.id))
        slot=ExaminationSlot(examination_id=eid,examiner_id=session['uid'],date=d,start_time=stime,end_time=etime,capacity=capacity)
        db.session.add(slot)
        db.session.commit()
        return redirect(url_for('examiner.assigned_exams'))

    return render_template('examiner/create_slots.html',exam=exam)



@examiner_bp.route('/allslots')
@examiner_required
def all_slots():
    eslots=db.session.query(ExaminationSlot,Examination).join(
        Examination,Examination.id==ExaminationSlot.examination_id).filter(
            ExaminationSlot.examiner_id==session['uid']).all()



    return render_template('examiner/all_slots.html', eslots=eslots)


@examiner_bp.route('/slot/delete/<int:sid>',methods=['POST'])
@examiner_required
def delete_slot(sid):
    slot=ExaminationSlot.query.get_or_404(sid)
    t=date.today()
    if slot.examination.sb_sd<=t<=slot.examination.sb_ed:
        flash('Slot Booking has started, cannot delete slots now','danger')
        return redirect('examiner.all_slots')
    db.session.delete(slot)
    db.session.commit()
    return redirect(url_for('examiner.all_slots'))


@examiner_bp.route('/edit/slot/<int:sid>',methods=['GET',"POST"])
@examiner_required
def edit_slot(sid):
    slot=ExaminationSlot.query.get_or_404(sid)
    t=date.today()
    if slot.examination.sb_sd<=t<=slot.examination.sb_ed:
        flash('Slot Booking has started, cannot delete slots now','danger')
        return redirect(url_for('examiner.all_slots'))
    if request.method=="POST":
        slot.date=request.form.get('date')
        slot.start_time=request.form.get('st')
        slot.end_time=request.form.get('et')
        slot.capacity=request.form.get('capacity')
        db.session.commit()
        return redirect(url_for('examiner.all_slots'))
    return render_template('examiner/edit_slot.html',slot=slot)