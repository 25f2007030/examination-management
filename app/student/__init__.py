from flask import Blueprint,redirect,url_for,render_template,session,flash
from app.auth.decorators import student_required
from app.models import User,Examination,ExaminationSlot,Booking
from datetime import date 
from app import db

student_bp=Blueprint('student',__name__,template_folder='templates')
@student_bp.route('/dash')
@student_required
def dashboard():
    student=User.query.get_or_404(session['uid'])
    return render_template('student/dashboard.html',student=student)


@student_bp.route('/display/exams')
@student_required
def display_exams():
    t=date.today()
    available_exams=Examination.query.filter(Examination.sb_sd<= t,
     Examination.sb_ed>=t).all()
    return render_template('student/exams.html',available_exams=available_exams)

@student_bp.route('/book/slots/<int:eid>')
@student_required
def book_slots(eid):
    exam=Examination.query.get_or_404(eid)
    slots=exam.slots
    for slot in slots:
        slot.book_count=sum (1 for b in slot.bookings if b.status=="Booked")
    return render_template('student/slots.html',slots=slots)

@student_bp.route('/book/slot/<int:sid>',methods=['POST'])
@student_required
def book_slot(sid):
    slot=ExaminationSlot.query.get_or_404(sid)
    exam=Examination.query.filter_by(id=slot.examination_id).first()
    if exam.is_active==False:
        flash('Exam is not Active','danger')
        return redirect(url_for('student.book_slots',eid=slot.examination_id))
    t=date.today()
    booked=sum(1 for b in slot.bookings if b.status=='Booked')

    if booked>=slot.capacity:
        flash('Slot Booking full','danger')
        return redirect(url_for('student.book_slots',eid=slot.examination_id))
    existing=Booking.query.filter_by(student_id=session['uid'],slot_id=slot.id).first()
    if existing:
        flash('Already booked , cannot create another booking ','danger ')
        return redirect(url_for('student.book_slots',eid=slot.examination_id))
    booking=Booking(student_id=session['uid'],slot_id=slot.id,booking_date=t,status='Booked')

    db.session.add(booking)
    db.session.commit()

    flash('Slot booked successfully!','success')
    return redirect(url_for('student.dashboard'))


@student_bp.route('/bookings')
@student_required
def my_bookings():
    booked_slots=db.session.query(Booking,ExaminationSlot).join(
        ExaminationSlot,Booking.slot_id==ExaminationSlot.id).filter(Booking.student_id==session['uid']).order_by(
        ExaminationSlot.date.desc()
    ).all()

    return render_template('student/bookings.html',booked_slots=booked_slots)