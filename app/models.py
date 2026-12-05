from app import db
exam_examiner=db.Table('exam_examiner',
                       db.Column('exam_id',db.Integer,db.ForeignKey('examination.id'), primary_key=True),
                       db.Column('examiner_profile_id',db.Integer,db.ForeignKey('examiner_profile.id'), primary_key=True))

class User(db.Model):
    id=db.Column(db.Integer, primary_key=True )
    name=db.Column(db.String(100), nullable=False)
    email=db.Column(db.String(120), nullable=False, unique=True)
    password=db.Column(db.String(200), nullable=False)
    role= db.Column(db.String(20),nullable=False)
    __table_args__= (
        db.CheckConstraint(
            "role IN ('Admin', 'Examiner', 'Student')",name='check_user_role'
        ),
    )

class Examination(db.Model):
    id=db.Column(db.Integer, primary_key=True )
    course_id=db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    title=db.Column(db.String(120), nullable=False)
    description=db.Column(db.String(200))
    exam_type=db.Column(db.String(100))
    duration = db.Column(db.Integer , nullable=False)
    sc_sd=db.Column(db.Date)
    sc_ed=db.Column(db.Date)
    sb_sd=db.Column(db.Date)
    sb_ed=db.Column(db.Date)
    total_marks=db.Column(db.Integer,default=True, nullable=False) 
    slot_creation_open = db.Column(db.Boolean, default=True,nullable=False)
    booking_open = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(30),nullable=False,default='Draft')
    slots=db.relationship('ExaminationSlot', backref='examination',lazy=True,cascade='all,delete-orphan')
    rubrics=db.relationship('ExaminationRubric',backref='examination',lazy=True,cascade='all,delete-orphan')
    assigned_examiners = db.relationship(
    'ExaminerProfile',
    secondary=exam_examiner,
    backref='assigned_examinations'
        )
    
    __table_args__=(db.UniqueConstraint('course_id','title',name='unique_exam_per_course'),)
    
    

class Course(db.Model):
    id=db.Column(db.Integer, primary_key=True )
    name=db.Column(db.String(120), nullable=False)
    course_code=db.Column(db.String(20),nullable=False,unique=True)
    description=db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    examinations = db.relationship(
    'Examination',
    backref='course',
    lazy=True,
    cascade='all,delete-orphan'
)


class ExaminerProfile(db.Model):
    id=db.Column(db.Integer, primary_key=True )
    examiner_id= db.Column (
        db.Integer, 
        db.ForeignKey('user.id'),
        nullable=False,unique=True
        )
    qualification=db.Column(db.String(120))

    specialization=db.Column(db.String(120))
    is_approved = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False) 
    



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

    booking_date = db.Column(
        db.Date,
        nullable=False,
        default=db.func.current_date()
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Booked"
    )
    student = db.relationship(
        'User',
        backref=db.backref('bookings', cascade='all, delete-orphan')
    )
    __table_args__=(db.UniqueConstraint('student_id','slot_id',name='unique_booking'),)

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
    bookings=db.relationship('Booking',backref='slot',lazy=True,cascade='all,delete-orphan')
    examiner = db.relationship('User', foreign_keys=[examiner_id])


class StudentEvaluation(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    booking_id=db.Column(db.Integer,db.ForeignKey('booking.id'),nullable=False,unique=True)
    examiner_id=db.Column(db.Integer,db.ForeignKey('user.id'), nullable=False)
    total=db.Column(db.Float,nullable=False,default=0)
    status=db.Column(db.String(20), nullable=False,default='Draft')
    evaluated_at=db.Column(db.DateTime)
    booking=db.relationship(
        'Booking',
        backref=db.backref(
        'evaluation',
        uselist=False,
        cascade='all, delete-orphan',
        single_parent=True
        )
    )
    examiner=db.relationship('User',foreign_keys=[examiner_id])# when we have multiple relations to the same table me use this syntax
    details = db.relationship('EvaluationDetail', backref='evaluation',
        cascade='all, delete-orphan',lazy=True)

class EvaluationDetail(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer,db.ForeignKey('student_evaluation.id'),nullable=False)
    rubric_id = db.Column(db.Integer,db.ForeignKey('examination_rubric.id'),nullable=False)
    marks_awarded = db.Column(db.Float, nullable=False)
    comments = db.Column(db.Text)
    rubric = db.relationship('ExaminationRubric')
    __table_args__ = (
        db.UniqueConstraint(
            'evaluation_id',
            'rubric_id',
            name='unique_rubric_per_evaluation'
        ),
    )