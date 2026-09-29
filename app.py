from flask import Flask
from flask_login import LoginManager
from application.database import db
app = None

login_manager = LoginManager()

def create_app():
    app = Flask(__name__)

    #flask_login 
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    @login_manager.user_loader
    def load_user(user_id):
        if not user_id:
            return None

        # try User table
        try:
            uid = int(user_id)
        except Exception:
            # user_id might be a string that isn't numeric; return None
            return None

        user = User.query.get(uid)
        if user:
            return user

        # fallback: try Doctor table
        return Doctor.query.get(uid)

    app.debug = True
    app.secret_key = "fj23Nf9sdf0234r2Nf2#NFSDF9234fnsdfnsdf"
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hms.sqlite3'
    db.init_app(app)
    app.app_context().push()
    return app

app = create_app()

from application.controllers import *

import os
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash


if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        # Only run the injection of manager in the child process of the reloader (prevents double-run)
        # If you run with use_reloader=False, this condition still allows injecting the manager.
        if os.environ.get('WERKZEUG_RUN_MAIN') == 'true' or not app.debug:
            manager_username = 'manager1'
            manager_email = 'manager1@user.com'
            manager_password = 'manager123'

            # normalize so that there are no ambuguities in it, strip removed extra space
            # lower() it makes sure that the email is in lowercase
            norm_email = manager_email.strip().lower()

            # defensive query: username OR email (normalized)
            existing = User.query.filter(or_(
                User.username == manager_username,
                (User.email != None) & (db.func.lower(db.func.trim(User.email)) == norm_email)
            )).first()

            if existing:
                # exact match -> nothing to do
                if existing.username == manager_username and (existing.email or "").strip().lower() == norm_email:
                    print ("Manager already exists - skipping creation.")

                else:
                    # conflict: decide policy (here we update the record to manager credentials)
                    print("Found conflicting user — updating to manager credentials.")
                    existing.username = manager_username
                    existing.email = norm_email

                    if hasattr(existing, "password_hash"):
                        existing.password_hash = generate_password_hash(manager_password)

                    else:
                        existing.password = manager_password
                        
                    try:
                        db.session.commit()
                        print("Existing user updated.")
                    except IntegrityError as e:
                        db.session.rollback()
                        print("Could not update existing user due to IntegrityError:", e)

            else:
                #Create new manager safely!
                try:
                    Manager = User(username=manager_username,
                                   email=norm_email,
                                   password=manager_password,
                                   type="manager")
                    
                    db.session.add(Manager)
                    db.session.commit()
                    print("Manager Created Successfully!")

                except IntegrityError as e:
                    db.session.rollback()
                    print("Insertion failed (IntegrityError):", e)

    app.run(debug=True)


    #Finally I'm done with the project and I really loved working on it!!!!!