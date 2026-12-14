"""Job Finder package.

The four sections each have their own file:
    accounts.py      Section 1 (US01 to US09)
    search.py        Section 2 (US10 to US18)
    applications.py  Section 3 (US19 to US27)
    vacancies.py     Section 4 (US28 to US36)

This file holds the constants and the small helper functions that more
than one section needs, so they are only written once.

Dates are kept as text in the form YYYY-MM-DD and date-times as
YYYY-MM-DD HH:MM. Text in this form can be compared with < and > and
still gives the right answer.
"""
import json
import os
from datetime import datetime, timedelta

# All saved data lives in one text file next to this file.
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "data.json")

CONTRACT_TYPES = ["permanent", "fixed-term"]
ARRANGEMENTS = ["on-site", "hybrid", "remote"]
PAY_UNITS = ["hour", "month", "year"]
APPLICATION_STATUSES = ["draft", "submitted", "under review", "shortlisted",
                        "interview", "offered", "unsuccessful", "withdrawn"]
# An application in one of these states is finished.
FINISHED_STATUSES = ["offered", "unsuccessful", "withdrawn"]
QUALIFICATION_TYPES = ["degree", "diploma", "school", "certificate",
                       "licence"]
# Only these kinds of qualification can run out and need renewing.
EXPIRING_TYPES = ["certificate", "licence"]

MIN_PASSWORD_LENGTH = 8


# ---------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------

def to_date(text):
    """Return the date for 'YYYY-MM-DD' text, or None if it is not one."""
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
    # strptime also accepts "2026-1-5", which would not compare properly
    if parsed.isoformat() != text:
        return None
    return parsed


def days_between(start, end):
    """Number of days from one YYYY-MM-DD date to a later one."""
    return (to_date(end) - to_date(start)).days


def months_between(start, end):
    """Complete months from one date to another (0 if a date is missing)."""
    first = to_date(start)
    last = to_date(end)
    if first is None or last is None:
        return 0
    months = (last.year - first.year) * 12 + last.month - first.month
    if last.day < first.day:
        months = months - 1
    return months


def add_days(day, number):
    """Return the YYYY-MM-DD date that is `number` days after `day`."""
    return (to_date(day) + timedelta(days=number)).isoformat()


def add_minutes(moment, minutes):
    """Return the 'YYYY-MM-DD HH:MM' time `minutes` after `moment`."""
    start = datetime.strptime(moment, "%Y-%m-%d %H:%M")
    return (start + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------------
# Looking things up in lists of records
# ---------------------------------------------------------------------

def find_by_id(records, record_id):
    """Return the record with this id, or None if there is not one."""
    for record in records:
        if record.get("id") == record_id:
            return record
    return None


def find_account(accounts, email):
    """Return the account with this email (any letter case), or None."""
    for account in accounts:
        if account["email"].lower() == email.strip().lower():
            return account
    return None


def next_id(records, prefix):
    """Make an id such as V7 that no record in the list is using."""
    number = len(records) + 1
    while find_by_id(records, prefix + str(number)) is not None:
        number = number + 1
    return prefix + str(number)


def has_duplicates(items):
    """True if any value appears more than once (ignoring letter case)."""
    seen = []
    for item in items:
        value = str(item).strip().lower()
        if value in seen:
            return True
        seen.append(value)
    return False


# ---------------------------------------------------------------------
# Checks shared by job seeker and recruiter registration
# ---------------------------------------------------------------------

def is_valid_email(email):
    """Basic check for name@domain.something with no spaces."""
    if " " in email or email.count("@") != 1:
        return False
    name, domain = email.split("@")
    if name == "" or "." not in domain:
        return False
    if domain.startswith(".") or domain.endswith("."):
        return False
    return True


def has_required_characters(password):
    """True if the password has a capital, a small letter and a digit."""
    has_upper = False
    has_lower = False
    has_digit = False
    for character in password:
        if character.isupper():
            has_upper = True
        elif character.islower():
            has_lower = True
        elif character.isdigit():
            has_digit = True
    return has_upper and has_lower and has_digit


def is_strong_password(password):
    """True if the password is long enough and has all character types."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return False
    return has_required_characters(password)


# ---------------------------------------------------------------------
# Pay
# ---------------------------------------------------------------------

def yearly_pay_range(vacancy):
    """Return [lowest, highest] pay per year, or None if it is unknown.

    A vacancy may quote pay per hour, per month or per year. Hourly pay
    needs the weekly hours and the number of paid weeks to be converted.
    """
    low = vacancy.get("pay_min", 0)
    high = vacancy.get("pay_max", 0)
    unit = vacancy.get("pay_unit", "")
    if low == 0 and high == 0:
        return None
    if low == 0:
        low = high
    if high == 0:
        high = low
    if unit == "year":
        factor = 1
    elif unit == "month":
        factor = 12
    elif unit == "hour":
        factor = (vacancy.get("weekly_hours", 0)
                  * vacancy.get("paid_weeks", 52))
    else:
        return None
    if factor == 0:
        return None
    return [low * factor, high * factor]


# ---------------------------------------------------------------------
# Saving and loading (one JSON text file, no database)
# ---------------------------------------------------------------------

def load_data():
    """Read everything from the data file. Returns {} if there is none."""
    try:
        with open(DATA_FILE, "r") as data_file:
            return json.load(data_file)
    except (OSError, ValueError):
        return {}


def save_data(data):
    """Write everything to the data file. Returns False if that fails."""
    try:
        with open(DATA_FILE, "w") as data_file:
            json.dump(data, data_file, indent=2)
    except (OSError, TypeError, ValueError):
        return False
    return True


def save_record(collection, record):
    """Save one record in the named list inside the data file.

    A record with the same id is replaced, otherwise the record is
    added. Returns True if the file was written and False if not, so
    the caller can undo its change and tell the user.
    """
    data = load_data()
    records = data.get(collection, [])
    position = -1
    for index in range(len(records)):
        if records[index].get("id") == record.get("id"):
            position = index
    if position == -1:
        records.append(record)
    else:
        records[position] = record
    data[collection] = records
    return save_data(data)
