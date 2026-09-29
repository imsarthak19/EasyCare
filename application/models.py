from .database import db
from flask_login import UserMixin

class User(db.Model, UserMixin):
    id = db.Column(db.Integer(), primary_key=True)
    username = db.Column(db.String(), unique=True, nullable=False)
    name = db.Column(db.String(), nullable=False, default="Sarthak")
    email = db.Column(db.String(), unique=True, nullable=False)
    password = db.Column(db.String(), nullable=False)
    type = db.Column(db.String, nullable=False, default="user")
    is_blacklisted = db.Column(db.Boolean, nullable=False, default=False)
    #Relationships
    requests = db.relationship("Emergengy", backref="user")
    requests = db.relationship("Appointment", backref="user")
    
class Department(db.Model):
    id = db.Column(db.Integer(), primary_key=True)
    name = db.Column(db.String(), unique=True, nullable=False)
    desc = db.Column(db.String(), nullable=False)
    #Relationships
    requests = db.relationship("Doctor", backref="department")

class Doctor(db.Model, UserMixin):
    id = db.Column(db.Integer(), primary_key=True)
    username = db.Column(db.String(), unique=True, nullable=False)
    name = db.Column(db.String(), nullable=False)
    email = db.Column(db.String(), unique=True, nullable=False)
    password = db.Column(db.String(), nullable=False)
    dept_id = db.Column(db.Integer(), db.ForeignKey("department.id"), nullable=False)
    qul = db.Column(db.String(), nullable=False)
    exp = db.Column(db.String(), nullable=False)
    is_blacklisted = db.Column(db.Boolean, nullable=False, default=False)
    #Relationships
    requests = db.relationship("Availablity", backref="doctor")
    requests = db.relationship("Appointment", backref="doctor")

class Availablity(db.Model):
    id = db.Column(db.Integer(), primary_key=True)
    doc_id = db.Column(db.Integer(), db.ForeignKey("doctor.id"), nullable=False)
    date = db.Column(db.Date(), nullable=False)
    slot1 = db.Column(db.Boolean, nullable=False)
    slot2 = db.Column(db.Boolean, nullable=False)

class Appointment(db.Model):
    id = db.Column(db.Integer(), primary_key=True)
    user_id = db.Column(db.Integer(), db.ForeignKey("user.id"), nullable=False)
    doc_id = db.Column(db.Integer(), db.ForeignKey("doctor.id"), nullable=False)
    date = db.Column(db.Date(), nullable=False)
    slot = db.Column(db.String(), nullable=False)
    completed = db.Column(db.Boolean, nullable=False, default=False)
    cancelled = db.Column(db.Boolean, nullable=False, default=False)
    requests = db.relationship("Treatment", backref="appointment")

class Treatment(db.Model):
    id = db.Column(db.Integer(), primary_key=True)
    apt_id = db.Column(db.String(), db.ForeignKey("appointment.id"), nullable=False)
    test = db.Column(db.String(), nullable=False)
    diagonosis = db.Column(db.String(), nullable=False)
    prescription = db.Column(db.String(), nullable=False)
    medicine = db.Column(db.String(), nullable=False)

class Emergency(db.Model):
    id = db.Column(db.Integer(), primary_key=True)
    user_id = db.Column(db.Integer(), db.ForeignKey("user.id"), nullable=False)
    contact_name = db.Column(db.String(), nullable=False)
    contact_phone = db.Column(db.Integer(), nullable=False)
