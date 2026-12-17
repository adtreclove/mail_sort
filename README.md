# mail_sort

A Python program that turns incident emails into structured tickets. It reads unread "Ticket" emails from a Gmail inbox, extracts the key fields, stores them in a SQLite database and creates a weekly PDF summary.

## How it works

1. **Fetch:** Every 60 seconds, the program looks for unread inbox emails with "Ticket" in the subject, using the Gmail API.
2. **Extract:** Regular expressions read the ticket number, reason, date and customer number. HTML emails are converted to plain text first.
3. **Store:** Each ticket number has one row. A newer email about the same ticket updates that row. Older or repeated emails do not change it.
4. **Mark:** The email is marked as read and gets the Gmail label `processed`.
5. **Report:** Every Monday at 10:00, a PDF listing all stored tickets is saved to the desktop.

## Project structure

| File | Purpose |
| --- | --- |
| `main.py` | Starts the polling loop and the report schedule |
| `gmail_client.py` | Gmail login, search, reading and labelling |
| `parser.py` | Extracts the ticket fields from the email text |
| `database.py` | SQLite table, upsert and queries |
| `report.py` | Creates the PDF summary |

## Setup

You need Python 3.10.7 or newer and a Google account with Gmail. The commands below are for Windows.

```bat
git clone https://github.com/adtreclove/mail_sort.git
cd mail_sort
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Then set up Gmail access in the [Google Cloud Console](https://console.cloud.google.com):

1. Create a project and enable the Gmail API.
2. Configure the OAuth consent screen and add your account as a test user.
3. Create an OAuth client of type **Desktop app**.
4. Download the JSON file and save it as `credentials.json` in the project folder.

`credentials.json`, `token.json` and the database contain private data. They are listed in `.gitignore` and must not be committed.

## Usage

> **Warning:** The program marks every unread inbox email with "Ticket" in the subject as read. Use a separate Gmail account for testing.

```bat
python main.py
```

A browser window opens for the Google login on the first run. The database `tickets.db` is created automatically. Press `Ctrl+C` to stop the program.

The field names in the email must be in German:

```text
Subject: Ticket

Ticketnummer: T-1001
Störungsgrund: Scanner defekt
Datum: 17.12.2026
Kundennummer: K-55
```

To create a report right away:

```bat
python -c "from report import create_pdf_report; print(create_pdf_report())"
```

## Known limitations

- There are no automated tests yet.
- Errors inside the worker threads are not logged.
- The report is skipped if the program is not running on Monday at 10:00. A fallback function exists in `report.py` but is not connected yet.
- The report lists all stored tickets, not only those from the past week.
