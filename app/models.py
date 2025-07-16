from app import db
from werkzeug.security import generate_password_hash

# User Master
class VP_USR_M(db.Model):
    VP_USR_USER_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    VP_USR_USERNAME = db.Column(db.String(255), nullable=False)
    VP_USR_EMAIL = db.Column(db.String(255), nullable=False, unique=True)
    VP_USR_PASSWORD = db.Column(db.String(255), nullable=False)
    VP_USR_ROLE = db.Column(db.String(10), default='user')

    reservations = db.relationship('VP_PR_RE_T', back_populates='user', cascade='all, delete-orphan')


# Location Master
class VP_PR_LOC_M(db.Model):
    VP_PR_LT_LOC_ID = db.Column(db.String(10), primary_key=True)
    VP_PR_LT_CODE = db.Column(db.Integer, nullable=False)
    VP_PR_LT_NAME = db.Column(db.String(100), nullable=False)

    lots = db.relationship('VP_PR_LT_M', back_populates='location', cascade='all, delete-orphan')


# Parking Lot Master
class VP_PR_LT_M(db.Model):
    VP_PR_LT_ID = db.Column(db.String(10), primary_key=True)
    VP_PR_LT_LOC_ID = db.Column(db.String(10), db.ForeignKey('vp_pr_loc_m.VP_PR_LT_LOC_ID'), nullable=False)
    VP_PR_LT_HOUR = db.Column(db.Integer, nullable=False)
    VP_PR_LT_SPOTS = db.Column(db.Integer, nullable=False)
    VP_PR_LT_ADDRESS = db.Column(db.String(255), nullable=False)

    location = db.relationship('VP_PR_LOC_M', back_populates='lots')
    spots = db.relationship('VP_PR_SP_M', back_populates='lot', cascade='all, delete-orphan')


# Parking Spot Master
class VP_PR_SP_M(db.Model):
    VP_PR_SP_SP_ID = db.Column(db.String(10), primary_key=True)
    VP_PR_SP_LT_ID = db.Column(db.String(10), db.ForeignKey('vp_pr_lt_m.VP_PR_LT_ID'), nullable=False)
    VP_PR_SP_STATUS = db.Column(db.String(20), nullable=False)

    lot = db.relationship('VP_PR_LT_M', back_populates='spots')
    reservations = db.relationship('VP_PR_RE_T', back_populates='spot', cascade='all, delete-orphan')


# Reservation Table
class VP_PR_RE_T(db.Model):
    VP_PR_RE_ID = db.Column(db.String(10), primary_key=True)
    VP_PR_RE_SP_ID = db.Column(db.String(10), db.ForeignKey('vp_pr_sp_m.VP_PR_SP_SP_ID'), nullable=False)
    VP_PR_RE_USER_ID = db.Column(db.String(10), db.ForeignKey('vp_usr_m.VP_USR_USER_ID'), nullable=False)
    VP_PR_RE_ENT_TIME = db.Column(db.DateTime, nullable=False)
    VP_PR_RE_EXT_TIME = db.Column(db.DateTime, nullable=False)
    VP_PR_RE_COST = db.Column(db.Integer, nullable=False)
    VP_PR_RE_VH_NO = db.Column(db.String(20), nullable=False)

    user = db.relationship('VP_USR_M', back_populates='reservations')
    spot = db.relationship('VP_PR_SP_M', back_populates='reservations')


def create_admin():
    if not(VP_USR_M.query.filter_by(VP_USR_USERNAME="admin").first()):
        admin=VP_USR_M(
            VP_USR_USERNAME = "admin",
            VP_USR_EMAIL = "24f2008926@ds.study.iitm.ac.in",
            VP_USR_PASSWORD = generate_password_hash("admin123"),
            VP_USR_ROLE = "admin")
        db.session.add(admin)
        db.session.commit()