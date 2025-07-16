from datetime import datetime
from sqlalchemy import func
from app import db, create_app
from app.models import VP_USR_M, VP_PR_RE_T, VP_PR_SP_M, VP_PR_LT_M, VP_PR_LOC_M
from services import celery_service
from services.email_service import send_html_email
from services.email_service import send_html_email_with_attachment


def get_flask_app():
    """Create and return a Flask app instance for Celery tasks"""
    return create_app()

@celery_service.task()
def send_daily_reminders():
    app = get_flask_app()
    with app.app_context(): 
        print(f"Starting daily reminders task at {datetime.now()}")
        today = datetime.now().date()


        booked_users = db.session.query(VP_PR_RE_T.VP_PR_RE_USER_ID).filter(
            func.date(VP_PR_RE_T.VP_PR_RE_ENT_TIME) == today
        ).distinct()


        users = VP_USR_M.query.filter(
            VP_USR_M.VP_USR_ROLE == 'user',
            ~VP_USR_M.VP_USR_USER_ID.in_(booked_users)
        ).all()

        print(f"Found {len(users)} users who haven't booked today")

        if VP_PR_LT_M.query.count() == 0:
            print("No parking lots available, skipping reminders")
            return {"message": "No parking lots available"}

        emails_sent = 0
        for user in users:
            try:
                subject = "Reminder: Book Your Parking Spot"
                body = f"""
                <h3>Hello {user.VP_USR_USERNAME},</h3>
                <p>You haven't booked a parking spot for today ({datetime.now().strftime('%Y-%m-%d')}).</p>
                <p>Don't miss out on securing your parking space!</p>
                <p>Click <a href="http://localhost:5173/login">here</a> to book now.</p>
                <p>Best regards,<br>Parking Management Team</p>
                """
                
                print(f"Sending reminder email to {user.VP_USR_EMAIL}")

                send_html_email.delay(body, f"{user.VP_USR_EMAIL}", subject, "24f2008926@ds.study.iitm.ac.in")
                emails_sent += 1
                
            except Exception as e:
                print(f"Error sending email to {user.VP_USR_EMAIL}: {str(e)}")
                continue
        
        print(f"Daily reminders task completed. Sent {emails_sent} emails.")
        return {"message": f"Sent {emails_sent} reminder emails"}


@celery_service.task
def send_monthly_user_reports():
    app = get_flask_app()
    with app.app_context():
        print(f"Starting monthly user reports task at {datetime.now()}")
        now = datetime.now()
        start_date = datetime(now.year, now.month - 1, 1) if now.month > 1 else datetime(now.year - 1, 12, 1)
        end_date = datetime(now.year, now.month, 1)



        users = VP_USR_M.query.filter_by(VP_USR_ROLE='user').all()
        reports_sent = 0

        for user in users:
            try:
                reservations = VP_PR_RE_T.query.filter(
                    VP_PR_RE_T.VP_PR_RE_USER_ID == user.VP_USR_USER_ID,
                    VP_PR_RE_T.VP_PR_RE_ENT_TIME >= start_date,
                    VP_PR_RE_T.VP_PR_RE_ENT_TIME < end_date
                ).all()

                if not reservations:
                    print(f"No reservations found for user {user.VP_USR_EMAIL}")
                    continue

                most_used_lot = db.session.query(
                    VP_PR_LT_M.VP_PR_LT_ADDRESS,
                    func.count().label('usage')
                ).join(VP_PR_SP_M, VP_PR_LT_M.VP_PR_LT_ID == VP_PR_SP_M.VP_PR_SP_LT_ID
                ).join(VP_PR_RE_T, VP_PR_SP_M.VP_PR_SP_SP_ID == VP_PR_RE_T.VP_PR_RE_SP_ID
                ).filter(
                    VP_PR_RE_T.VP_PR_RE_USER_ID == user.VP_USR_USER_ID,
                    VP_PR_RE_T.VP_PR_RE_ENT_TIME >= start_date,
                    VP_PR_RE_T.VP_PR_RE_ENT_TIME < end_date
                ).group_by(VP_PR_LT_M.VP_PR_LT_ADDRESS
                ).order_by(func.count().desc()).first()

                total_cost = sum(r.VP_PR_RE_COST for r in reservations)

                subject = "Your Monthly Parking Summary"
                body = f"""
                <h2>Hi {user.VP_USR_USERNAME},</h2>
                <p>Here's your parking activity for last month:</p>
                <ul>
                    <li><strong>Total Bookings:</strong> {len(reservations)}</li>
                    <li><strong>Most Used Lot:</strong> {most_used_lot[0] if most_used_lot else 'N/A'}</li>
                    <li><strong>Total Spent:</strong> ₹{total_cost}</li>
                </ul>
                <p>Thank you for using our service!</p>
                """
                
                print(f"Sending monthly report to {user.VP_USR_EMAIL}")
                send_html_email.delay(body, user.VP_USR_EMAIL, subject, "24f2008926@ds.study.iitm.ac.in")
                reports_sent += 1
                
            except Exception as e:
                print(f"Error sending monthly report to {user.VP_USR_EMAIL}: {str(e)}")
                continue
        
        print(f"Monthly user reports task completed. Sent {reports_sent} reports.")
        return {"message": f"Sent {reports_sent} monthly reports"}


@celery_service.task
def send_admin_monthly_report():
    app = get_flask_app()
    with app.app_context():  
        print(f"Starting admin monthly report task at {datetime.now()}")
        now = datetime.now()
        start_date = datetime(now.year, now.month - 1, 1) if now.month > 1 else datetime(now.year - 1, 12, 1)
        end_date = datetime(now.year, now.month, 1)

        total_reservations = VP_PR_RE_T.query.filter(
            VP_PR_RE_T.VP_PR_RE_ENT_TIME >= start_date,
            VP_PR_RE_T.VP_PR_RE_ENT_TIME < end_date
        ).count()

        total_earnings = db.session.query(func.sum(VP_PR_RE_T.VP_PR_RE_COST)).filter(
            VP_PR_RE_T.VP_PR_RE_ENT_TIME >= start_date,
            VP_PR_RE_T.VP_PR_RE_ENT_TIME < end_date
        ).scalar() or 0

        most_used_lot = db.session.query(
            VP_PR_LT_M.VP_PR_LT_ADDRESS,
            func.count().label("usage")
        ).join(VP_PR_SP_M, VP_PR_LT_M.VP_PR_LT_ID == VP_PR_SP_M.VP_PR_SP_LT_ID
        ).join(VP_PR_RE_T, VP_PR_SP_M.VP_PR_SP_SP_ID == VP_PR_RE_T.VP_PR_RE_SP_ID
        ).filter(
            VP_PR_RE_T.VP_PR_RE_ENT_TIME >= start_date,
            VP_PR_RE_T.VP_PR_RE_ENT_TIME < end_date
        ).group_by(VP_PR_LT_M.VP_PR_LT_ADDRESS
        ).order_by(func.count().desc()).first()

        inactive_users = VP_USR_M.query.filter_by(VP_USR_ROLE='user').outerjoin(
            VP_PR_RE_T, VP_USR_M.VP_USR_USER_ID == VP_PR_RE_T.VP_PR_RE_USER_ID
        ).group_by(VP_USR_M.VP_USR_USER_ID).having(func.count(VP_PR_RE_T.VP_PR_RE_ID) == 0).count()

        subject = "Admin: Monthly System Summary"
        body = f"""
        <h2>System Monthly Report</h2>
        <ul>
            <li><strong>Total Bookings:</strong> {total_reservations}</li>
            <li><strong>Total Revenue:</strong> ₹{total_earnings}</li>
            <li><strong>Most Used Lot:</strong> {most_used_lot[0] if most_used_lot else "N/A"}</li>
            <li><strong>Inactive Users:</strong> {inactive_users}</li>
        </ul>
        """
        
        try:
            print("Sending admin monthly report")
            send_html_email.delay(body, "24f2008926@ds.study.iitm.ac.in", subject, "24f2008926@ds.study.iitm.ac.in")
            print("Admin monthly report task completed successfully")
            return {"message": "Admin monthly report sent successfully"}
        except Exception as e:
            print(f"Error sending admin monthly report: {str(e)}")
            return {"error": str(e)}


@celery_service.task(name="services.tasks.send_reservation_email")
def send_reservation_email(to_email, subject, username, body_content):
    print(f"Sending reservation email to {to_email}")
    html_body = f"""
    <h3>Hello {username},</h3>
    {body_content}
    <p>Thank you for using our parking service!</p>
    """
    try:

        send_html_email(html_body, to_email, subject, "24f2008926@ds.study.iitm.ac.in")
        print(f"Reservation email sent successfully to {to_email}")
        return {"message": f"Email sent to {to_email}"}
    except Exception as e:
        print(f"Error sending reservation email to {to_email}: {str(e)}")
        return {"error": str(e)}
    
import csv
import io

@celery_service.task
def export_and_email_all_data():
    app = get_flask_app()
    with app.app_context():
        admin = VP_USR_M.query.filter_by(VP_USR_ROLE="admin").first()
        if not admin:
            print("Admin user not found.")
            return {"error": "No admin found"}

        output = io.StringIO()
        writer = csv.writer(output)

        # Users
        writer.writerow(["=== USERS ==="])
        writer.writerow(["ID", "Username", "Email", "Role"])
        for user in VP_USR_M.query.all():
            writer.writerow([user.VP_USR_USER_ID, user.VP_USR_USERNAME, user.VP_USR_EMAIL, user.VP_USR_ROLE])
        writer.writerow([])

        # Locations
        writer.writerow(["=== LOCATIONS ==="])
        writer.writerow(["ID", "Code", "Name"])
        for loc in VP_PR_LOC_M.query.all():
            writer.writerow([loc.VP_PR_LT_LOC_ID, loc.VP_PR_LT_CODE, loc.VP_PR_LT_NAME])
        writer.writerow([])

        # Lots
        writer.writerow(["=== PARKING LOTS ==="])
        writer.writerow(["ID", "Location ID", "Hour Rate", "Total Spots", "Address"])
        for lot in VP_PR_LT_M.query.all():
            writer.writerow([lot.VP_PR_LT_ID, lot.VP_PR_LT_LOC_ID, lot.VP_PR_LT_HOUR, lot.VP_PR_LT_SPOTS, lot.VP_PR_LT_ADDRESS])
        writer.writerow([])

        # Spots
        writer.writerow(["=== PARKING SPOTS ==="])
        writer.writerow(["ID", "Lot ID", "Status"])
        for spot in VP_PR_SP_M.query.all():
            writer.writerow([spot.VP_PR_SP_SP_ID, spot.VP_PR_SP_LT_ID, spot.VP_PR_SP_STATUS])
        writer.writerow([])

        # Reservations
        writer.writerow(["=== RESERVATIONS ==="])
        writer.writerow(["ID", "Spot ID", "User ID", "Entry", "Exit", "Cost", "Vehicle No"])
        for res in VP_PR_RE_T.query.all():
            writer.writerow([
                res.VP_PR_RE_ID,
                res.VP_PR_RE_SP_ID,
                res.VP_PR_RE_USER_ID,
                res.VP_PR_RE_ENT_TIME,
                res.VP_PR_RE_EXT_TIME,
                res.VP_PR_RE_COST,
                res.VP_PR_RE_VH_NO
            ])

        csv_content = output.getvalue()
        output.close()

        subject = "Full App Data Export (CSV)"
        body = f"""
        <p>Hello Admin,</p>
        <p>Please find attached the CSV export of all application data.</p>
        <p>Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        """
        attachment_filename = f"full_data_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        send_html_email_with_attachment.delay(
            body, admin.VP_USR_EMAIL, subject, "24f2008926@ds.study.iitm.ac.in", attachment_filename, csv_content
        )
        return {"message": "CSV data export sent to admin"}

@celery_service.task
def export_user_parking_history(user_id):
    app = get_flask_app()
    with app.app_context():
        user = VP_USR_M.query.get(user_id)
        if not user:
            return {"error": "User not found"}

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow(["Reservation ID", "Spot ID", "Lot Address", "Entry Time", "Exit Time", "Duration (mins)", "Cost", "Remarks"])

        for reservation in user.reservations:
            spot = reservation.spot
            lot = spot.lot if spot else None
            lot_address = lot.VP_PR_LT_ADDRESS if lot else "Unknown"

            duration_minutes = 0
            if reservation.VP_PR_RE_EXT_TIME and reservation.VP_PR_RE_ENT_TIME:
                duration_minutes = int((reservation.VP_PR_RE_EXT_TIME - reservation.VP_PR_RE_ENT_TIME).total_seconds() / 60)

            remarks = "Active" if reservation.VP_PR_RE_EXT_TIME <= reservation.VP_PR_RE_ENT_TIME else "Completed"

            writer.writerow([
                reservation.VP_PR_RE_ID,
                reservation.VP_PR_RE_SP_ID,
                lot_address,
                reservation.VP_PR_RE_ENT_TIME,
                reservation.VP_PR_RE_EXT_TIME,
                duration_minutes,
                reservation.VP_PR_RE_COST,
                remarks
            ])

        csv_content = output.getvalue()
        output.close()

        subject = "Your Parking History Report"
        body = f"""
        <p>Hello {user.VP_USR_USERNAME},</p>
        <p>Attached is your complete parking history till date.</p>
        <p>Requested at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        """
        filename = f"user_parking_report_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        from services.email_service import send_html_email_with_attachment
        send_html_email_with_attachment.delay(
            body, user.VP_USR_EMAIL, subject, "24f2008926@ds.study.iitm.ac.in", filename, csv_content
        )
        return {"message": "User parking report emailed"}
