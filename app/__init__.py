from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash


db=SQLAlchemy()

def create_admin():
    from app.models import User
    admin=User.query.filter_by(role="Admin").first()
    if admin==None:
        admin=User(name='Admin',
                   email='a@gmail.com',
                   password=generate_password_hash('123'),
                   role='Admin'
                   )
        db.session.add(admin)
        db.session.commit()
    

def create_app():
    app=Flask(__name__)

    app.config["SQLALCHEMY_DATABASE_URI"]="sqlite:///examination.db"
    app.config['SECRET_KEY']='exam_secret_key'
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    with app.app_context():
        db.create_all()
        create_admin()

    from app.auth import auth_bp
    from app.admin import admin_bp
    from app.student import student_bp
    from app.examiner import examiner_bp
    from app.api import api_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp,url_prefix='/admin')
    app.register_blueprint(examiner_bp,url_prefix='/examiner')
    app.register_blueprint(student_bp,url_prefix='/student')
    app.register_blueprint(api_bp)

    return app