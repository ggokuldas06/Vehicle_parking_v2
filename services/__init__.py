import celery

celery_service = celery.Celery('mailing tasks', broker='redis://localhost:6300', backend='redis://localhost:6300')
SCOPES = ['https://www.googleapis.com/auth/gmail.send']


from services import tasks
