"""Section 1: Job Seeker Accounts and Profiles"""


def register_job_seeker(name: str, email: str, password: str,
                        confirm_password: str, accounts: list,
                        blocked_passwords: list) -> str:
    """US01: As a job seeker, I want to create an account and receive
    specific feedback on invalid details so that I can complete
    registration.
    """
    raise NotImplementedError


def sign_in(email: str, password: str, accounts: list, session: dict,
            now: str) -> str:
    """US02: As a returning user, I want to sign in and recover access
    after a temporary lockout so that I can get back to my account.
    """
    raise NotImplementedError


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
