import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import schedule

from database import init_db, save_ticket
from gmail_client import get_gmail_service, list_ticket_messages, get_message_details, get_or_create_label, mark_as_read
from parser import extract_fields, html_to_text
from report import create_pdf_report, write_last_report_timestamp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

POLL_INTERVAL_SECONDS = 60
MAX_WORKERS = 5
PROCESSED_LABEL_ID = None

thread_local = threading.local()

def get_thread_service():
    if not hasattr(thread_local, "service"):
        thread_local.service = get_gmail_service()
    return thread_local.service


def process_email(service, message_meta):
    service = get_thread_service()
    message_id = message_meta["id"]

    details = get_message_details(service, message_id)
    body = details["body"]

    if details["mime_type"] == "text/html":
        body = html_to_text(body)

    fields = extract_fields(body)

    record = {
        "gmail_message_id": details["gmail_message_id"],
        "ticketnummer": fields["ticketnummer"],
        "stoerungsgrund": fields["stoerungsgrund"],
        "datum": fields["datum"],
        "kundennummer": fields["kundennummer"],
        "sender": details["sender"],
        "subject": details["subject"],
        "received_at": details["received_at"],
        "internal_date": details["internal_date"],
        "body": body,
    }

    saved = save_ticket(record)

    if saved:
        logging.info(
            "E-Mail %s verarbeitet. Ticketnummer=%s",
            message_id,
            record["ticketnummer"]
        )
    else:
        logging.info("E-Mail %s übersprungen: schon gespeichert oder älter als der aktuelle Stand.", message_id)
    
    # Die E-Mail wird immer markiert, egal ob gespeichert oder übersprungen
    mark_as_read(service, message_id, PROCESSED_LABEL_ID)
        


def poll_gmail_loop():
    service = get_gmail_service()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        while True:
            try:
                messages = list_ticket_messages(service, max_results=50)
                logging.info("%d passende E-Mails gefunden.", len(messages))

                for msg in messages:
                    executor.submit(process_email, service, msg)

            except Exception as e:
                logging.exception("Fehler beim Abrufen/Verarbeiten der E-Mails: %s", e)

            time.sleep(POLL_INTERVAL_SECONDS)


def scheduled_report_job():
    try:
        filepath = create_pdf_report()
        write_last_report_timestamp()
        logging.info("PDF-Report erstellt: %s", filepath)
    except Exception as e:
        logging.exception("Fehler bei der PDF-Erstellung: %s", e)




def scheduler_loop():
    schedule.every().monday.at("10:00").do(scheduled_report_job)

    while True:
        schedule.run_pending()
        time.sleep(30)


def main():
    global PROCESSED_LABEL_ID
    
    init_db()
    
    service = get_gmail_service()
    PROCESSED_LABEL_ID = get_or_create_label(service, "processed")

    email_thread = threading.Thread(target=poll_gmail_loop, daemon=True)
    report_thread = threading.Thread(target=scheduler_loop, daemon=True)

    email_thread.start()
    report_thread.start()

    logging.info("Programm läuft dauerhaft.")

    while True:
        time.sleep(60)


if __name__ == "__main__":
    main()
