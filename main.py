
from app import create_app
from services import celery
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, threaded=True, use_reloader=False)


'''
#1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 1. Install the dependencies
pip install -r requirements.txt
cd frontend
npm install

# 2. Start the backend server
python3 main.py

# 3. Start the frontend Vue server
cd frontend
npm install
npm run dev

# 4. Start Redis server (if not running)
redis-server --port 6300

# 5. Stop Redis (if needed)
redis-cli -p 6300 shutdown

# 6. Start Celery worker
celery --app=services.celery_service.celery_service worker --loglevel=info --pool=gevent

'''

# 7. Start Celery beat for scheduled jobs
celery --app=services.celery_service.celery_service beat --loglevel=info
