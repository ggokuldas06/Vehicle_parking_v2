from flask import Blueprint, jsonify, send_file
from datetime import datetime, timedelta
import matplotlib
matplotlib.use('Agg')  
import matplotlib.pyplot as plt
import io
import base64
from sqlalchemy import func, desc
from app.models import VP_USR_M, VP_PR_LOC_M, VP_PR_LT_M, VP_PR_SP_M, VP_PR_RE_T
from app import db
from sqlalchemy import case


reports_bp = Blueprint('reports', __name__)


from sqlalchemy import func, case

@reports_bp.route('/api/admin/reports/occupancy', methods=['GET'])
def get_occupancy_data():
    print("this is a success")
    try:
        occupancy_query = db.session.query(
            VP_PR_LOC_M.VP_PR_LT_NAME.label('location_name'),
            VP_PR_LOC_M.VP_PR_LT_LOC_ID.label('location_id'),
            func.sum(VP_PR_LT_M.VP_PR_LT_SPOTS).label('total_spots'),
            func.sum(
                case(
                    (VP_PR_SP_M.VP_PR_SP_STATUS == 'occupied', 1),
                    else_=0
                )
            ).label('occupied_spots')
        ).join(
            VP_PR_LT_M, VP_PR_LOC_M.VP_PR_LT_LOC_ID == VP_PR_LT_M.VP_PR_LT_LOC_ID
        ).join(
            VP_PR_SP_M, VP_PR_LT_M.VP_PR_LT_ID == VP_PR_SP_M.VP_PR_SP_LT_ID
        ).group_by(
            VP_PR_LOC_M.VP_PR_LT_LOC_ID, VP_PR_LOC_M.VP_PR_LT_NAME
        ).all()

        occupancy_data = []
        for row in occupancy_query:
            total_spots = row.total_spots or 0
            occupied_spots = row.occupied_spots or 0
            available_spots = total_spots - occupied_spots

            occupancy_data.append({
                'location_name': row.location_name,
                'location_id': row.location_id,
                'total_spots': total_spots,
                'occupied_spots': occupied_spots,
                'available_spots': available_spots,
                'occupancy_rate': (occupied_spots / total_spots * 100) if total_spots > 0 else 0
            })

        return jsonify(occupancy_data)

    except Exception as e:
        print("Error:", e)
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/api/admin/reports/revenue', methods=['GET'])
def get_revenue_data():
    """Get daily revenue data for the last 30 days"""
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        # Query daily revenue
        revenue_query = db.session.query(
            func.date(VP_PR_RE_T.VP_PR_RE_ENT_TIME).label('date'),
            func.sum(VP_PR_RE_T.VP_PR_RE_COST).label('revenue')
        ).filter(
            VP_PR_RE_T.VP_PR_RE_ENT_TIME >= start_date
        ).group_by(
            func.date(VP_PR_RE_T.VP_PR_RE_ENT_TIME)
        ).order_by(
            func.date(VP_PR_RE_T.VP_PR_RE_ENT_TIME)
        ).all()

        revenue_data = []
        for row in revenue_query:
            revenue_data.append({
                'date': row.date,
                'revenue': float(row.revenue or 0)
            })

        return jsonify(revenue_data)
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/api/admin/reports/stats', methods=['GET'])
def get_admin_stats():
    """Get summary statistics for admin dashboard"""
    try:
        # Total locations
        total_locations = db.session.query(VP_PR_LOC_M).count()
        
        # Total spots
        total_spots = db.session.query(func.sum(VP_PR_LT_M.VP_PR_LT_SPOTS)).scalar() or 0
        
        # Currently occupied spots
        occupied_spots = db.session.query(VP_PR_SP_M).filter(
            VP_PR_SP_M.VP_PR_SP_STATUS == 'occupied'
        ).count()
        
        # Occupancy rate
        occupancy_rate = (occupied_spots / total_spots * 100) if total_spots > 0 else 0
        
        # Today's revenue
        today = datetime.now().date()
        today_revenue = db.session.query(
            func.sum(VP_PR_RE_T.VP_PR_RE_COST)
        ).filter(
            func.date(VP_PR_RE_T.VP_PR_RE_ENT_TIME) == today
        ).scalar() or 0

        return jsonify({
            'total_locations': total_locations,
            'total_spots': total_spots,
            'occupied_spots': occupied_spots,
            'occupancy_rate': occupancy_rate,
            'today_revenue': float(today_revenue)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/api/admin/reports/occupancy-plot', methods=['GET'])
def get_occupancy_plot():
    """Generate matplotlib occupancy plot"""
    try:
        # Get occupancy data
        occupancy_query = db.session.query(
            VP_PR_LOC_M.VP_PR_LT_NAME.label('location_name'),
            func.sum(VP_PR_LT_M.VP_PR_LT_SPOTS).label('total_spots'),
            func.sum(
                case(
                    (VP_PR_SP_M.VP_PR_SP_STATUS == 'occupied', 1),
                    else_=0
                )
            ).label('occupied_spots')
        ).join(
            VP_PR_LT_M, VP_PR_LOC_M.VP_PR_LT_LOC_ID == VP_PR_LT_M.VP_PR_LT_LOC_ID
        ).join(
            VP_PR_SP_M, VP_PR_LT_M.VP_PR_LT_ID == VP_PR_SP_M.VP_PR_SP_LT_ID
        ).group_by(
            VP_PR_LOC_M.VP_PR_LT_LOC_ID, VP_PR_LOC_M.VP_PR_LT_NAME
        ).all()

        if not occupancy_query:
            return jsonify({'error': 'No data available'}), 404

        locations = []
        occupied = []
        available = []

        for row in occupancy_query:
            total_spots = row.total_spots or 0
            occupied_spots = row.occupied_spots or 0

            locations.append(row.location_name)
            occupied.append(occupied_spots)
            available.append(total_spots - occupied_spots)

        # plot creation
        plt.figure(figsize=(12, 6))
        x = range(len(locations))
        width = 0.35

        plt.bar([i - width/2 for i in x], occupied, width, label='Occupied', color='#FF6B6B', alpha=0.8)
        plt.bar([i + width/2 for i in x], available, width, label='Available', color='#4ECDC4', alpha=0.8)

        plt.xlabel('Locations', fontsize=12)
        plt.ylabel('Number of Spots', fontsize=12)
        plt.title('Parking Occupancy by Location', fontsize=14, fontweight='bold')
        plt.xticks(x, locations, rotation=45, ha='right')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()

        # Save plot to bytes
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()

        return send_file(img_buffer, mimetype='image/png')

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/api/admin/reports/revenue-plot', methods=['GET'])
def get_revenue_plot():
    """Generate matplotlib revenue trend plot"""
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        
        revenue_query = db.session.query(
            func.date(VP_PR_RE_T.VP_PR_RE_ENT_TIME).label('date'),
            func.sum(VP_PR_RE_T.VP_PR_RE_COST).label('revenue')
        ).filter(
            VP_PR_RE_T.VP_PR_RE_ENT_TIME >= start_date
        ).group_by(
            func.date(VP_PR_RE_T.VP_PR_RE_ENT_TIME)
        ).order_by(
            func.date(VP_PR_RE_T.VP_PR_RE_ENT_TIME)
        ).all()

        if not revenue_query:
            return jsonify({'error': 'No revenue data available'}), 404

        dates = []
        revenues = []
        
        for row in revenue_query:
            dates.append(row.date)
            revenues.append(float(row.revenue or 0))

        
        plt.figure(figsize=(12, 6))
        plt.plot(dates, revenues, marker='o', linewidth=2, markersize=6, color='#8E44AD')
        plt.fill_between(dates, revenues, alpha=0.3, color='#8E44AD')
        
        plt.xlabel('Date', fontsize=12)
        plt.ylabel('Revenue ($)', fontsize=12)
        plt.title('Daily Revenue Trends (Last 30 Days)', fontsize=14, fontweight='bold')
        plt.xticks(rotation=45)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        
        plt.gca().yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:.0f}'))
        
       
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        return send_file(img_buffer, mimetype='image/png')
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@reports_bp.route('/api/user/reports/reservations/<int:user_id>', methods=['GET'])
def get_user_reservations(user_id):
    """Get user's reservation history and statistics"""
    print("i am being")
    try:
        
        reservations_query = db.session.query(
            VP_PR_RE_T.VP_PR_RE_ENT_TIME.label('entry_time'),
            VP_PR_RE_T.VP_PR_RE_EXT_TIME.label('exit_time'),
            VP_PR_RE_T.VP_PR_RE_COST.label('cost'),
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
            desc(VP_PR_RE_T.VP_PR_RE_ENT_TIME)
        ).all()

        reservations = []
        total_cost = 0
        
        for row in reservations_query:
            reservation_data = {
                'date': row.entry_time.strftime('%Y-%m-%d %H:%M:%S'),
                'entry_time': row.entry_time.strftime('%Y-%m-%d %H:%M:%S'),
                'exit_time': row.exit_time.strftime('%Y-%m-%d %H:%M:%S'),
                'cost': float(row.cost),
                'location_name': row.location_name
            }
            reservations.append(reservation_data)
            total_cost += float(row.cost)

        
        total_reservations = len(reservations)
        avg_cost = (total_cost / total_reservations) if total_reservations > 0 else 0

        return jsonify({
            'reservations': reservations,
            'stats': {
                'totalReservations': total_reservations,
                'totalSpent': round(total_cost, 2),
                'avgCost': round(avg_cost, 2)
            }
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/api/admin/reports/location-usage', methods=['GET'])
def get_location_usage():
    """Get detailed location usage statistics"""
    try:
        
        usage_query = db.session.query(
            VP_PR_LOC_M.VP_PR_LT_NAME.label('location_name'),
            func.count(VP_PR_RE_T.VP_PR_RE_ID).label('total_reservations'),
            func.sum(VP_PR_RE_T.VP_PR_RE_COST).label('total_revenue'),
            func.avg(VP_PR_RE_T.VP_PR_RE_COST).label('avg_cost')
        ).join(
            VP_PR_LT_M, VP_PR_LOC_M.VP_PR_LT_LOC_ID == VP_PR_LT_M.VP_PR_LT_LOC_ID
        ).join(
            VP_PR_SP_M, VP_PR_LT_M.VP_PR_LT_ID == VP_PR_SP_M.VP_PR_SP_LT_ID
        ).join(
            VP_PR_RE_T, VP_PR_SP_M.VP_PR_SP_SP_ID == VP_PR_RE_T.VP_PR_RE_SP_ID
        ).group_by(
            VP_PR_LOC_M.VP_PR_LT_LOC_ID, VP_PR_LOC_M.VP_PR_LT_NAME
        ).all()

        usage_data = []
        for row in usage_query:
            usage_data.append({
                'location_name': row.location_name,
                'total_reservations': row.total_reservations,
                'total_revenue': float(row.total_revenue or 0),
                'avg_cost': float(row.avg_cost or 0)
            })

        return jsonify(usage_data)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/api/admin/reports/peak-hours', methods=['GET'])
def get_peak_hours():
    """Get peak usage hours analysis"""
    try:
       
        peak_hours_query = db.session.query(
            func.extract('hour', VP_PR_RE_T.VP_PR_RE_ENT_TIME).label('hour'),
            func.count(VP_PR_RE_T.VP_PR_RE_ID).label('reservation_count')
        ).group_by(
            func.extract('hour', VP_PR_RE_T.VP_PR_RE_ENT_TIME)
        ).order_by(
            func.extract('hour', VP_PR_RE_T.VP_PR_RE_ENT_TIME)
        ).all()

        peak_data = []
        for row in peak_hours_query:
            hour = int(row.hour)
            hour_formatted = f"{hour:02d}:00"
            peak_data.append({
                'hour': hour_formatted,
                'hour_24': hour,
                'reservation_count': row.reservation_count
            })

        return jsonify(peak_data)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@reports_bp.route('/api/admin/reports/user-activity', methods=['GET'])
def get_user_activity():
    """Get user activity statistics"""
    try:
        
        top_users_query = db.session.query(
            VP_USR_M.VP_USR_USERNAME.label('username'),
            VP_USR_M.VP_USR_EMAIL.label('email'),
            func.count(VP_PR_RE_T.VP_PR_RE_ID).label('total_reservations'),
            func.sum(VP_PR_RE_T.VP_PR_RE_COST).label('total_spent')
        ).join(
            VP_PR_RE_T, VP_USR_M.VP_USR_USER_ID == VP_PR_RE_T.VP_PR_RE_USER_ID
        ).group_by(
            VP_USR_M.VP_USR_USER_ID, VP_USR_M.VP_USR_USERNAME, VP_USR_M.VP_USR_EMAIL
        ).order_by(
            desc(func.count(VP_PR_RE_T.VP_PR_RE_ID))
        ).limit(10).all()

        user_activity = []
        for row in top_users_query:
            user_activity.append({
                'username': row.username,
                'email': row.email,
                'total_reservations': row.total_reservations,
                'total_spent': float(row.total_spent or 0)
            })

        return jsonify(user_activity)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500



def register_reports_routes(app):
    """Register all report routes with the Flask app"""
    app.register_blueprint(reports_bp)




def calculate_occupancy_trends(days=7):
    """Calculate occupancy trends over specified days"""
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        
        return get_occupancy_data()
    except Exception as e:
        return {'error': str(e)}


def generate_monthly_report():
    """Generate comprehensive monthly report"""
    try:
        current_month = datetime.now().replace(day=1)
        
        
        monthly_revenue = db.session.query(
            func.sum(VP_PR_RE_T.VP_PR_RE_COST)
        ).filter(
            VP_PR_RE_T.VP_PR_RE_ENT_TIME >= current_month
        ).scalar() or 0
        
        
        monthly_reservations = db.session.query(
            func.count(VP_PR_RE_T.VP_PR_RE_ID)
        ).filter(
            VP_PR_RE_T.VP_PR_RE_ENT_TIME >= current_month
        ).scalar() or 0
        
        
        
        return {
            'monthly_revenue': float(monthly_revenue),
            'monthly_reservations': monthly_reservations,
            'period': current_month.strftime('%Y-%m')
        }
    except Exception as e:
        return {'error': str(e)}




@reports_bp.route('/api/admin/reports/heatmap-plot', methods=['GET'])
def get_usage_heatmap():
    """Generate a heatmap showing usage patterns by hour and day"""
    try:
        
        heatmap_query = db.session.query(
            func.extract('dow', VP_PR_RE_T.VP_PR_RE_ENT_TIME).label('day_of_week'),
            func.extract('hour', VP_PR_RE_T.VP_PR_RE_ENT_TIME).label('hour'),
            func.count(VP_PR_RE_T.VP_PR_RE_ID).label('reservation_count')
        ).group_by(
            func.extract('dow', VP_PR_RE_T.VP_PR_RE_ENT_TIME),
            func.extract('hour', VP_PR_RE_T.VP_PR_RE_ENT_TIME)
        ).all()

        if not heatmap_query:
            return jsonify({'error': 'No data available for heatmap'}), 404

        
        import numpy as np
        heatmap_data = np.zeros((7, 24))
        
        for row in heatmap_query:
            day = int(row.day_of_week)
            hour = int(row.hour)
            count = row.reservation_count
            heatmap_data[day][hour] = count

        
        plt.figure(figsize=(15, 8))
        plt.imshow(heatmap_data, cmap='YlOrRd', aspect='auto', interpolation='nearest')
        
        
        days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        hours = [f'{h:02d}:00' for h in range(24)]
        
        plt.yticks(range(7), days)
        plt.xticks(range(0, 24, 2), [hours[i] for i in range(0, 24, 2)], rotation=45)
        plt.xlabel('Hour of Day', fontsize=12)
        plt.ylabel('Day of Week', fontsize=12)
        plt.title('Parking Usage Heatmap - Reservations by Day and Hour', fontsize=14, fontweight='bold')
        plt.colorbar(label='Number of Reservations')
        plt.tight_layout()
        
        
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        return send_file(img_buffer, mimetype='image/png')
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@reports_bp.route('/api/admin/reports/export/<report_type>', methods=['GET'])
def export_report(report_type):
    """Export reports as CSV"""
    try:
        import csv
        from io import StringIO
        
        output = StringIO()
        writer = csv.writer(output)
        
        if report_type == 'occupancy':
            
            data = get_occupancy_data()
            if isinstance(data, tuple):  
                return data
            
            writer.writerow(['Location', 'Total Spots', 'Occupied', 'Available', 'Occupancy Rate %'])
            for item in data.get_json():
                writer.writerow([
                    item['location_name'],
                    item['total_spots'],
                    item['occupied_spots'],
                    item['available_spots'],
                    round(item['occupancy_rate'], 2)
                ])
                
        elif report_type == 'revenue':
           
            data = get_revenue_data()
            if isinstance(data, tuple):  
                return data
                
            writer.writerow(['Date', 'Revenue'])
            for item in data.get_json():
                writer.writerow([item['date'], item['revenue']])
                
        else:
            return jsonify({'error': 'Invalid report type'}), 400
        
        output.seek(0)
        return send_file(
            io.BytesIO(output.getvalue().encode()),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'{report_type}_report_{datetime.now().strftime("%Y%m%d")}.csv'
        )
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500