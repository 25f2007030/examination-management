from flask import Blueprint,redirect,url_for,abort,render_template,session,flash,request
from app.auth.decorators import student_required
from app.models import User,Examination,ExaminationSlot,Booking,StudentEvaluation,EvaluationDetail
from datetime import date 
from app import db
from werkzeug.security import generate_password_hash ,check_password_hash



student_bp=Blueprint('student',__name__,template_folder='templates')


@student_bp.route('/dash')
@student_required
def dashboard():
    student=User.query.get_or_404(session['uid'])
    return render_template('student/dashboard.html',student=student)

@student_bp.route('/view/profile')
@student_required
def view_profile():
    student=User.query.get_or_404(session['uid'])
    return render_template('student/profile.html',student=student)


@student_bp.route('/update/profile',methods=["GET","POST"])
@student_required
def update_profile():
    student=User.query.get_or_404(session['uid'])
    
    if request.method=="POST":
        student.name=request.form.get('name')
        student.email=request.form.get('email')
        new_password = request.form.get('pwd')

        if new_password:
            student.password = generate_password_hash(new_password)

        db.session.commit()

        flash('Profile updated successfully!', 'success')
        return redirect(url_for('student.dashboard'))
    return render_template('student/update_profile.html',student=student)

@student_bp.route('/display/exams')
@student_required
def display_exams():
    t=date.today()
    available_exams=Examination.query.filter(Examination.sb_sd<= t,
     Examination.sb_ed>=t,Examination.status=='Active').all()
    return render_template('student/exams.html',available_exams=available_exams)

@student_bp.route('/book/slots/<int:eid>')
@student_required
def book_slots(eid):
    exam=Examination.query.get_or_404(eid)
    slots=exam.slots
    for slot in slots:
        slot.book_count=sum (1 for b in slot.bookings if b.status in ["Booked",'Completed'])
    return render_template('student/slots.html',slots=slots)

@student_bp.route('/book/slot/<int:sid>',methods=['POST'])
@student_required
def book_slot(sid):
    slot = ExaminationSlot.query.get_or_404(sid)
    exam = Examination.query.get_or_404(slot.examination_id)
    today = date.today()

    if not (exam.sb_sd <= today <= exam.sb_ed):
        flash('Booking period has expired or not started.', 'danger')
        return redirect(url_for('student.book_slots', eid=exam.id))
    
    if exam.status!='Active' :
        flash('Exam is not Active', 'danger')
        return redirect(url_for('student.book_slots', eid=slot.examination_id))
    
    if not exam.booking_open:
        flash('Booking is closed','danger')
        return redirect(url_for('student.book_slots', eid=slot.examination_id))   
    # Check whether this student has a previous booking for this exact slot
    existing = Booking.query.filter_by(
        student_id=session['uid'],
        slot_id=slot.id
    ).first()

    # If already booked in this slot, reject
    if existing:
        if existing.status == 'Booked':
            flash('Already booked!', 'danger')
            return redirect(url_for('student.book_slots', eid=slot.examination_id))

        elif existing.status == 'Completed':
            flash('You have already completed this examination!', 'danger')
            return redirect(url_for('student.book_slots', eid=slot.examination_id))

    # Check whether the student has booked another slot for this examination
    other_booking = Booking.query.join(ExaminationSlot).filter(
        Booking.student_id == session['uid'],
        ExaminationSlot.examination_id == slot.examination_id,
        Booking.status.in_(['Booked','Completed'])
    ).first()

    if other_booking:
        flash('You have already booked a slot for this examination!', 'danger')
        return redirect(url_for('student.book_slots', eid=slot.examination_id))

    # Check slot capacity
    booked = sum( 1 for b in slot.bookings
    if b.status in ['Booked', 'Completed']
        )

    if booked >= slot.capacity:
        flash('Slot Booking full', 'danger')
        return redirect(url_for('student.book_slots', eid=slot.examination_id))

    # Restore cancelled booking instead of creating a duplicate row
    if existing and existing.status == 'Cancelled':
        existing.status = 'Booked'
        existing.booking_date = date.today()

        db.session.commit()

        flash('Booking restored successfully!', 'success')
        return redirect(url_for('student.dashboard'))

    # Create a new booking if no previous booking exists
    booking = Booking(
        student_id=session['uid'],
        slot_id=slot.id,
        booking_date=date.today(),
        status='Booked'
    )

    db.session.add(booking)
    db.session.commit()

    flash('Slot booked successfully!', 'success')
    return redirect(url_for('student.dashboard'))
@student_bp.route('/bookings')
@student_required
def my_bookings():
    t=date.today()
    booked_slots=db.session.query(Booking,ExaminationSlot).join(
        ExaminationSlot,Booking.slot_id==ExaminationSlot.id).filter(Booking.student_id==session['uid'],Booking.status=='Booked').order_by(
        ExaminationSlot.date.desc()
    ).all()

    return render_template('student/bookings.html',booked_slots=booked_slots,today=t)

@student_bp.route('/cancel/booking/<int:bid>', methods=['POST'])
@student_required
def cancel_booking(bid):

    booking = Booking.query.get_or_404(bid)

    if booking.student_id != session['uid']:
        abort(403)

    if booking.status != 'Booked':
        flash('This booking cannot be cancelled.', 'danger')
        return redirect(url_for('student.my_bookings'))

    slot = ExaminationSlot.query.get(booking.slot_id)

    if slot.examination.sb_ed < date.today():
        flash('Cannot cancel a booking after the examination date.', 'danger')
        return redirect(url_for('student.my_bookings'))

    booking.status = 'Cancelled'
    db.session.commit()

    flash('Booking cancelled successfully!', 'success')
    return redirect(url_for('student.my_bookings'))

@student_bp.route('/results')
@student_required
def results():
    student=User.query.get_or_404(session['uid'])
    results=StudentEvaluation.query.join(
        Booking,StudentEvaluation.booking_id==Booking.id).filter(
            Booking.student_id == session['uid'],
        StudentEvaluation.status == 'Submitted'
    ).all()
    return render_template('student/results.html',results=results,name=student.name)
    
@student_bp.route('/result/details/<int:rid>')
@student_required
def result_details(rid):
    
    result=StudentEvaluation.query.get_or_404(rid)
    if result.booking.student_id != session['uid']:
        abort(403)
    details=EvaluationDetail.query.filter_by(evaluation_id=rid).all()
    return render_template('student/result_details.html',details=details,result=result)

@student_bp.route('/bookings/history')
@student_required
def booking_history():
    booking_his = Booking.query.filter(
        Booking.student_id == session['uid'],
        Booking.status.in_(['Completed', 'Cancelled'])
        ).order_by(Booking.booking_date.desc()).all()
    return render_template('student/booking_history.html',booking_his=booking_his)


@student_bp.route('/exams/history')
@student_required
def exam_history():

    exams = (
        Booking.query
        .join(Booking.slot)
        .join(ExaminationSlot.examination)
        .filter(
            Booking.student_id == session['uid'],
            Examination.status == 'Completed'
        )
        .order_by(ExaminationSlot.date.desc())
        .all()
    )

    return render_template(
        'student/exam_history.html',
        exam_history=exams
    )

    