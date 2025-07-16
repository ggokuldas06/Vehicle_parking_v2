from flask import render_template, request, redirect, url_for, session, flash
from functools import wraps
from werkzeug.security import check_password_hash, generate_password_hash
from app import db
from app.models import VP_USR_M, VP_PR_LOC_M, VP_PR_LT_M, VP_PR_SP_M, VP_PR_RE_T
from flask import request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from app.models import VP_USR_M
import uuid
from datetime import datetime
import redis
import json
import io
import base64
import matplotlib.pyplot as plt
from flask import send_file
from flask import Blueprint, jsonify, send_file
from datetime import datetime, timedelta
import matplotlib
matplotlib.use('Agg')  
import matplotlib.pyplot as plt
import io
import base64
from sqlalchemy import func, desc
from services.email_service import send_html_email
from services.tasks import send_reservation_email


SCOPES = ['https://www.googleapis.com/auth/gmail.send']
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get('user_id')
        user = VP_USR_M.query.filter_by(VP_USR_USER_ID=user_id).first()
        if not user or user.VP_USR_ROLE != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated_function

def user_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        user = VP_USR_M.query.filter_by(VP_USR_USER_ID=user_id).first()
        if not user:
            return jsonify({'error': 'User not found'}), 404
        return f(*args, **kwargs)
    return decorated_function

def init_routes(app):

    cache = redis.StrictRedis(host='localhost', port=6300, decode_responses=True)

    @app.route('/')
    def home():
        return "hello world"
    
    @app.route('/api/register', methods=['POST'])
    def register():
        data = request.json
        if not data:
            return jsonify({"error": "No input data"}), 400

        if VP_USR_M.query.filter_by(VP_USR_EMAIL=data['email']).first():
            return jsonify({"error": "Email already registered"}), 409

        hashed_pw = generate_password_hash(data['password'])

        new_user = VP_USR_M(
            VP_USR_USERNAME=data['username'],
            VP_USR_EMAIL=data['email'],
            VP_USR_PASSWORD=hashed_pw,
            VP_USR_ROLE='user' 
        )

        db.session.add(new_user)
        db.session.commit()

        return jsonify({"message": "Registration successful"})

    @app.route('/api/login', methods=['POST'])
    def login():
        data = request.json
        if not data:
            return jsonify({"error": "No input data"}), 400

        user = VP_USR_M.query.filter_by(VP_USR_EMAIL=data['email']).first()
        if user and check_password_hash(user.VP_USR_PASSWORD, data['password']):
            session['user_id'] = user.VP_USR_USER_ID
            return jsonify({
                "success": True,
                "message": "Login successful",
                "username": user.VP_USR_USERNAME,
                "role": user.VP_USR_ROLE,
                "id": user.VP_USR_USER_ID,
                "user": {
                    "id": user.VP_USR_USER_ID,
                    "username": user.VP_USR_USERNAME,
                    "email": user.VP_USR_EMAIL,
                    "role": user.VP_USR_ROLE
                }
            })
        return jsonify({"error": "Invalid credentials"}), 401

    @app.route('/api/logout', methods=['POST'])
    def logout():
        session.clear()
        return jsonify({"message": "Logged out successfully"})
    
    # location crud
    @app.route('/api/admin/locations', methods=['GET'])
    @admin_required
    def get_locations():
        cache_key = 'admin_locations'
        cache_expiry = 300  

       
        cached_data = cache.get(cache_key)
        if cached_data:
            print("Cache hit!")
            return jsonify(json.loads(cached_data))

        print("Cache miss. Fetching from DB.")
        
        locations = VP_PR_LOC_M.query.all()
        result = [{
            'id': loc.VP_PR_LT_LOC_ID,
            'code': loc.VP_PR_LT_CODE,
            'name': loc.VP_PR_LT_NAME,
            'lots_count': len(loc.lots)
        } for loc in locations]

        
        cache.setex(cache_key, cache_expiry, json.dumps(result))

        return jsonify(result)


    #create location
    @app.route('/api/admin/locations', methods=['POST'])
    @admin_required
    def create_location():
        cache.delete('admin_locations')
        data = request.json
        if not data or not data.get('name') or not data.get('code'):
            return jsonify({'error': 'Name and code are required'}), 400
        
        if VP_PR_LOC_M.query.filter_by(VP_PR_LT_CODE=data['code']).first():
            return jsonify({'error': 'Location code already exists'}), 409
        
        location_id = f"LOC{str(uuid.uuid4())[:7]}"
        new_location = VP_PR_LOC_M(
            VP_PR_LT_LOC_ID=location_id,
            VP_PR_LT_CODE=data['code'],
            VP_PR_LT_NAME=data['name']
        )
        
        db.session.add(new_location)
        db.session.commit()
        
        return jsonify({
            'message': 'Location created successfully',
            'location': {
                'id': new_location.VP_PR_LT_LOC_ID,
                'code': new_location.VP_PR_LT_CODE,
                'name': new_location.VP_PR_LT_NAME
            }
        })

    #update location
    @app.route('/api/admin/locations/<location_id>', methods=['PUT'])
    @admin_required
    def update_location(location_id):
        location = VP_PR_LOC_M.query.get_or_404(location_id)
        data = request.json
        cache.delete('admin_locations')
        if data.get('name'):
            location.VP_PR_LT_NAME = data['name']
        if data.get('code'):
            existing = VP_PR_LOC_M.query.filter_by(VP_PR_LT_CODE=data['code']).first()
            if existing and existing.VP_PR_LT_LOC_ID != location_id:
                return jsonify({'error': 'Location code already exists'}), 409
            location.VP_PR_LT_CODE = data['code']
        
        db.session.commit()
        return jsonify({'message': 'Location updated successfully'})

    @app.route('/api/admin/locations/<location_id>', methods=['DELETE'])
    @admin_required
    def delete_location(location_id):
        cache.delete('admin_locations')
        location = VP_PR_LOC_M.query.get_or_404(location_id)
        lots_count = VP_PR_LT_M.query.filter_by(VP_PR_LT_LOC_ID=location_id).count()
        if lots_count > 0:
            return jsonify({'error': f'Cannot delete location: {lots_count} lots exist'}), 400

        
        db.session.delete(location)
        db.session.commit()
        return jsonify({'message': 'Location deleted successfully'})

    # LOT CRUD 
    @app.route('/api/admin/locations/<location_id>/lots', methods=['GET'])
    @admin_required
    def get_lots(location_id):
        cache_key = f'lots{location_id}'
        cache_expiry = 300
        cached_data = cache.get(cache_key)
        
        if cached_data:
            print("Cache hit!")
            return jsonify(json.loads(cached_data))  
        print("Cache miss. Fetching from DB.")
        lots = VP_PR_LT_M.query.filter_by(VP_PR_LT_LOC_ID=location_id).all()
        result_data = [{
            'id': lot.VP_PR_LT_ID,
            'location_id': lot.VP_PR_LT_LOC_ID,
            'hour_rate': lot.VP_PR_LT_HOUR,
            'total_spots': lot.VP_PR_LT_SPOTS,
            'address': lot.VP_PR_LT_ADDRESS,
            'available_spots': len([s for s in lot.spots if s.VP_PR_SP_STATUS == 'available']),
            'occupied_spots': len([s for s in lot.spots if s.VP_PR_SP_STATUS == 'occupied'])
        } for lot in lots]

        cache.setex(cache_key, cache_expiry, json.dumps(result_data)) 
        return jsonify(result_data)  


    #create lot
    @app.route('/api/admin/locations/<location_id>/lots', methods=['POST'])
    @admin_required
    def create_lot(location_id):
        cache.delete(f'lots{location_id}')
        location = VP_PR_LOC_M.query.get_or_404(location_id)
        
        data = request.json
        if not data or not all(k in data for k in ['hour_rate', 'total_spots', 'address']):
            return jsonify({'error': 'Hour rate, total spots, and address are required'}), 400
        
        lot_id = f"LOT{str(uuid.uuid4())[:7]}"
        new_lot = VP_PR_LT_M(
            VP_PR_LT_ID=lot_id,
            VP_PR_LT_LOC_ID=location_id,
            VP_PR_LT_HOUR=data['hour_rate'],
            VP_PR_LT_SPOTS=data['total_spots'],
            VP_PR_LT_ADDRESS=data['address']
        )
        
        db.session.add(new_lot)
        db.session.flush()  
        
        for i in range(1, data['total_spots'] + 1):
            spot_id = f"{lot_id}SP{str(i).zfill(3)}"
            spot = VP_PR_SP_M(
                VP_PR_SP_SP_ID=spot_id,
                VP_PR_SP_LT_ID=lot_id,
                VP_PR_SP_STATUS='available'
            )
            db.session.add(spot)
        
        db.session.commit()
        
        return jsonify({
            'message': f'Lot created successfully with {data["total_spots"]} spots',
            'lot': {
                'id': new_lot.VP_PR_LT_ID,
                'location_id': new_lot.VP_PR_LT_LOC_ID,
                'hour_rate': new_lot.VP_PR_LT_HOUR,
                'total_spots': new_lot.VP_PR_LT_SPOTS,
                'address': new_lot.VP_PR_LT_ADDRESS
            }
        })

    #update lot
    @app.route('/api/admin/lots/<lot_id>', methods=['PUT'])
    @admin_required
    def update_lot(lot_id):
        lot = VP_PR_LT_M.query.get_or_404(lot_id)
        location_id = lot.VP_PR_LT_LOC_ID
        cache.delete(f'lots{location_id}')
        data = request.json
        
        if data.get('hour_rate'):
            lot.VP_PR_LT_HOUR = data['hour_rate']
        if data.get('address'):
            lot.VP_PR_LT_ADDRESS = data['address']
        

        if data.get('total_spots') and data['total_spots'] != lot.VP_PR_LT_SPOTS:
            new_count = data['total_spots']
            current_count = lot.VP_PR_LT_SPOTS
            
            if new_count > current_count:
                for i in range(current_count + 1, new_count + 1):
                    spot_id = f"{lot_id}SP{str(i).zfill(3)}"
                    spot = VP_PR_SP_M(
                        VP_PR_SP_SP_ID=spot_id,
                        VP_PR_SP_LT_ID=lot_id,
                        VP_PR_SP_STATUS='available'
                    )
                    db.session.add(spot)
            elif new_count < current_count:

                spots_to_remove = VP_PR_SP_M.query.filter_by(VP_PR_SP_LT_ID=lot_id).filter(
                    VP_PR_SP_M.VP_PR_SP_SP_ID.like(f"{lot_id}SP%")
                ).order_by(VP_PR_SP_M.VP_PR_SP_SP_ID.desc()).limit(current_count - new_count).all()
                
                for spot in spots_to_remove:
                    if spot.VP_PR_SP_STATUS == 'occupied':
                        return jsonify({'error': f'Cannot reduce spots: Spot {spot.VP_PR_SP_SP_ID} is occupied'}), 400
                    db.session.delete(spot)
            
            lot.VP_PR_LT_SPOTS = new_count
        
        db.session.commit()
        return jsonify({'message': 'Lot updated successfully'})

    #delete lot
    @app.route('/api/admin/lots/<lot_id>', methods=['DELETE'])
    @admin_required
    def delete_lot(lot_id):
        lot = VP_PR_LT_M.query.get_or_404(lot_id)
        location_id = lot.VP_PR_LT_LOC_ID
        cache.delete(f'lots{location_id}')
        occupied_spots = VP_PR_SP_M.query.filter_by(
            VP_PR_SP_LT_ID=lot_id, 
            VP_PR_SP_STATUS='occupied'
        ).count()
        
        if occupied_spots > 0:
            return jsonify({'error': f'Cannot delete lot: {occupied_spots} spots are currently occupied'}), 400
        
        db.session.delete(lot)
        db.session.commit()
        return jsonify({'message': 'Lot deleted successfully'})

    # SPOT DETAILS
    @app.route('/api/admin/lots/<lot_id>/spots', methods=['GET'])
    @admin_required
    def get_lot_spots(lot_id):
        cache_key=f'spots{lot_id}'
        cache_expiry=300
        cached_data = cache.get(cache_key)
        if(cached_data):
            print("Cache hit!")
            return jsonify(json.loads(cached_data))
        print("Cache miss. Fetching from DB.")
        spots = VP_PR_SP_M.query.filter_by(VP_PR_SP_LT_ID=lot_id).all()
        result = jsonify([{
            'id': spot.VP_PR_SP_SP_ID,
            'lot_id': spot.VP_PR_SP_LT_ID,
            'status': spot.VP_PR_SP_STATUS,
            'current_reservation': {
                'id': spot.reservations[0].VP_PR_RE_ID,
                'user_id': spot.reservations[0].VP_PR_RE_USER_ID,
                'vehicle_no': spot.reservations[0].VP_PR_RE_VH_NO,
                'entry_time': spot.reservations[0].VP_PR_RE_ENT_TIME.isoformat(),
                'exit_time': spot.reservations[0].VP_PR_RE_EXT_TIME.isoformat(),
                'cost': spot.reservations[0].VP_PR_RE_COST
            } if spot.reservations and spot.VP_PR_SP_STATUS == 'occupied' else None
        } for spot in spots])
        cache.setex(cache_key, cache_expiry, json.dumps(result))
        return result

    # USER MANAGEMENT
    @app.route('/api/admin/users', methods=['GET'])
    @admin_required
    def get_users():
        users = VP_USR_M.query.all()
        return jsonify([{
            'id': user.VP_USR_USER_ID,
            'username': user.VP_USR_USERNAME,
            'email': user.VP_USR_EMAIL,
            'role': user.VP_USR_ROLE,
            'total_reservations': len(user.reservations),
            'active_reservations': len([r for r in user.reservations if r.VP_PR_RE_EXT_TIME < datetime.now()])
        } for user in users])

    # DASHBOARD STATS
    @app.route('/api/admin/dashboard/stats', methods=['GET'])
    @admin_required
    def get_dashboard_stats():
        cache_key = 'dashboard_stats'
        cache_expiry = 60  
        cached_data = cache.get(cache_key)
        if cached_data:
            print("Cache hit for dashboard stats")
            return jsonify(json.loads(cached_data))

        print("Cache miss. Fetching fresh stats from DB.")

        total_locations = VP_PR_LOC_M.query.count()
        total_lots = VP_PR_LT_M.query.count()
        total_spots = VP_PR_SP_M.query.count()
        occupied_spots = VP_PR_SP_M.query.filter_by(VP_PR_SP_STATUS='occupied').count()
        total_users = VP_USR_M.query.filter_by(VP_USR_ROLE='user').count()
        active_reservations = 0

        stats = {
            'total_locations': total_locations,
            'total_lots': total_lots,
            'total_spots': total_spots,
            'occupied_spots': occupied_spots,
            'available_spots': total_spots - occupied_spots,
            'occupancy_rate': round((occupied_spots / total_spots * 100) if total_spots > 0 else 0, 1),
            'total_users': total_users,
            'active_reservations': active_reservations
        }

        cache.setex(cache_key, cache_expiry, json.dumps(stats))

        return jsonify(stats)

    
    @app.route('/api/user/locations', methods=['GET'])
    @user_required
    def get_user_locations():
        locations = VP_PR_LOC_M.query.all()
        return jsonify([{
            'id': loc.VP_PR_LT_LOC_ID,
            'code': loc.VP_PR_LT_CODE,
            'name': loc.VP_PR_LT_NAME,
            'lots_count': len(loc.lots)
        } for loc in locations])

    @app.route('/api/user/locations/<location_id>/lots', methods=['GET'])
    @user_required
    def get_user_lots(location_id):
        lots = VP_PR_LT_M.query.filter_by(VP_PR_LT_LOC_ID=location_id).all()
        return jsonify([{
            'id': lot.VP_PR_LT_ID,
            'location_id': lot.VP_PR_LT_LOC_ID,
            'hour_rate': lot.VP_PR_LT_HOUR,
            'total_spots': lot.VP_PR_LT_SPOTS,
            'address': lot.VP_PR_LT_ADDRESS,
            'available_spots': len([s for s in lot.spots if s.VP_PR_SP_STATUS == 'available']),
            'occupied_spots': len([s for s in lot.spots if s.VP_PR_SP_STATUS == 'occupied'])
        } for lot in lots])

    @app.route('/api/user/lots/<lot_id>/spots', methods=['GET'])
    @user_required
    def get_user_lot_spots(lot_id):
        user_id = session.get('user_id')
        spots = VP_PR_SP_M.query.filter_by(VP_PR_SP_LT_ID=lot_id).all()
        
        result = []
        for spot in spots:
            spot_data = {
                'id': spot.VP_PR_SP_SP_ID,
                'lot_id': spot.VP_PR_SP_LT_ID,
                'status': spot.VP_PR_SP_STATUS,
                'current_reservation': None
            }
            if spot.reservations and spot.VP_PR_SP_STATUS == 'occupied':
                active_reservation = max(spot.reservations, key=lambda r: r.VP_PR_RE_ENT_TIME)
                spot_data['current_reservation'] = {
                    'id': active_reservation.VP_PR_RE_ID,
                    'user_id': active_reservation.VP_PR_RE_USER_ID,
                    'vehicle_no': active_reservation.VP_PR_RE_VH_NO,
                    'entry_time': active_reservation.VP_PR_RE_ENT_TIME.isoformat(),
                    'exit_time': active_reservation.VP_PR_RE_EXT_TIME.isoformat(),
                    'cost': active_reservation.VP_PR_RE_COST,
                    'is_my_reservation': active_reservation.VP_PR_RE_USER_ID == str(user_id)
                }
            
            result.append(spot_data)
        
        return jsonify(result)
    
    @app.route('/api/user/reserve', methods=['POST'])
    @user_required
    def reserve_spot():
        user_id = session.get('user_id')
        data = request.json

        if not data or not data.get('lot_id') or not data.get('vehicle_no'):
            return jsonify({'error': 'Lot ID and vehicle number are required'}), 400

        lot_id = data['lot_id']
        vehicle_no = data['vehicle_no']

        active_reservation = VP_PR_RE_T.query.filter(
        VP_PR_RE_T.VP_PR_RE_USER_ID == str(user_id),
        VP_PR_RE_T.VP_PR_RE_EXT_TIME <= VP_PR_RE_T.VP_PR_RE_ENT_TIME
    ).first()

        if active_reservation:
            return jsonify({'error': 'You already have an active reservation in this lot. Unreserve it before reserving again.'}), 400

                
        
        lot = VP_PR_LT_M.query.get(lot_id)
        if not lot:
            return jsonify({'error': 'Lot not found'}), 404

        
        available_spot = VP_PR_SP_M.query.filter_by(
            VP_PR_SP_LT_ID=lot_id,
            VP_PR_SP_STATUS='available'
        ).first()

        if not available_spot:
            return jsonify({'error': 'No available spots in this lot'}), 400

        reservation_id = f"RES{str(uuid.uuid4())[:7]}"
        entry_time = datetime.now()
        exit_time = entry_time

        new_reservation = VP_PR_RE_T(
            VP_PR_RE_ID=reservation_id,
            VP_PR_RE_SP_ID=available_spot.VP_PR_SP_SP_ID,
            VP_PR_RE_USER_ID=str(user_id),
            VP_PR_RE_ENT_TIME=entry_time,
            VP_PR_RE_EXT_TIME=exit_time,
            VP_PR_RE_COST=0,
            VP_PR_RE_VH_NO=vehicle_no
        )

        available_spot.VP_PR_SP_STATUS = 'occupied'
        db.session.add(new_reservation)
        db.session.commit()

          # Send confirmation email
        user = VP_USR_M.query.get(user_id)
        subject = "Parking Spot Reserved"
        body = f"""
        <h3>Hello {user.VP_USR_USERNAME},</h3>
        <p>You have successfully reserved parking spot <strong>{available_spot.VP_PR_SP_SP_ID}</strong> at:</p>
        <p><strong>Location:</strong> {lot.VP_PR_LT_ADDRESS}<br>
        <strong>Vehicle:</strong> {vehicle_no}<br>
        <strong>Time:</strong> {entry_time.strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>Thank you for using our parking service!</p>
        """
        send_html_email.delay(body, user.VP_USR_EMAIL, subject, "gamerocker1002@gmail.com")

        return jsonify({
            'message': 'Spot reserved successfully',
            'reservation': {
                'id': reservation_id,
                'spot_id': available_spot.VP_PR_SP_SP_ID,
                'entry_time': entry_time.isoformat(),
                'vehicle_no': vehicle_no,
                'hourly_rate': lot.VP_PR_LT_HOUR
            }
        })


    @app.route('/api/user/unreserve', methods=['POST'])
    @user_required
    def unreserve_spot():
        user_id = session.get('user_id')
        data = request.json

        if not data or not data.get('spot_id'):
            return jsonify({'error': 'Spot ID is required'}), 400

        spot_id = data['spot_id']
        spot = VP_PR_SP_M.query.get(spot_id)
        if not spot:
            return jsonify({'error': 'Spot not found'}), 404

        active_reservation = None
        for reservation in spot.reservations:
            if (reservation.VP_PR_RE_USER_ID == str(user_id) and 
                reservation.VP_PR_RE_EXT_TIME <= reservation.VP_PR_RE_ENT_TIME):
                active_reservation = reservation
                break

        if not active_reservation:
            return jsonify({'error': 'No active reservation found for this spot'}), 404

        exit_time = datetime.now()
        entry_time = active_reservation.VP_PR_RE_ENT_TIME
        duration_minutes = int((exit_time - entry_time).total_seconds() / 60)

        lot = VP_PR_LT_M.query.get(spot.VP_PR_SP_LT_ID)
        hourly_rate = lot.VP_PR_LT_HOUR
        hours_used = max(1, (duration_minutes + 59) // 60)
        total_cost = hours_used * hourly_rate

        active_reservation.VP_PR_RE_EXT_TIME = exit_time
        active_reservation.VP_PR_RE_COST = total_cost
        spot.VP_PR_SP_STATUS = 'available'

        db.session.commit()

        # Send release confirmation email
        user = VP_USR_M.query.get(user_id)
        subject = "Parking Spot Unreserved"
        body = f"""
        <h3>Hello {user.VP_USR_USERNAME},</h3>
        <p>You have successfully unreserved parking spot <strong>{spot_id}</strong>.</p>
        <p><strong>Location:</strong> {lot.VP_PR_LT_ADDRESS}<br>
        <strong>Duration:</strong> {duration_minutes // 60}h {duration_minutes % 60}m<br>
        <strong>Cost:</strong> ₹{total_cost}<br>
        <strong>Exit Time:</strong> {exit_time.strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>We hope to see you again soon!</p>
        """
        send_html_email.delay(body, user.VP_USR_EMAIL, subject, "gamerocker1002@gmail.com")

        return jsonify({
            'message': 'Spot unreserved successfully',
            'duration': f"{duration_minutes // 60}h {duration_minutes % 60}m",
            'cost': total_cost,
            'entry_time': entry_time.isoformat(),
            'exit_time': exit_time.isoformat()
        })


    
    @app.route('/api/user/lots/<lot_id>/my-reservations', methods=['GET'])
    @user_required
    def get_my_lot_reservations(lot_id):
        user_id = session.get('user_id')
        
        
        reservations = db.session.query(VP_PR_RE_T, VP_PR_SP_M).join(
            VP_PR_SP_M, VP_PR_RE_T.VP_PR_RE_SP_ID == VP_PR_SP_M.VP_PR_SP_SP_ID
        ).filter(
            VP_PR_SP_M.VP_PR_SP_LT_ID == lot_id,
            VP_PR_RE_T.VP_PR_RE_USER_ID == str(user_id),
            VP_PR_RE_T.VP_PR_RE_EXT_TIME <= VP_PR_RE_T.VP_PR_RE_ENT_TIME  
        ).all()
        
        active_reservations = []
        for reservation, spot in reservations:
            active_reservations.append({
                'spot_id': spot.VP_PR_SP_SP_ID,
                'vehicle_no': reservation.VP_PR_RE_VH_NO,
                'entry_time': reservation.VP_PR_RE_ENT_TIME.isoformat(),
                'reservation_id': reservation.VP_PR_RE_ID
            })
        
        return jsonify(active_reservations)


    


    @app.route('/api/user/reservations', methods=['GET'])
    @user_required
    def get_user_reservations():
        user_id = session.get('user_id')
        
        reservations = VP_PR_RE_T.query.filter_by(VP_PR_RE_USER_ID=str(user_id)).order_by(
            VP_PR_RE_T.VP_PR_RE_ENT_TIME.desc()
        ).all()
        
        result = []
        for reservation in reservations:
            spot = VP_PR_SP_M.query.get(reservation.VP_PR_RE_SP_ID)
            lot = VP_PR_LT_M.query.get(spot.VP_PR_SP_LT_ID) if spot else None
            location = VP_PR_LOC_M.query.get(lot.VP_PR_LT_LOC_ID) if lot else None

            is_active = reservation.VP_PR_RE_EXT_TIME <= reservation.VP_PR_RE_ENT_TIME
            
            duration_minutes = 0
            if not is_active:
                duration_minutes = int((reservation.VP_PR_RE_EXT_TIME - reservation.VP_PR_RE_ENT_TIME).total_seconds() / 60)
            
            result.append({
                'id': reservation.VP_PR_RE_ID,
                'spot_id': reservation.VP_PR_RE_SP_ID,
                'vehicle_no': reservation.VP_PR_RE_VH_NO,
                'entry_time': reservation.VP_PR_RE_ENT_TIME.isoformat(),
                'exit_time': reservation.VP_PR_RE_EXT_TIME.isoformat() if not is_active else None,
                'cost': reservation.VP_PR_RE_COST,
                'duration_minutes': duration_minutes,
                'is_active': is_active,
                'location_name': location.VP_PR_LT_NAME if location else 'Unknown',
                'lot_address': lot.VP_PR_LT_ADDRESS if lot else 'Unknown',
                'hourly_rate': lot.VP_PR_LT_HOUR if lot else 0
            })
        
        return jsonify(result)
    
    @app.route('/api/admin/users/<user_id>/reservations', methods=['GET'])
    def get_users_reservations(user_id):
        try:
            reservations = db.session.query(
                VP_PR_RE_T.VP_PR_RE_ID.label('id'),
                VP_PR_RE_T.VP_PR_RE_ENT_TIME.label('entry_time'),
                VP_PR_RE_T.VP_PR_RE_EXT_TIME.label('exit_time'),
                VP_PR_RE_T.VP_PR_RE_COST.label('cost'),
                VP_PR_RE_T.VP_PR_RE_VH_NO.label('vehicle_no'),
                VP_PR_SP_M.VP_PR_SP_SP_ID.label('spot_id'),
                VP_PR_LT_M.VP_PR_LT_ADDRESS.label('lot_address'),
                VP_PR_LOC_M.VP_PR_LT_NAME.label('location_name')
            ).join(
                VP_PR_SP_M, VP_PR_RE_T.VP_PR_RE_SP_ID == VP_PR_SP_M.VP_PR_SP_SP_ID
            ).join(
                VP_PR_LT_M, VP_PR_SP_M.VP_PR_SP_LT_ID == VP_PR_LT_M.VP_PR_LT_ID
            ).join(
                VP_PR_LOC_M, VP_PR_LT_M.VP_PR_LT_LOC_ID == VP_PR_LOC_M.VP_PR_LT_LOC_ID
            ).filter(
                VP_PR_RE_T.VP_PR_RE_USER_ID == user_id
            ).order_by(
                VP_PR_RE_T.VP_PR_RE_ENT_TIME.desc()
            ).all()
            reservations_data = []
            current_time = datetime.now()
            for reservation in reservations:
                is_active = (reservation.entry_time <= current_time <= reservation.exit_time)
                if reservation.exit_time and reservation.entry_time:
                    duration = (reservation.exit_time - reservation.entry_time).total_seconds() / 60
                else:
                    duration = 0
                reservation_data = {
                    'id': reservation.id,
                    'location_name': reservation.location_name,
                    'lot_address': reservation.lot_address,
                    'vehicle_no': reservation.vehicle_no,
                    'spot_id': reservation.spot_id,
                    'entry_time': reservation.entry_time.isoformat() if reservation.entry_time else None,
                    'exit_time': reservation.exit_time.isoformat() if reservation.exit_time else None,
                    'duration_minutes': int(duration),
                    'cost': reservation.cost,
                    'is_active': is_active
                }
                reservations_data.append(reservation_data)
            return jsonify(reservations_data)
        except Exception as e:
            print(f"Error fetching user reservations: {str(e)}")
            return jsonify({'error': 'Failed to fetch user reservations'}), 500

    @app.route("/send-email", methods=["POST"])
    def send_email():
        subject = request.json.get("subject")
        body = request.json.get("body")
        address = request.json.get("address")
        send_html_email.delay(body,address, subject,"gamerocker1002@gmail.com")
        return jsonify({"message": "Email sent"}), 200
    

    from services.tasks import export_and_email_all_data

    @app.route('/api/admin/export-csv', methods=['POST'])
    @admin_required
    def export_csv_to_email():
        export_and_email_all_data.delay()
        return jsonify({'message': 'Export started. You will receive the CSV via email shortly.'})
    
    from services.tasks import export_user_parking_history

    @app.route('/api/user/export-csv', methods=['POST'])
    @user_required
    def export_user_csv():
        user_id = session.get('user_id')
        export_user_parking_history.delay(user_id)
        return jsonify({'message': 'Export started. You will receive the CSV via email shortly.'})

    @app.route('/api/user/active_reservation', methods=['GET'])
    @user_required
    def get_active_reservation():
        user_id = session.get('user_id')
        
        # Find any reservation where entry_time >= exit_time (i.e., not yet exited)
        active_res = VP_PR_RE_T.query.join(VP_PR_SP_M).filter(
            VP_PR_RE_T.VP_PR_RE_USER_ID == str(user_id),
            VP_PR_SP_M.VP_PR_SP_SP_ID == VP_PR_RE_T.VP_PR_RE_SP_ID,
            VP_PR_RE_T.VP_PR_RE_EXT_TIME <= VP_PR_RE_T.VP_PR_RE_ENT_TIME
        ).first()

        if not active_res:
            return jsonify({'active': False}), 200

        spot = VP_PR_SP_M.query.get(active_res.VP_PR_RE_SP_ID)
        lot = VP_PR_LT_M.query.get(spot.VP_PR_SP_LT_ID)
        location = VP_PR_LOC_M.query.get(lot.VP_PR_LT_LOC_ID)

        return jsonify({
            'active': True,
            'reservation': {
                'id': active_res.VP_PR_RE_ID,
                'spot_id': spot.VP_PR_SP_SP_ID,
                'lot_id': lot.VP_PR_LT_ID,
                'lot_address': lot.VP_PR_LT_ADDRESS,
                'location_id': location.VP_PR_LT_LOC_ID,
                'location_name': location.VP_PR_LT_NAME,
                'vehicle_no': active_res.VP_PR_RE_VH_NO,
                'entry_time': active_res.VP_PR_RE_ENT_TIME.isoformat()
            }
        })
