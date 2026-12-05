from flask import Blueprint,abort
from app.auth.decorators import examiner_required
from flask import request, render_template,redirect,url_for,flash,session
from app.models import User,ExaminerProfile,Examination,exam_examiner,ExaminationSlot,StudentEvaluation,Booking,EvaluationDetail
from datetime import datetime,date,time
from app import db
import math

examiner_bp=Blueprint('examiner',__name__,template_folder='templates')

@examiner_bp.route('/dash')
@examiner_required
def dashboard():
    examiner=User.query.get_or_404(session['uid'])
    profile=ExaminerProfile.query.filter_by(examiner_id=examiner.id).first_or_404()
    slots=ExaminationSlot.query.filter_by(examiner_id=session['uid']).all()
    exams=profile.assigned_examinations
    pe = Booking.query.join(ExaminationSlot,Booking.slot_id == ExaminationSlot.id).filter(
        ExaminationSlot.examiner_id == examiner.id,Booking.status == 'Completed',
            ~Booking.evaluation.has()
        ).all()
    ce = StudentEvaluation.query.filter_by(
        examiner_id=examiner.id,
        status='Submitted'
    ).all()

    return render_template('examiner/dashboard.html',examiner=examiner,exams=exams, slots=slots,ce=ce,pe=pe)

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
    today=date.today()
    if profile not in exam.assigned_examiners:
        flash('You are not assigned to this examination.', 'danger')
        return redirect(url_for('examiner.assigned_exams'))
    
    if exam.status!='Active' or  not exam.course.is_active:
        flash('Exam Inactive.', 'danger')
        return redirect(url_for('examiner.assigned_exams'))
    if not exam.slot_creation_open:
        flash('Slot Creation Closed.', 'danger')
        return redirect(url_for('examiner.assigned_exams'))
    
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
        flash('New Slot Created Successfully','success')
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
    if slot.examiner_id != session['uid']:
        abort(403)
    if slot.examination.sb_sd<=t<=slot.examination.sb_ed:
        flash('Slot Booking has started, cannot delete slots now','danger')
        return redirect(url_for('examiner.all_slots'))
    if slot.bookings:
        flash('Cannot delete a slot with existing bookings', 'danger')
        return redirect(url_for('examiner.all_slots'))
    db.session.delete(slot)
    db.session.commit()
    return redirect(url_for('examiner.all_slots'))


@examiner_bp.route('/edit/slot/<int:sid>',methods=['GET',"POST"])
@examiner_required
def edit_slot(sid):
    slot=ExaminationSlot.query.get_or_404(sid)
    t=date.today()
    if slot.examiner_id != session['uid']:
        abort(403)
    if slot.examination.sb_sd<=t<=slot.examination.sb_ed:
        flash('Slot Booking has started, cannot edit slots now','danger')
        return redirect(url_for('examiner.all_slots'))
    if request.method=="POST":
        slot.date=datetime.strptime(request.form.get('date'),'%Y-%m-%d').date()
        slot.start_time=time.fromisoformat(request.form.get('st'))
        slot.end_time=time.fromisoformat(request.form.get('et'))
        slot.capacity=int(request.form.get('capacity'))
        db.session.commit()
        return redirect(url_for('examiner.all_slots'))
    return render_template('examiner/edit_slot.html',slot=slot)

@examiner_bp.route('/bookings')
@examiner_required
def view_bookings():
    
    bookings = Booking.query.join(ExaminationSlot,
        Booking.slot_id == ExaminationSlot.id
    ).filter(
        ExaminationSlot.examiner_id == session['uid']
    ).all()

    return render_template('examiner/bookings.html',bookings=bookings)

@examiner_bp.route('/complete/booking/<int:bid>',methods=['POST'])
@examiner_required
def complete_booking(bid):
    booking=Booking.query.get_or_404(bid)
    if booking.slot.examiner_id!=session['uid']:
        abort(403)
    if booking.status!='Booked':
        flash('This booking cannot be completed.', 'danger')
        return redirect(url_for('examiner.view_bookings'))
    booking.status = 'Completed'
    db.session.commit()

    flash('Booking marked as completed.', 'success')

    return redirect(url_for('examiner.view_bookings'))

@examiner_bp.route('/pending/evaluations')
@examiner_required
def pending_evaluations():
    pe = Booking.query.join(
        ExaminationSlot,
        Booking.slot_id == ExaminationSlot.id
    ).filter(
        ExaminationSlot.examiner_id == session['uid'],
        Booking.status == 'Completed',
        ~Booking.evaluation.has()
    ).all()
    return render_template(
        'examiner/pending_evaluations.html',
        pe=pe
    )


@examiner_bp.route('/evaluate/<int:bid>',methods=['POST',"GET"])
@examiner_required
def evaluate(bid):
    booking=Booking.query.get_or_404(bid)
    if booking.slot.examiner_id!=session['uid']:
        abort(403)
    if booking.status != 'Completed':
        flash('This examination is not completed yet.', 'danger')
        return redirect(url_for('examiner.pending_evaluations'))
    if booking.evaluation:
        flash('This student has already been evaluated.', 'warning')
        return redirect(url_for('examiner.pending_evaluations'))
    rubrics=booking.slot.examination.rubrics
    if not rubrics :
        flash('Exam rubrics not created! Invalid Exam','danger')
        return redirect(url_for('examiner.pending_evaluations'))
    if request.method=="POST":
        total=0
        details=[]
        for rubric in rubrics:
            marks=request.form.get(f'marks_{rubric.id}')
            comments = request.form.get(f'comments_{rubric.id}', '').strip()
            if not marks:
                flash('Please enter marks for every criterion.', 'danger')
                return redirect(url_for('examiner.evaluate', bid=bid))

            try:
                marks = float(marks)
            except ValueError:
                flash('Invalid marks entered.', 'danger')
                return redirect(url_for('examiner.evaluate', bid=bid))
            if not math.isfinite(marks) or marks < 0 or marks > rubric.max_marks:
                flash(f'Invalid marks for {rubric.criterion}.', 'danger')
                return redirect(url_for('examiner.evaluate', bid=bid))
            total += marks

            details.append(
                EvaluationDetail(
                    rubric_id=rubric.id,
                    marks_awarded=marks,
                    comments=comments
                )
            )
        if total> booking.slot.examination.total_marks:
            flash('Total marks exceed the examination maximum.', 'danger')
            return redirect(url_for('examiner.evaluate', bid=bid))
        evaluation=StudentEvaluation(booking_id=booking.id,examiner_id=session['uid'],total=total,status='Submitted',evaluated_at=datetime.utcnow())

        evaluation.details = details

        db.session.add(evaluation)
        db.session.commit()

        flash('Evaluation submitted successfully!', 'success')

        return redirect(url_for('examiner.pending_evaluations'))

    return(render_template('examiner/evaluate.html',booking=booking ,rubrics=rubrics))



@examiner_bp.route('/evaluations/completed')
@examiner_required
def completed_evaluations():
    ce = Booking.query.join(
            ExaminationSlot,
            Booking.slot_id == ExaminationSlot.id
        ).filter(
            ExaminationSlot.examiner_id == session['uid'],
            Booking.status == 'Completed',
            Booking.evaluation.has()
        ).all()
    return render_template(
            'examiner/completed_evaluations.html',
            ce=ce
        )


