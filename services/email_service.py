from datetime import datetime
import os
import base64
from . import celery_service

from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from email.mime.text import MIMEText
import logging


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/gmail.send']

@celery_service.task
def send_html_email(body, customer_email, subject, sender):
    try:
        logger.info(f"Starting email send to: {customer_email}")
        logger.info(f"Subject: {subject}")
        
        creds = None
        token_path = 'token.json'
        credentials_path = 'credentials.json'
        

        if os.path.exists(token_path):
            logger.info("Loading existing token")
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired token")
                creds.refresh(Request())
            else:
                if not os.path.exists(credentials_path):
                    logger.error(f"Credentials file not found: {credentials_path}")
                    raise FileNotFoundError(f"Credentials file not found: {credentials_path}")
                
                logger.info("Getting new token via OAuth flow")
                flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)

            with open(token_path, 'w') as token:
                token.write(creds.to_json())
                logger.info("Token saved")


        service = build('gmail', 'v1', credentials=creds)
        logger.info("Gmail service built successfully")


        message = create_message(sender, customer_email, subject, body)
        result = send_message(service, "me", message)
        
        if result:
            logger.info(f"Email sent successfully to {customer_email}. Message ID: {result.get('id', 'Unknown')}")
            return {"success": True, "message_id": result.get('id'), "recipient": customer_email}
        else:
            logger.error(f"Failed to send email to {customer_email}")
            return {"success": False, "error": "Failed to send message", "recipient": customer_email}
            
    except Exception as error:
        logger.error(f"Error sending email to {customer_email}: {str(error)}")
        return {"success": False, "error": str(error), "recipient": customer_email}


def send_message(service, user_id, message):
    """Send an email message."""
    try:
        logger.info("Attempting to send message via Gmail API")
        message = service.users().messages().send(userId=user_id, body=message).execute()
        logger.info(f'Message sent successfully. Message Id: {message["id"]}')
        return message
    except Exception as error:
        logger.error(f'An error occurred while sending message: {error}')

        if hasattr(error, 'resp'):
            logger.error(f'Error response: {error.resp}')
        if hasattr(error, 'content'):
            logger.error(f'Error content: {error.content}')
        raise error


def create_message(sender, to, subject, message_text):
    """Create a message for an email."""
    try:
        logger.info(f"Creating message from {sender} to {to}")
        message = MIMEText(message_text, "html")
        message['to'] = to
        message['from'] = sender
        message['subject'] = subject

        b64_bytes = base64.urlsafe_b64encode(message.as_bytes())
        b64_string = b64_bytes.decode()
        
        logger.info("Message created and encoded successfully")
        return {'raw': b64_string}
    except Exception as error:
        logger.error(f"Error creating message: {error}")
        raise error

    
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

@celery_service.task
def send_html_email_with_attachment(body, customer_email, subject, sender, filename, file_content):
    try:
        logger.info(f"Sending email with attachment to: {customer_email}")
        creds = None
        token_path = 'token.json'
        credentials_path = 'credentials.json'

        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            with open(token_path, 'w') as token:
                token.write(creds.to_json())

        service = build('gmail', 'v1', credentials=creds)

        
        message = MIMEMultipart()
        message['to'] = customer_email
        message['from'] = sender
        message['subject'] = subject

        
        message.attach(MIMEText(body, 'html'))

        
        part = MIMEApplication(file_content.encode('utf-8'), Name=filename)
        part['Content-Disposition'] = f'attachment; filename="{filename}"'
        message.attach(part)

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        message = {'raw': raw}

        send_message(service, 'me', message)
        logger.info(f"Email with attachment sent to {customer_email}")
    except Exception as e:
        logger.error(f"Failed to send email with attachment: {e}")
        return {"error": str(e)}
