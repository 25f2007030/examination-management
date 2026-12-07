from flask import Blueprint , jsonify,request
from app.models import db ,Course,User,Examination,ExaminationRubric,ExaminationSlot,ExaminerProfile,Booking
from datetime import date
from app.auth.decorators import student_required , admin_required


api_bp=Blueprint('api',__name__,url_prefix='/api')

@api_bp.route('/courses',methods=["GET"])
def get_courses():
    courses=Course.query.filter_by(is_active=True).all()
    course_list=[]
    for course in courses:
        course_list.append({
            'id':course.id,
            'name':course.name,
            'course_code':course.course_code,
            'description':course.description
        })

    return jsonify({
        'status' : 'success',
        'count' : len(course_list),
        'courses':course_list
    }),200


@api_bp.route('/exams',methods=['GET'])
def get_exams():
    exams=Examination.query.all()
    exam_list=[]
    for e in exams:
        exam_list.append({
            'id':e.id,
            'course':e.course.name,
            'exam_title':e.title,
            'type':e.exam_type,
            'description':e.description,
            'duration':e.duration,
            'slot_creating_start_date':e.sc_sd.isoformat() if e.sc_sd else None,
            'slot_creating_end_date':e.sc_ed.isoformat() if e.sc_ed else None,
            'slot booking start date':e.sb_sd.isoformat() if e.sb_sd else None ,
            'slot booking end date':e.sb_ed.isoformat() if e.sb_ed else None,
            'total':e.total_marks,
            'slot_creation':e.slot_creation_open,
            'booking':e.booking_open
            
        })
   
    return jsonify({
        'status':'success',
        'count':len(exam_list),
        'exams':exam_list
    }),200

@api_bp.route('/exam/<int:eid>')
def get_exam(eid):
    e=Examination.query.filter_by(id=eid).first()
    if not e:
        return jsonify({
            'status':'error',
            'message':'Examination not found'
        }),404
    return jsonify({
        'status':'success',
        'id':e.id,
        'course':e.course.name,
        'exam_title':e.title,
        'type':e.exam_type,
        'description':e.description,
        'duration':e.duration,
        'slot_creating_start_date':e.sc_sd.isoformat() if e.sc_sd else None,
        'slot_creating_end_date':e.sc_ed.isoformat() if e.sc_ed else None,
        'slot booking start date':e.sb_sd.isoformat() if e.sb_sd else None ,
        'slot booking end date':e.sb_ed.isoformat() if e.sb_ed else None,
        'total':e.total_marks,
        'slot_creation':e.slot_creation_open,
        'booking':e.booking_open
        
    }),200


@api_bp.route('/exam/<int:eid>/slots')
def get_exam_slots(eid):
    exam=Examination.query.get_or_404(eid)
    slots=exam.slots
    slot_list=[]
    for s in slots:
        slot_list.append({
            'id':s.id,
            'exam_id':s.examination_id,
            'examiner':s.examiner.name,
            'slot_date':s.date.isoformat() if s.date else None,
            'start_time':s.start_time.isoformat() if s.start_time else None,
            'end_time':s.end_time.isoformat() if s.end_time else None,
            'capacity':s.capacity,
        
            
        })
    return jsonify({
        'status':'success',
        'count':len(slot_list),
        'slots':slot_list
    }),200

@api_bp.route('/exam/<int:eid>/rubrics')
def exam_rubrics(eid):
    exam=Examination.query.get_or_404(eid)
    rubrics=ExaminationRubric.query.filter_by(examination_id=eid).all()
    rubric_list=[]
    for r in rubrics:
        rubric_list.append({
            'id':r.id,
            'criterion':r.criterion,
            'description':r.description,
            'max_marks':r.max_marks
        })
    return jsonify({
        'status':'success',
        'exam':exam.title,
        'no_of_rubrics':len(rubric_list),
        'all_rubrics':rubric_list
    }),200

@api_bp.route('/examiners')
def get_examiners():
    examiners=db.session.query(User,ExaminerProfile).join(
        ExaminerProfile,ExaminerProfile.examiner_id==User.id).filter(
        User.role=="Examiner",ExaminerProfile.is_approved==True,ExaminerProfile.is_active==True).all()

    examiner_list=[]
    for user,profile in examiners:
        examiner_list.append({
           'id':profile.id,
           'name':user.name,
           'email':user.email,
           'specialization':profile.specialization,
           'qualification':profile.qualification,
          
        })
    return jsonify({
        'status':'success',
        'count':len(examiner_list),
        'examiners':examiner_list
    }),200

@api_bp.route('/bookings',methods=['POST'])
@student_required
def create_booking():
    data=request.get_json()
    if not data:
        return jsonify({
            'status': 'error',
            'message': 'Invalid or missing JSON data'
        }), 400
    student_id=data.get("student_id")
    slot_id=data.get("slot_id")
    if not student_id or not slot_id:
        return jsonify({
            'status': 'error',
            'message': 'Student ID and Slot ID are required'
        }), 400
    student = User.query.filter_by(
        id=student_id,
        role='Student'
    ).first()

    if not student:
        return jsonify({
            'status': 'error',
            'message': 'Student not found'
        }), 404

    # 3. Validate examination slot
    slot = ExaminationSlot.query.get(slot_id)

    if not slot:
        return jsonify({
            'status': 'error',
            'message': 'Examination slot not found'
        }), 404

    existing=Booking.query.filter_by(
        student_id=student_id,
        slot_id=slot_id
    ).first()
    if existing:
        return jsonify({
            'status':'Conflict',
            'message':"Booking already existis"
        }),409
    booked_count = Booking.query.filter_by(
        slot_id=slot_id,
        status='Booked'
    ).count()


    if booked_count>=slot.capacity:
        return jsonify({
            'status':'error',
            'message':'slot is full'
        }),409
    today=date.today()
    exam=slot.examination
    if not exam.booking_open():
        return jsonify({
            'status':'error',
            'message':"booking is currently closed"
        }),400
    if not (exam.sb_sd <= today <= exam.sb_ed):
        return jsonify({
            'status': 'error',
            'message': 'Booking is outside the permitted date range'
        }), 400
    booking=Booking(student_id=student_id,slot_id=slot_id,booking_date=today,status="Booked")
    db.session.add(booking)
    db.session.commit()

    return jsonify({
        'status':'success',
        'message': 'Booking created successfully',
        'booking': {
            'id': booking.id,
            'student_id': booking.student_id,
            'slot_id': booking.slot_id,
            'status': booking.status
        }
    }),200


@api_bp.route('/courses/<int:id>', methods=['DELETE'])
@admin_required
def delete_course(id):
    course = Course.query.get(id)

    if not course:
        return jsonify({'status':"error",
                        'message': "Course not found"}),404

    db.session.delete(course)
    db.session.commit()

    return jsonify( {'status':'success',
        "message": "Course deleted successfully"}), 200