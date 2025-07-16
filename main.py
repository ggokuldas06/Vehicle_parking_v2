
from app import create_app
from services import celery
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, threaded=True, use_reloader=False)


'''
    Commands to run:
    1. start the backend server 
        python3 main.py

    2. start the frontend server
        cd frontend
        npm run dev
    
    3. stop the redis
        redis-cli -p 6300 shutdown
     
    4. start the redis
        redis-server --port 6300

    5. start the celery
        celery --app=services.celery_service.celery_service worker --loglevel=info --pool=gevent
    
    6. start the celery beat
        celery --app=services.celery_service.celery_service beat --loglevel=info

    7.create venv file
        python3-m venv venv
     
    8.activate the venv
        source venv/bin/activate

'''


