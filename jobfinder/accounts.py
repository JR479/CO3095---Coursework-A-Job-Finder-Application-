"""Section 1: Job Seeker Accounts and Profiles"""
import random

from jobfinder import (MIN_PASSWORD_LENGTH, add_minutes, find_account,
                       has_required_characters, is_strong_password,
                       is_valid_email, next_id, save_record)
from jobfinder import EXPIRING_TYPES, find_by_id, to_date

MAX_FAILED_ATTEMPTS = 3      # wrong passwords allowed before a lockout
LOCKOUT_MINUTES = 15
CODE_MINUTES = 30            # how long a reset or confirmation code lasts
# Passwords that are too easy to guess (checked in lower case).
COMMON_PASSWORDS = ["password1", "password123", "qwerty123", "letmein1",
                    "welcome1", "abc12345", "iloveyou1"]


# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------

def new_profile(account):
    """Return an empty profile for a newly registered job seeker."""
    return {"id": account["id"], "email": account["email"],
            "name": account["name"], "phone": "", "postcode": "",
            "headline": "", "revision": 1, "jobs": [],
            "qualifications": [], "skills": [], "cv": {},
            "preferences": {}}


def issue_reset_code(email, accounts, reset_codes, now):
    """Put a new password reset code in the test mailbox.

    The app cannot send real email, so the reset_codes list is the
    "local test mailbox". Returns the code, or "" if no account has
    that email address.
    """
    account = find_account(accounts, email)
    if account is None:
        return ""
    code = str(random.randint(100000, 999999))
    reset_codes.append({"id": next_id(reset_codes, "C"), "code": code,
                        "email": account["email"],
                        "expires": add_minutes(now, CODE_MINUTES),
                        "used": False})
    return code


def _find_code(reset_codes, code):
    """Return the newest reset code record with this code, or None."""
    found = None
    for record in reset_codes:
        if record["code"] == code:
            found = record
    return found


def _end_session(session):
    """Clear the session so that nobody is signed in."""
    session["email"] = ""
    session["role"] = ""
    session["pending"] = {}


def _valid_changes(changes):
    """True if there is at least one change and none of them is blank."""
    if len(changes) == 0:
        return False
    for field in changes:
        if str(changes[field]).strip() == "":
            return False
    return True


def _is_valid_phone(phone):
    """True for 10 to 15 digits, with spaces and a leading + allowed."""
    # split the number at the spaces and join the pieces without them
    digits = "".join(phone.split(" "))
    if digits.startswith("+"):
        digits = digits[1:]
    return digits.isdigit() and 10 <= len(digits) <= 15


def _restore(record, backup):
    """Put a record back to how it was before a failed save."""
    record.clear()
    record.update(backup)


def _store_item(items, item, prefix):
    """Add a new item to a profile list, or update the one being edited."""
    existing = find_by_id(items, item.get("id", ""))
    if existing is None:
        item["id"] = next_id(items, prefix)
        items.append(item)
    else:
        existing.update(item)


def _is_duplicate_job(jobs, job):
    """True if another job has the same employer, title and start date."""
    for other in jobs:
        if (other["id"] != job.get("id", "")
                and other["employer"].lower() == job["employer"].lower()
                and other["title"].lower() == job["title"].lower()
                and other["start_date"] == job["start_date"]):
            return True
    return False


def _is_duplicate_award(qualifications, qualification):
    """True if another qualification has the same title and award date."""
    for other in qualifications:
        if (other["id"] != qualification.get("id", "")
                and other["title"].lower() == qualification["title"].lower()
                and other["award_date"] == qualification["award_date"]):
            return True
    return False


# ---------------------------------------------------------------------
# User stories
# ---------------------------------------------------------------------

def register_job_seeker(name: str, email: str, password: str,
                        confirm_password: str, accounts: list,
                        blocked_passwords: list) -> str:
    """US01: As a job seeker, I want to create an account and receive
    specific feedback on invalid details so that I can complete
    registration.
    """
    # 1.
    if name.strip() == "":
        return "Error: please enter your name"
    # 2.
    if not is_valid_email(email):
        return "Error: that does not look like an email address"
    # 3.
    if find_account(accounts, email) is not None:
        return "Error: an account with that email already exists"
    # 4.
    if len(password) < MIN_PASSWORD_LENGTH:
        return ("Error: the password needs at least "
                + str(MIN_PASSWORD_LENGTH) + " characters")
    # 5.
    if not has_required_characters(password):
        return ("Error: the password needs a capital letter, a small "
                "letter and a number")
    username = email.split("@")[0].lower()
    # 6.
    if username in password.lower():
        return "Error: the password must not contain your email name"
    # 7.
    if password.lower() in blocked_passwords:
        return "Error: that password is too common, choose another"
    # 8.
    if password != confirm_password:
        return "Error: the two passwords do not match"
    account = {"id": next_id(accounts, "U"), "name": name.strip(),
               "email": email.lower(), "password": password,
               "role": "seeker", "verified": True, "disabled": False,
               "failed_attempts": 0, "locked_until": ""}
    accounts.append(account)
    # 9.
    if not save_record("accounts", account):
        accounts.remove(account)
        return "Error: the account could not be saved, please try again"
    return "Account created for " + account["email"]


def sign_in(email: str, password: str, accounts: list, session: dict,
            now: str) -> str:
    """US02: As a returning user, I want to sign in and recover access
    after a temporary lockout so that I can get back to my account.
    """
    account = find_account(accounts, email)
    # 1.
    if account is None:
        return "Error: there is no account with that email"
    # 2.
    if account["disabled"]:
        return "Error: this account has been disabled"
    # 3.
    if account["locked_until"] != "" and now < account["locked_until"]:
        return ("Error: too many wrong passwords, try again after "
                + account["locked_until"])
    # 4. the lockout time has passed, so start counting again
    if account["locked_until"] != "":
        account["locked_until"] = ""
        account["failed_attempts"] = 0
    # 5.
    if password != account["password"]:
        account["failed_attempts"] = account["failed_attempts"] + 1
        # 6.
        if account["failed_attempts"] >= MAX_FAILED_ATTEMPTS:
            account["locked_until"] = add_minutes(now, LOCKOUT_MINUTES)
            return ("Error: wrong password. The account is locked for "
                    + str(LOCKOUT_MINUTES) + " minutes")
        return "Error: wrong password"
    # 7.
    if not account["verified"]:
        return "Error: this email address has not been verified yet"
    # 8.
    if account["failed_attempts"] > 0:
        account["failed_attempts"] = 0
    # 9.
    if session.get("email", "") not in ["", account["email"]]:
        return ("Error: " + session["email"] + " is signed in on this "
                "computer and must sign out first")
    session["email"] = account["email"]
    session["role"] = account["role"]
    session["pending"] = session.get("pending", {})
    return "Signed in as " + account["name"]


def complete_password_reset(email: str, code: str, new_password: str,
                            confirm_password: str, accounts: list,
                            reset_codes: list, now: str) -> str:
    """US03: As a user who has forgotten my password, I want to use a
    reset code from the app's local test mailbox so that I can regain
    access.
    """
    # 1.
    if len(code) != 6 or not code.isdigit():
        return "Error: a reset code is 6 digits"
    record = _find_code(reset_codes, code)
    # 2.
    if record is None:
        return "Error: that reset code is not recognised"
    account = find_account(accounts, email)
    # 3.
    if account is None or record["email"] != account["email"]:
        return "Error: that reset code was sent to a different account"
    # 4.
    if record["used"]:
        return "Error: that reset code has already been used"
    # 5.
    if now > record["expires"]:
        return "Error: that reset code has expired, ask for a new one"
    # 6.
    if not is_strong_password(new_password):
        return ("Error: the password needs " + str(MIN_PASSWORD_LENGTH)
                + " characters with a capital, a small letter and a "
                "number")
    # 7.
    if new_password == account["password"]:
        return "Error: the new password is the same as the old one"
    # 8.
    if new_password != confirm_password:
        return "Error: the two passwords do not match"
    backup = dict(account)
    account["password"] = new_password
    account["failed_attempts"] = 0
    account["locked_until"] = ""
    # 9.
    if not save_record("accounts", account):
        _restore(account, backup)
        return "Error: the new password could not be saved"
    record["used"] = True
    return "Password changed. You can now sign in"


def resolve_sign_out(session: dict, action: str, saved_record: dict) -> str:
    """US04: As a signed-in user, I want to choose whether to save,
    discard or return to unsaved work when I sign out so that I can
    leave safely.

    Unsaved work is kept in session["pending"] as the changes, the list
    the record is saved in and the revision the record had when editing
    began. saved_record is the stored record those changes belong to.
    """
    # 1.
    if session.get("email", "") == "":
        return "You are not signed in"
    pending = session.get("pending", {})
    # 2.
    if not pending:
        _end_session(session)
        return "Signed out"
    # 3.
    if action not in ["save", "discard", "cancel"]:
        return "Error: choose save, discard or cancel"
    # 4.
    if action == "cancel":
        return "Sign-out cancelled. Your unsaved changes are still open"
    # 5.
    if action == "discard":
        _end_session(session)
        return "Signed out. Your unsaved changes were discarded"
    # 6.
    if not saved_record:
        return "Error: the record you were editing no longer exists"
    # 7.
    if not _valid_changes(pending["changes"]):
        return "Error: your unsaved changes include a blank value"
    # 8.
    if saved_record["revision"] != pending["revision"]:
        return "Error: the record was changed after you started editing"
    backup = dict(saved_record)
    saved_record.update(pending["changes"])
    saved_record["revision"] = saved_record["revision"] + 1
    # 9.
    if not save_record(pending["collection"], saved_record):
        _restore(saved_record, backup)
        return "Error: your changes could not be saved. Still signed in"
    _end_session(session)
    return "Your changes were saved and you are signed out"


def update_contact_details(profile: dict, new_phone: str, new_postcode: str,
                           new_email: str, code: str, started_revision: int,
                           accounts: list, pending_code: dict,
                           now: str) -> str:
    """US05: As a job seeker, I want to update my contact details and
    confirm a new sign-in email so that my account remains reachable.

    A new email is only used after the code sent to it has been typed
    in. pending_code holds that code between the two calls and is empty
    when no code is waiting.
    """
    new_email = new_email.strip().lower()
    # 1.
    if not _is_valid_phone(new_phone):
        return "Error: the phone number should be 10 to 15 digits"
    # 2.
    if not is_valid_email(new_email):
        return "Error: that does not look like an email address"
    # 3.
    if new_email == profile["email"]:
        message = "Contact details updated"
    # 4.
    elif find_account(accounts, new_email) is not None:
        return "Error: another account already uses that email"
    # 5.
    elif pending_code.get("email", "") != new_email:
        pending_code["email"] = new_email
        pending_code["code"] = str(random.randint(100000, 999999))
        pending_code["expires"] = add_minutes(now, CODE_MINUTES)
        return ("A confirmation code has been sent to " + new_email
                + ". Enter it to finish the change")
    # 6.
    elif now > pending_code["expires"]:
        pending_code.clear()
        return "Error: the confirmation code has expired, please start again"
    # 7.
    elif code != pending_code["code"]:
        return "Error: the confirmation code is not correct"
    else:
        message = "Contact details and sign-in email updated"
    # 8.
    if profile["revision"] != started_revision:
        return "Error: your profile was changed after you started editing"
    account = find_account(accounts, profile["email"])
    if account is None:
        return "Error: the account for this profile could not be found"
    profile_backup = dict(profile)
    account_backup = dict(account)
    profile["phone"] = new_phone.strip()
    profile["postcode"] = new_postcode.strip().upper()
    profile["email"] = new_email
    profile["revision"] = profile["revision"] + 1
    account["email"] = new_email
    # 9.
    if not (save_record("profiles", profile)
            and save_record("accounts", account)):
        _restore(profile, profile_backup)
        _restore(account, account_backup)
        return "Error: your contact details could not be saved"
    pending_code.clear()
    return message


def save_employment_record(profile: dict, job: dict, today: str) -> str:
    """US06: As a job seeker, I want to record and edit current and
    past jobs so that my profile accurately represents my work history.

    job["id"] is blank for a new job, or the id of the job to change.
    """
    jobs = profile["jobs"]
    # 1.
    if job.get("id", "") != "" and find_by_id(jobs, job["id"]) is None:
        return "Error: there is no job with that id on your profile"
    # 2.
    if job["employer"].strip() == "" or job["title"].strip() == "":
        return "Error: the employer and the job title are both needed"
    # 3.
    if to_date(job["start_date"]) is None:
        return "Error: the start date must be a real date (YYYY-MM-DD)"
    # 4.
    if job["start_date"] > today:
        return "Error: the start date is in the future"
    # 5.
    if job["current"] and job["end_date"] != "":
        return "Error: a current job cannot have an end date"
    # 6.
    if not job["current"] and to_date(job["end_date"]) is None:
        return "Error: a past job needs an end date (YYYY-MM-DD)"
    # 7.
    if not job["current"] and job["end_date"] < job["start_date"]:
        return "Error: the end date is before the start date"
    # 8.
    if not job["current"] and job["end_date"] > today:
        return "Error: a past job cannot end in the future"
    # 9.
    if _is_duplicate_job(jobs, job):
        return "Error: this job is already on your profile"
    _store_item(jobs, job, profile["id"] + "-J")
    profile["revision"] = profile["revision"] + 1
    return "Job saved: " + job["title"] + " at " + job["employer"]


def save_qualification(profile: dict, qualification: dict,
                       today: str) -> str:
    """US07: As a job seeker, I want to record completed and ongoing
    qualifications, including results and expiry dates, so that
    employers can judge my eligibility.

    qualification["status"] is "completed" or "ongoing". The dates and
    the result are blank when they do not apply.
    """
    item_id = qualification.get("id", "")
    if (item_id != ""
            and find_by_id(profile["qualifications"], item_id) is None):
        return "Error: there is no qualification with that id on your profile"
    completed = qualification["status"] == "completed"
    award = qualification["award_date"]
    expiry = qualification["expiry_date"]
    # 1.
    if qualification["title"].strip() == "":
        return "Error: the qualification needs a title"
    # 2.
    if to_date(qualification["start_date"]) is None:
        return "Error: the start date must be a real date (YYYY-MM-DD)"
    # 3.
    if completed and to_date(award) is None:
        return "Error: a completed qualification needs an award date"
    # 4.
    if completed and award < qualification["start_date"]:
        return "Error: the award date is before the start date"
    # 5.
    if completed and award > today:
        return "Error: the award date is in the future"
    # 6. an ongoing course has not been awarded, so it has no result,
    # award date or expiry date yet
    if not completed and (qualification["result"].strip() != ""
                          or award != "" or expiry != ""):
        return ("Error: a course that is still ongoing cannot have a "
                "result, an award date or an expiry date yet")
    # 7.
    if expiry != "" and qualification["type"] not in EXPIRING_TYPES:
        return ("Error: a " + qualification["type"]
                + " does not expire, so leave the expiry date blank")
    # 8.
    if expiry != "" and to_date(expiry) is None:
        return "Error: the expiry date must be a real date (YYYY-MM-DD)"
    if expiry != "" and expiry < award:
        return "Error: the expiry date is before the award date"
    # 9.
    if _is_duplicate_award(profile["qualifications"], qualification):
        return "Error: this qualification is already on your profile"
    _store_item(profile["qualifications"], qualification,
                profile["id"] + "-Q")
    profile["revision"] = profile["revision"] + 1
    return "Qualification saved: " + qualification["title"]


def save_skill_with_evidence(profile: dict, skill: dict, profiles: list,
                             today: str) -> str:
    """US08: As a job seeker, I want to record my skill levels and link
    them to supporting experience or qualifications so that employers
    can see the evidence.
    """
    raise NotImplementedError


def upload_cv(profile: dict, file_details: dict,
              confirm_replace: bool) -> str:
    """US09: As a job seeker, I want to add or replace my CV so that I
    can reuse the correct document in future applications.
    """
    raise NotImplementedError
