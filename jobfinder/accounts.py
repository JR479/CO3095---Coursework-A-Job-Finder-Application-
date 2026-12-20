"""Section 1: Job Seeker Accounts and Profiles"""

from jobfinder import (MIN_PASSWORD_LENGTH, add_minutes, find_account,
                       has_required_characters, is_valid_email, next_id,
                       save_record)

MAX_FAILED_ATTEMPTS = 3      # wrong passwords allowed before a lockout
LOCKOUT_MINUTES = 15

# Passwords that are too easy to guess (checked in lower case).
COMMON_PASSWORDS = ["password1", "password123", "qwerty123", "letmein1",
                    "welcome1", "abc12345", "iloveyou1"]

def new_profile(account):
    """Return an empty profile for a newly registered job seeker."""
    return {"id": account["id"], "email": account["email"],
            "name": account["name"], "phone": "", "postcode": "",
            "headline": "", "revision": 1, "jobs": [],
            "qualifications": [], "skills": [], "cv": {},
            "preferences": {}}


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
    raise NotImplementedError


def resolve_sign_out(session: dict, action: str, saved_record: dict) -> str:
    """US04: As a signed-in user, I want to choose whether to save,
    discard or return to unsaved work when I sign out so that I can
    leave safely.
    """
    raise NotImplementedError


def update_contact_details(profile: dict, new_phone: str, new_postcode: str,
                           new_email: str, code: str, started_revision: int,
                           accounts: list, pending_code: dict,
                           now: str) -> str:
    """US05: As a job seeker, I want to update my contact details and
    confirm a new sign-in email so that my account remains reachable.
    """
    raise NotImplementedError


def save_employment_record(profile: dict, job: dict, today: str) -> str:
    """US06: As a job seeker, I want to record and edit current and
    past jobs so that my profile accurately represents my work history.
    """
    raise NotImplementedError


def save_qualification(profile: dict, qualification: dict,
                       today: str) -> str:
    """US07: As a job seeker, I want to record completed and ongoing
    qualifications, including results and expiry dates, so that
    employers can judge my eligibility.
    """
    raise NotImplementedError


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
