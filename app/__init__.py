from flask import Flask
from flask_sqlalchemy import SQLAlchemy


db=SQLAlchemy()

def create_admin():
    from app.models import User
    admin=User.query.filter_by(role="Admin").first()
    if admin==None:
        admin=User(name='Admin',
                   email='admin@gmail.com',
                   password='admin123',
                   role='Admin'
                   )
        db.session.add(admin)
        db.session.commit()
        print("Admin created successfully!")
    else:
        print("Admin already exists:", admin.email)

def create_app():
    app=Flask(__name__)

    app.config["SQLALCHEMY_DATABASE_URI"]="sqlite:///examination.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    with app.app_context():
        db.create_all()
        create_admin()

    
    @app.route('/')
    def home():
        return 'Examination System'
    return app