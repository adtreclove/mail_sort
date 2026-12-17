import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from datetime import datetime, timedelta

from database import get_all_tickets


# Datei, welche die Zeiten der letzten Reports überwacht
LAST_REPORT_FILE = os.path.join(os.path.expanduser("~"), "Desktop", "last_report_timestamp.txt")

def write_last_report_timestamp():
    now = datetime.now()
    with open(LAST_REPORT_FILE, "w") as f:
        f.write(now.isoformat())

def report_fallback_job():
    # Prüft, ob der letzte Report erstellt wurde
    last_report_date = None
    if os.path.exists(LAST_REPORT_FILE):
        with open(LAST_REPORT_FILE, "r") as f:
            try:
                last_report_date = datetime.fromisoformat(f.read().strip())
            except Exception:
                last_report_date = None

    today = datetime.now()
    last_monday_date = get_last_monday_time()

    if not last_report_date or last_report_date < last_monday_date:
        filepath = create_pdf_report() 
        print(f"Fallback Report erstellt: {filepath}")

        write_last_report_timestamp()
            
def get_last_monday_time():
    now = datetime.now()
    last_monday = now - timedelta(days=(now.weekday() - 0) % 7)
    last_monday_10 = last_monday.replace(hour=10, minute=0, second=0, microsecond=0)
    return last_monday_10

def create_pdf_report():
    tickets = get_all_tickets()

    desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
    today = datetime.now().strftime("%Y-%m-%d")
    filename = f"{today}_ZUSAMMENFASSUNG-STOERUNGEN.pdf"
    filepath = os.path.join(desktop_path, filename)

    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    y = height - 50
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, f"Zusammenfassung Störungen - {today}")
    y -= 30

    c.setFont("Helvetica", 10)

    if not tickets:
        c.drawString(50, y, "Keine Daten vorhanden.")
    else:
        for row in tickets:
            line = (
                f"Ticket: {row['ticketnummer'] or '-'} | "
                f"Kunde: {row['kundennummer'] or '-'} | "
                f"Datum: {row['datum'] or '-'} | "
                f"Grund: {row['stoerungsgrund'] or '-'}"
            )
            c.drawString(50, y, line[:120])

            y -= 18
            if y < 50:
                c.showPage()
                c.setFont("Helvetica", 10)
                y = height - 50

    c.save()
    return filepath
