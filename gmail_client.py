import base64
import os.path
from email.header import decode_header, make_header

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


def get_gmail_service():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)

        with open("token.json", "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def decode_mime_words(value):
    if not value:
        return ""
    return str(make_header(decode_header(value)))


def extract_message_body(payload):
    mime_type = payload.get("mimeType", "")
    body_data = payload.get("body", {}).get("data")

    if body_data:
        decoded = base64.urlsafe_b64decode(body_data.encode("UTF-8"))
        return decoded.decode("utf-8", errors="replace"), mime_type

    for part in payload.get("parts", []):
        part_mime = part.get("mimeType", "")
        part_body = part.get("body", {}).get("data")

        if part_body and part_mime in ("text/plain", "text/html"):
            decoded = base64.urlsafe_b64decode(part_body.encode("UTF-8"))
            return decoded.decode("utf-8", errors="replace"), part_mime

        if part.get("parts"):
            nested = extract_message_body(part)
            if nested:
                return nested

    return "", mime_type


def list_ticket_messages(service, max_results=50):
    messages = []
    next_page_token = None

    while True:
        response = service.users().messages().list(
            userId="me",
            q='subject:"Ticket"',
            labelIds=["INBOX", "UNREAD"],
            maxResults=max_results,
            pageToken=next_page_token
        ).execute()

        messages.extend(response.get("messages", []))
        next_page_token = response.get("nextPageToken")

        if not next_page_token:
            break

    return messages


def get_message_details(service, message_id):
    msg = service.users().messages().get(
        userId="me",
        id=message_id,
        format="full"
    ).execute()

    headers = msg.get("payload", {}).get("headers", [])
    header_map = {h["name"].lower(): h["value"] for h in headers}

    subject = decode_mime_words(header_map.get("subject", ""))
    sender = decode_mime_words(header_map.get("from", ""))
    date_header = decode_mime_words(header_map.get("date", ""))

    body, mime_type = extract_message_body(msg.get("payload", {}))

    return {
        "gmail_message_id": msg["id"],
        "thread_id": msg.get("threadId"),
        "subject": subject,
        "sender": sender,
        "received_at": date_header,
        "internal_date": int(msg["internalDate"]),  # Eingangszeit in Millisekunden
        "body": body,
        "mime_type": mime_type,
    }
    
def get_or_create_label(service, label_name):
    results = service.users().labels().list(userId="me").execute()
    labels = results.get("labels", [])

    for label in labels:
        if label["name"].lower() == label_name.lower():
            return label["id"]

    label_object = {
        "name": label_name,
        "labelListVisibility": "labelShow",
        "messageListVisibility": "show"
    }

    created_label = service.users().labels().create(
        userId="me",
        body=label_object
    ).execute()

    return created_label["id"]

def init_labels(service):
    processed_label_id = get_or_create_label(service, "processed")
    return {
        "processed": processed_label_id
    }


def mark_as_read(service, message_id, processed_label_id):
    service.users().messages().modify(
        userId="me",
        id=message_id,
        body={"removeLabelIds": ["UNREAD"], "addLabelIds": [processed_label_id]}
    ).execute()
    
