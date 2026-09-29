from flask import Flask, render_template, redirect, request
from flask import current_app as app 
from flask import flash, session, url_for
from datetime import datetime, date
from sqlalchemy import or_, func
import json

from flask_login import UserMixin, login_user, login_required, logout_user, current_user, LoginManager

#This makes sure these is no circular loop app will break!!!

from .models import *

login_manager = LoginManager()

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/login", methods = ['GET','POST'])
def login():
    if request.method == "POST":
        username = request.form["username"]
        pwd = request.form["pwd"]
        this_user = User.query.filter_by(username=username).first()
        this_doc = Doctor.query.filter_by(username=username).first()
        if this_user:
            login_user(this_user)
            if this_user.is_blacklisted ==False:
                if this_user.password == pwd:
                    if this_user.type == 'manager':
                        session['manager_username'] = this_user.username
                        session['manager_id'] = this_user.id
                        flash("Login Successful!", "success")
                        return redirect(f"/manager/{this_user.username}")
                    else:
                        session['patient_username'] = this_user.username
                        session['patient_id'] = this_user.id
                        flash("Login Successful!", "success")
                        return redirect(f"/patient/{this_user.username}")

                else:
                    flash("Inncorrect Password, Try again!", "danger")

            else:
                flash("Blacklisted!, Contact Admin.", "danger")

        elif this_doc:
            login_user(this_doc)
            if this_doc.is_blacklisted ==False:
                if this_doc.password == pwd:
                    session['doctor_username'] = this_doc.username
                    session['doctor_id'] = this_doc.id
                    flash("Login Successful!", "success")
                    return redirect(f"/doctor/{this_doc.username}")
                else: 
                    flash("Inncorrect Password, Try again!", "danger")
            
            else:
                flash("Blacklisted!, Contact Admin.", "danger")
            
        else :
            flash("No user found!, please create an account and Try again!", "danger")
            
    return render_template('login.html')

@app.route("/logout", methods=['GET','POST'])
def logout():
    logout_user()
    session.clear()
    flash("You Have Been Logged Out! Thank For Visiting!",'success')
    return redirect(url_for('login'))

@app.route("/register", methods = ['GET', 'POST'])
def register():
    if request.method =='POST':
        name = request.form["name"]
        email = request.form["email"]
        username = request.form["username"]
        pwd = request.form["pwd"]

        user_name = User.query.filter(User.username.ilike(username)).first()
        user_email = User.query.filter(User.email.ilike(email)).first()

        if user_name:
            flash("username alredy exists!, Please choose other username.", "danger")

        elif user_email:
            flash("email alredy exists!", "danger")
        
        else:
            new_user = User(username=username, name=name, email=email, password=pwd, type="user")
            db.session.add(new_user)
            db.session.commit()
            flash("Account Created Successfully!", "success")
            return redirect ('/login')
        
    return render_template('register.html')

@app.route("/manager/<username>", methods = ['GET', 'POST'])
@login_required
def manager(username):
    this_user = User.query.filter_by(username=username, type="manager").first()
    all_doctor = Doctor.query.all()
    all_patients = User.query.filter_by(type="user").all()
    all_appointments = Appointment.query.all()

    total_appointments = Appointment.query.order_by(Appointment.date.desc()).all()

    #Pie Chart Data, template which uses charts.js
    docs_per_dept = (
        db.session.query(Department.name, func.count(Doctor.id))
        .join(Doctor, Department.id == Doctor.dept_id)
        .group_by(Department.name)
        .all()
    )
    dept_labels = [r[0] for r in docs_per_dept]
    dept_counts = [r[1] for r in docs_per_dept]

    #Appointments by date
    appts_by_date = (
        db.session.query(Appointment.date, func.count(Appointment.id))
        .group_by(Appointment.date)
        .order_by(Appointment.date)
        .all()
    )

    # convert dates to ISO strings for JSON to feed to the charts
    date_labels = [r[0].strftime("%Y-%m-%d") for r in appts_by_date]
    appt_counts = [r[1] for r in appts_by_date]

    # Encoding in JSON so that it can be feeded to the charts 
    dept_labels_json = json.dumps(dept_labels)
    dept_counts_json = json.dumps(dept_counts)
    date_labels_json = json.dumps(date_labels)
    appt_counts_json = json.dumps(appt_counts)

    return render_template("admin_dash.html", 
                           this_user=this_user, 
                           all_doctor=all_doctor, 
                           all_patients=all_patients, 
                           total_appointments=total_appointments,
                           all_appointments=all_appointments,
                           dept_labels_json=dept_labels_json,
                           dept_counts_json=dept_counts_json,
                           date_labels_json=date_labels_json,
                           appt_counts_json=appt_counts_json,
                           )

@app.route("/add-doctor", methods = ['GET','POST'])
def add_doctor():
    all_dept = Department.query.all()

    if request.method =='POST':
        name = request.form["name"]
        username = request.form["username"]
        email = request.form["email"]
        depart_id = request.form["depart_id"]
        qual = request.form["qual"]
        exp = request.form["exp"]
        pwd = request.form["pwd"]

        user_name = User.query.filter(User.username.ilike(username)).first()
        user_email = User.query.filter(User.email.ilike(email)).first()

        if user_name:
            flash("username alredy exists!, Please choose other username.", "danger")

        elif user_email:
             flash("Email alredy exists!", "danger")
        
        else:
            new_doc = Doctor(name=name, username=username, email=email, dept_id=depart_id, qul=qual, exp=exp, password=pwd)
            db.session.add(new_doc)
            db.session.commit()
            flash("New Doctor Added Successfully!", "success")
            return redirect(url_for("manager", username=session.get("manager_username")))
        
    return render_template("add_doctor.html", all_dept=all_dept)

@app.route("/update-doctor/<username>", methods = ['GET','POST'])
def update_doctor(username):
    all_dept = Department.query.all()
    doc = Doctor.query.filter_by(username=username).first()

    if request.method =='POST':
        name = request.form["name"]
        email = request.form["email"]
        depart_id = request.form["depart_id"]
        qual = request.form["qual"]
        exp = request.form["exp"]
        pwd = request.form["pwd"]

        existing = Doctor.query.filter(
            Doctor.email == email,
            Doctor.username != username 
        ).first()

        if existing:
            flash("This email is already registered with Doctor user.", "danger")
            return render_template("update_doctor.html", doc=doc, all_dept=all_dept)
    
        if doc:
            doc.name = name
            doc.email = email
            doc.dept_id = depart_id
            doc.qul = qual
            doc.exp = exp
            doc.password = pwd
            db.session.commit()
            flash("Doctor details updated successfully!", "success")
            return redirect(url_for("manager", username=session.get("manager_username")))

    return render_template("update_doctor.html", doc=doc, all_dept=all_dept)

@app.route("/update-patient/<username>", methods = ['GET','POST'])
def update_patient(username):
    patient = User.query.filter_by(username=username, type='user').first()

    if request.method =='POST':
        name = request.form["name"]
        email = request.form["email"]
        pwd = request.form["pwd"]

        existing = User.query.filter(
            User.email == email,
            User.username != username  # excludes the current patient, cause he will ahve the same email anyways
        ).first()

        if existing:
            flash("This email is already registered with another user.", "danger")
            return render_template("update_patient.html", patient=patient)
    
        if patient:
            patient.name = name
            patient.email = email
            patient.password = pwd
            db.session.commit()
            flash("Patient details updated successfully!", "success")
            return redirect(url_for("manager", username=session.get("manager_username")))
        
    return render_template("update_patient.html", patient=patient)

@app.route("/search")
def search():
    item = request.args.get("q", "").strip()
    pattern = f"%{item}%"

    search_doctor = Doctor.query.filter(
        Doctor.name.ilike(pattern)
    ).all()

    search_patient = User.query.filter(
        User.name.ilike(pattern)
    ).all()

    search_appointment = Appointment.query\
        .join(User, Appointment.user_id == User.id)\
        .join(Doctor, Appointment.doc_id == Doctor.id)\
        .filter(
            or_(
                User.name.ilike(pattern),
                User.username.ilike(pattern),
                Doctor.name.ilike(pattern),
                Doctor.username.ilike(pattern),
                Appointment.id.cast(db.String).ilike(pattern)
            )
        ).all()

    return render_template("search_result.html",
                           search_doctor=search_doctor,
                           search_patient=search_patient,
                           search_appointment=search_appointment,
                           item=item)

@app.route("/toggle-blacklist/<username>")
def toggle_blacklist(username):
    user = User.query.filter_by(username=username).first()
    if user:
        user.is_blacklisted = not user.is_blacklisted
        db.session.commit()
        if user.is_blacklisted:
            flash(f"{user.username} has been blacklisted.", "danger")
        else:
            flash(f"{user.username} has been whitelisted.", "success")
        return redirect(url_for("manager", username=session.get("manager_username")))

    doctor = Doctor.query.filter_by(username=username).first()
    if doctor:
        doctor.is_blacklisted = not doctor.is_blacklisted
        db.session.commit()
        if doctor.is_blacklisted:
            flash(f"Dr. {doctor.name} has been blacklisted.", "danger")
        else:
            flash(f"Dr. {doctor.name} has been whitelisted.", "success")
        return redirect(url_for("manager", username=session.get("manager_username")))

    flash("No such user/doctor found.", "warning")
    return redirect(url_for("manager", username=session.get("manager_username")))

@app.route("/view-departments", methods=['GET','POST'])
def view_departments():
    all_dept = Department.query.all()
    return render_template("view_departments.html", all_dept=all_dept)

@app.route("/add-dept", methods=['GET','POST'])
def add_departments():
    if request.method =='POST':
        name = request.form["name"]
        desc = request.form["desc"]
        dept_name = Department.query.filter(Department.name.ilike(name)).first()

        if dept_name:
            flash("Department already exists.", "danger")
        
        else:
            new_dept = Department(name=name, desc=desc)
            db.session.add(new_dept)
            db.session.commit()
            flash("Department Created.", "success")
            return redirect ('/view-departments')
        
    return render_template("add_dept.html")

@app.route("/doctor/<username>", methods=['GET','POST'])
@login_required
def doctor(username):
    this_user = Doctor.query.filter_by(username=username).first()

    up_appointments = Appointment.query.filter(
    Appointment.doc_id == this_user.id,
    Appointment.completed.is_(False),
    Appointment.cancelled.is_(False)
    ).all()

    doc_patients = (
        db.session.query(User)
            .join(Appointment, Appointment.user_id == User.id)
            .filter(Appointment.doc_id == this_user.id)
            .distinct()                 # removes duplicates
            .all()
            )

    return render_template("doc_dash.html",this_user=this_user, up_appointments=up_appointments, doc_patients=doc_patients)

@app.route("/treatment/<apt_id>", methods=['GET','POST'])
def treatment_update(apt_id):
    appointment = Appointment.query.filter_by(id=apt_id).first()

    if request.method =='POST':
        tests = request.form["tests"]
        diag = request.form["diag"]
        presc = request.form["presc"]
        meds = request.form["meds"]

        new_treatment = Treatment(
            apt_id = apt_id,
            test = tests,
            diagonosis = diag,
            prescription = presc,
            medicine = meds
        )

        db.session.add(new_treatment)
        db.session.commit()

        flash("Treatment details saved successfully!", "success")
        return redirect(f"/doctor/{session.get('doctor_username')}")

    return render_template("update_history.html", appointment=appointment)

#History - 3 different modules for dufferent purpose! for doctor
@app.route("/patient/history/<user_id>", methods=['GET','POST'])
def patient_history(user_id):
    doctor_username = session.get("doctor_username")
    doctor = Doctor.query.filter_by(username=doctor_username).first()
    patient = User.query.filter_by(id=user_id, type='user').first()
    emergency = Emergency.query.filter_by(user_id=user_id).first()

    # joining with Appointment table with treatment table
    all_history = (
        Treatment.query
        .join(Appointment, Treatment.apt_id == Appointment.id)
        .filter(
            Appointment.user_id == patient.id,
            # Appointment.doc_id == doctor.id, 
            #removed the above line as doctor might want to see the whole patient history to setup correct medicines
        )
        .order_by(Appointment.date.desc()).all())
        #latest dates appear on the top
    
    return render_template("patient_history.html", patient=patient, all_history=all_history, emergency=emergency)

#for patied(user)
@app.route("/history/<user_id>", methods=['GET','POST'])
def patient_history2(user_id):

    doctor_username = session.get("doctor_username")
    doctor = Doctor.query.filter_by(username=doctor_username).first()
    patient = User.query.filter_by(id=user_id, type='user').first()

    # joining with Appointment table with treatment table
    all_history = (
        Treatment.query
        .join(Appointment, Treatment.apt_id == Appointment.id)
        .filter(
            Appointment.user_id == patient.id
            )).order_by(Appointment.date.desc()).all()
            #so that the latest dates appear on the top
    
    return render_template("patient_h_user.html", patient=patient, all_history=all_history)

#for admin
@app.route("/all/history/<user_id>", methods=['GET','POST'])
def patient_history3(user_id):
    doctor_username = session.get("doctor_username")
    doctor = Doctor.query.filter_by(username=doctor_username).first()
    patient = User.query.filter_by(id=user_id, type='user').first()
    emergency = Emergency.query.filter_by(user_id=user_id).first()

    # joining with Appointment table with treatment table
    all_history = (
        Treatment.query
        .join(Appointment, Treatment.apt_id == Appointment.id)
        .filter(
            Appointment.user_id == patient.id
        )
        .order_by(Appointment.date.desc()).all())
        #same as of the other 2 paths for the hsitory
    
    return render_template("patient_h_admin.html", patient=patient, all_history=all_history, emergency=emergency)
#Histoty module ends here

@app.route("/availablity/<username>", methods=['GET','POST'])
def availablity(username):
    current_user = Doctor.query.filter_by(username=username).first()

    if request.method == 'POST':
        # 1
        d1 = request.form.get("date1")
        if d1:
            try:
                d1 = date.fromisoformat(d1)   # convert to date object
            except Exception:
                d1 = None
        s1_1 = True if request.form.get("d1s1") else False
        s1_2 = True if request.form.get("d1s2") else False
        if d1:
            existing = Availablity.query.filter_by(doc_id=current_user.id, date=d1).first()
            if existing:
                existing.slot1 = s1_1
                existing.slot2 = s1_2
            else:
                db.session.add(Availablity(doc_id=current_user.id, date=d1, slot1=s1_1, slot2=s1_2))

        # 2
        d2 = request.form.get("date2")
        if d2:
            try:
                d2 = date.fromisoformat(d2)
            except Exception:
                d2 = None
        s2_1 = True if request.form.get("d2s1") else False
        s2_2 = True if request.form.get("d2s2") else False
        if d2:
            existing = Availablity.query.filter_by(doc_id=current_user.id, date=d2).first()
            if existing:
                existing.slot1 = s2_1
                existing.slot2 = s2_2
            else:
                db.session.add(Availablity(doc_id=current_user.id, date=d2, slot1=s2_1, slot2=s2_2))

        # 3
        d3 = request.form.get("date3")
        if d3:
            try:
                d3 = date.fromisoformat(d3)
            except Exception:
                d3 = None
        s3_1 = True if request.form.get("d3s1") else False
        s3_2 = True if request.form.get("d3s2") else False
        if d3:
            existing = Availablity.query.filter_by(doc_id=current_user.id, date=d3).first()
            if existing:
                existing.slot1 = s3_1
                existing.slot2 = s3_2
            else:
                db.session.add(Availablity(doc_id=current_user.id, date=d3, slot1=s3_1, slot2=s3_2))

        # 4
        d4 = request.form.get("date4")
        if d4:
            try:
                d4 = date.fromisoformat(d4)
            except Exception:
                d4 = None
        s4_1 = True if request.form.get("d4s1") else False
        s4_2 = True if request.form.get("d4s2") else False
        if d4:
            existing = Availablity.query.filter_by(doc_id=current_user.id, date=d4).first()
            if existing:
                existing.slot1 = s4_1
                existing.slot2 = s4_2
            else:
                db.session.add(Availablity(doc_id=current_user.id, date=d4, slot1=s4_1, slot2=s4_2))

        # 5
        d5 = request.form.get("date5")
        if d5:
            try:
                d5 = date.fromisoformat(d5)
            except Exception:
                d5 = None
        s5_1 = True if request.form.get("d5s1") else False
        s5_2 = True if request.form.get("d5s2") else False
        if d5:
            existing = Availablity.query.filter_by(doc_id=current_user.id, date=d5).first()
            if existing:
                existing.slot1 = s5_1
                existing.slot2 = s5_2
            else:
                db.session.add(Availablity(doc_id=current_user.id, date=d5, slot1=s5_1, slot2=s5_2))

        # 6
        d6 = request.form.get("date6")
        if d6:
            try:
                d6 = date.fromisoformat(d6)
            except Exception:
                d6 = None
        s6_1 = True if request.form.get("d6s1") else False
        s6_2 = True if request.form.get("d6s2") else False
        if d6:
            existing = Availablity.query.filter_by(doc_id=current_user.id, date=d6).first()
            if existing:
                existing.slot1 = s6_1
                existing.slot2 = s6_2
            else:
                db.session.add(Availablity(doc_id=current_user.id, date=d6, slot1=s6_1, slot2=s6_2))

        # 7
        d7 = request.form.get("date7")
        if d7:
            try:
                d7 = date.fromisoformat(d7)
            except Exception:
                d7 = None
        s7_1 = True if request.form.get("d7s1") else False
        s7_2 = True if request.form.get("d7s2") else False
        if d7:
            existing = Availablity.query.filter_by(doc_id=current_user.id, date=d7).first()
            if existing:
                existing.slot1 = s7_1
                existing.slot2 = s7_2
            else:
                db.session.add(Availablity(doc_id=current_user.id, date=d7, slot1=s7_1, slot2=s7_2))

        db.session.commit()
        flash("Availability saved.", "success")
        return redirect(f"/doctor/{session.get('doctor_username')}")
        #earlier I tried loop but I was having so many errors for applying this code.

    return render_template("doc_availablity.html", current_user=current_user)

@app.route("/completed/<appointment_id>")
def completed(appointment_id):
    this_appointment = Appointment.query.filter_by(id=appointment_id).first()
    if this_appointment:
        this_appointment.completed = True
        db.session.commit()
        if this_appointment.completed:
            flash(f"Appointment id. {this_appointment.id} is marked as completed.", "success")

        return redirect(url_for("doctor", username=session.get("doctor_username")))

    return redirect(url_for("doctor", username=session.get("doctor_username")))

@app.route("/cancelled/<appointment_id>")
def cancelled(appointment_id):
    this_appointment = Appointment.query.filter_by(id=appointment_id).first()
    if this_appointment:
        this_appointment.cancelled = True
        db.session.commit()
        if this_appointment.cancelled:
            flash(f"Appointment id. {this_appointment.id} has been cancelled.", "danger")

        return redirect(url_for("doctor", username=session.get("doctor_username")))

    return redirect(url_for("doctor", username=session.get("doctor_username")))

@app.route("/cancel/<appointment_id>")
def cancel(appointment_id):
    this_appointment = Appointment.query.filter_by(id=appointment_id).first()
    if this_appointment:
        this_appointment.cancelled = True
        db.session.commit()
        if this_appointment.cancelled:
            flash(f"Appointment id. {this_appointment.id} has been cancelled.", "danger")

        return redirect(url_for("patient", username=session.get("patient_username")))

    return redirect(url_for("patient", username=session.get("patient_username")))

@app.route("/patient/<username>", methods=['GET','POST'])
@login_required
def patient(username):
    this_user = User.query.filter_by(username=username,type='user').first()
    all_departments = Department.query.all()
    upcoming_appointments = Appointment.query.filter_by(
        user_id=this_user.id, 
        completed=False ).order_by(Appointment.date.desc()).all()
    
    all_appointments = Appointment.query.filter_by(user_id=this_user.id).order_by(Appointment.date.desc()).all()
    

    return render_template(
        "patient_dash.html", 
        this_user=this_user, 
        all_departments=all_departments, 
        upcoming_appointments=upcoming_appointments, 
        all_appointments=all_appointments)

@app.route("/department/<department_id>", methods=['GET','POST'])
def departments(department_id):
    session['department_session_id'] = department_id
    department = Department.query.filter_by(id=department_id).first()
    all_doctors = Doctor.query.filter_by(dept_id=department_id).all()

    return render_template("department.html", department=department, all_doctors=all_doctors)

@app.route("/doctor-profile/<doc_id>")
def doctor_profile(doc_id):
    doctor = Doctor.query.filter_by(id=doc_id).first()

    return render_template("doctor_profile.html", doctor=doctor)

@app.route("/book-appointment/<int:doc_id>", methods=['GET','POST'])
def book_appointment(doc_id):
    doctor = Doctor.query.get_or_404(doc_id)

    # Load all future availability
    available_dates = Availablity.query.filter(
        Availablity.doc_id == doc_id,
        Availablity.date > date.today()
    ).order_by(Availablity.date.asc()).all()

    selected_date_obj = None

    # Step 1: Fetch slots after selecting date
    if request.method == "POST" and request.form.get("action") == "fetch":
        date_id = request.form.get("date_id")
        if date_id:
            selected_date_obj = Availablity.query.get(int(date_id))
        return render_template(
            "book_appointment.html",
            doctor=doctor,
            available_dates=available_dates,
            selected_date_obj=selected_date_obj
        )

    # Step 2: Book appointment
    if request.method == "POST" and request.form.get("action") == "book":
        # ensure logged-in patient
        user_id = session.get("patient_id")
        if not user_id:
            flash("You must be logged in to book an appointment.", "danger")
            return redirect(url_for("login"))

        date_id = request.form.get("date_id")
        slot = request.form.get("slot")
        if not date_id or not slot:
            flash("Please select a date and a slot.", "danger")
            return redirect(url_for("book_appointment", doc_id=doc_id))

        # reload availability row
        selected = Availablity.query.get(int(date_id))
        if not selected:
            flash("Selected date not found.", "danger")
            return redirect(url_for("book_appointment", doc_id=doc_id))

        # check availability right before booking
        if slot == "A" and not selected.slot1:
            flash("Selected slot (A) is no longer available.", "danger")
            return redirect(url_for("book_appointment", doc_id=doc_id))
        if slot == "B" and not selected.slot2:
            flash("Selected slot (B) is no longer available.", "danger")
            return redirect(url_for("book_appointment", doc_id=doc_id))

        # create appointment and mark slot unavailable in same transaction
        new_app = Appointment(
            user_id=user_id,
            doc_id=doctor.id,
            date=selected.date,
            slot=slot,
            completed=False,
            cancelled=False
        )
        db.session.add(new_app)

        if slot == "A":
            selected.slot1 = False
        elif slot == "B":
            selected.slot2 = False

        try:
            db.session.commit()
            flash("Appointment booked successfully!", "success")
            return redirect(url_for("patient", username=session.get("patient_username")))
        except Exception:
            db.session.rollback()
            flash("Could not book appointment. Try again.", "danger")
            return redirect(url_for('book_appointment', doc_id=doc_id))

    # default GET render
    return render_template(
        "book_appointment.html",
        doctor=doctor,
        available_dates=available_dates,
        selected_date_obj=selected_date_obj
    )


@app.route('/view-profile/<user_id>', methods=['GET','POST'])
def view_profile(user_id):
    this_user= User.query.filter_by(id=user_id, type='user').first()
    emergency = Emergency.query.filter_by(user_id=this_user.id).first()

    return render_template ('view_profile.html', this_user=this_user, emergency=emergency)

@app.route('/edit-profile/<user_id>', methods=['GET','POST'])
def edit_profile(user_id):
    this_user= User.query.filter_by(id=user_id, type='user').first()
    emergency = Emergency.query.filter_by(user_id=this_user.id).first()

    if request.method == 'POST':
        name = request.form.get("name")
        email = request.form.get("email").strip()
        e_contact = request.form.get("e_contact")
        e_number= request.form.get("e_number")

        user_email = User.query.filter(
            User.email.ilike(email),
            User.id != user_id 
        ).first()

        if user_email:
            flash("email alredy exists!", "danger")

        else:
            if this_user:
                this_user.name=name
                this_user.email=email
                db.session.commit()

            if emergency:
                emergency.contact_name=e_contact
                emergency.contact_phone=e_number
                db.session.commit()

            else:
                new_emergency = Emergency(user_id=user_id,contact_name=e_contact, contact_phone=e_number)
                db.session.add(new_emergency)
                db.session.commit()
                flash("Emergency Contact Added!", "success")


            flash("Profile details updated successfully!", "success")
            return redirect(f"/view-profile/{this_user.id}")

    return render_template ('edit_profile.html', this_user=this_user, emergency=emergency)


#API routes
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json()  # read JSON body

    if not data:
        return {"status": "error", "message": "No JSON received"}, 400

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return {"status": "error", "message": "Missing username or password"}, 400

    user = User.query.filter_by(username=username).first()

    if not user:
        return {"status": "error", "message": "User not found"}, 404

    # Password check
    if user.password != password:
        return {"status": "error", "message": "Incorrect password"}, 401
    
    return {
        "status": "success",
        "message": "Login successful",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "type": user.type
        }
    }, 200

@app.route("/api/doctor/appointments", methods=["POST"])
def api_doctor_appointments():

    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "")

    if not username or not password:
        return {"status": "error", "message": "Missing username or password"}, 400

    # Find doctor by username
    doctor = Doctor.query.filter_by(username=username).first()
    if not doctor:
        return {"status": "error", "message": "Doctor not found"}, 404


    if not hasattr(doctor, "password") or doctor.password != password:
        return {"status": "error", "message": "Invalid credentials"}, 401

    appts = Appointment.query.filter_by(doc_id=doctor.id).order_by(Appointment.date.asc()).all()

    out = []
    for a in appts:
        #patient info
        patient = User.query.get(a.user_id) if a.user_id else None

        out.append({
            "id": a.id,
            "date": a.date.isoformat() if a.date else None,
            "slot": a.slot,
            "completed": bool(a.completed),
            "cancelled": bool(a.cancelled),
            "patient": {
                "id": patient.id,
                "username": patient.username,
                "name": patient.name,
                "email": patient.email
            } if patient else None
        })

    return {
        "status": "success",
        "doctor": {"id": doctor.id, "username": doctor.username, "name": getattr(doctor, "name", None)},
        "appointments": out
    }, 200

@app.route("/api/all-doctors", methods=['POST'])
def api_all_doctors():

    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return {"status": "error", "message": "Missing manager username or password"}, 400

    # find user and type == manager
    manager = User.query.filter_by(username=username, type="manager").first()
    if not manager:
        return {"status": "error", "message": "Manager not found or not authorized"}, 404

    # yo password checks!!
    if not (manager, "password") or manager.password != password:
        return {"status": "error", "message": "Invalid credentials"}, 401

    # fetch all doctors with department names
    doctors = Doctor.query.order_by(Doctor.id.asc()).all()

    out = []
    for d in doctors:
        out.append({
            "id": d.id,
            "name": d.name,
            "username": d.username,
            "department_id": d.dept_id,
            "department_name": d.department.name if d.department else None
        })

    return {"status": "success", "doctors": out}, 200

@app.route("/api/all-patients", methods=['POST'])
def api_all_patients():

    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return {"status": "error", "message": "Missing manager username or password"}, 400

    # find user and type == manager
    manager = User.query.filter_by(username=username, type="manager").first()
    if not manager:
        return {"status": "error", "message": "Manager not found or not authorized"}, 404

    # yo password checks!!
    if not (manager, "password") or manager.password != password:
        return {"status": "error", "message": "Invalid credentials"}, 401

    # fetch all patient
    patients = User.query.filter_by(type='user').all()

    out = []
    for p in patients:
        out.append({
            "id": p.id,
            "name": p.name,
            "username": p.username,
        })

    return {"status": "success", "Patients": out}, 200



#Finally the project is over
#Created by SARTHAK CHAUDHARY
