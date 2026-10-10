from app import db

class User(db.Model):
    id=db.Column(db.Integer, primary_key=True )
    name=db.Column(db.String(100), nullable=False)
    email=db.Column(db.String(120), nullable=False, unique=True)
    password=db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20),nullable=False)
    __table_args__= (
        db.CheckConstraint(
            "role IN ('Admin', 'Examiner', 'Student')",name='check_user_role'
        ),
    )

class Examination(db.Model):
    id=db.Column(db.Integer, primary_key=True )
    course_id=db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    title=db.Column(db.String(120), nullable=False, unique=True)
    description=db.Column(db.String(200))
    duration = db.Column(db.Integer , nullable=False)
    total_marks=db.Column(db.Integer, nullable=False) 

class Course(db.Model):
    id=db.Column(db.Integer, primary_key=True )
    name=db.Column(db.String(120), nullable=False)
    description=db.Column(db.String(200))


class ExaminerProfile(db.Model):
    id=db.Column(db.Integer, primary_key=True )
    examiner_id= db.Column (
        db.Integer, 
        db.ForeignKey('user.id'),
        nullable=False,unique=True
        )
    qualification=db.Column(db.String(120))
    specialization=db.Column(db.String(120))



class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    slot_id = db.Column(
        db.Integer,
        db.ForeignKey("examination_slot.id"),
        nullable=False
    )

    booking_time = db.Column(
        db.DateTime,
        nullable=False,
        default=db.func.current_timestamp()
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Booked"
    )

class ExaminationRubric(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(
        db.Integer,
        db.ForeignKey("examination.id"),
        nullable=False
    )

    criterion = db.Column(db.String(150), nullable=False)

    description = db.Column(db.Text)

    max_marks = db.Column(db.Integer, nullable=False)

class ExaminationSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(
        db.Integer,
        db.ForeignKey("examination.id"),
        nullable=False
    )

    examiner_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    date = db.Column(db.Date, nullable=False)

    start_time = db.Column(db.Time, nullable=False)

    end_time = db.Column(db.Time, nullable=False)

    capacity = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )
