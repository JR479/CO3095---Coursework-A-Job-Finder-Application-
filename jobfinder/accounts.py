"""Section 1: Job Seeker Accounts and Profiles"""


def register_account(email, password, confirm_password, existing_emails):
    """US01: As a job seeker, I want to create an account with my email address so that I can keep track of my job search."""
    raise NotImplementedError


def sign_in(email, password, accounts, failed_attempts, locked_until, now):
    """US02: As a returning job seeker, I want to sign in so that I can access my profile and applications."""
    raise NotImplementedError


def reset_password(email, reset_code, new_password, accounts, now):
    """US03: As a job seeker, I want to reset my password by email so that I can regain access if I forget it."""
    raise NotImplementedError


def sign_out(session):
    """US04: As a job seeker, I want to sign out so that I can safely use the application on a shared computer."""
    raise NotImplementedError


def update_contact_details(user, new_email, new_phone, new_postcode, preferred_contact, accounts):
    """US05: As a job seeker, I want to edit my contact details so that employers can reach me about an application."""
    raise NotImplementedError


def add_employment_history(user, job_title, employer, start_date, end_date, responsibilities):
    """US06: As a job seeker, I want to add my employment history to my profile so that employers can see my previous roles and responsibilities."""
    raise NotImplementedError


def add_education(user, institution, qualification, start_date, end_date, grade):
    """US07: As a job seeker, I want to add my education and qualifications to my profile so that employers can see what I have studied."""
    raise NotImplementedError


def add_skills(user, new_skills):
    """US08: As a job seeker, I want to list my skills on my profile so that employers can see what I could bring to a role."""
    raise NotImplementedError


def upload_cv(user, file_path):
    """US09: As a job seeker, I want to upload a CV to my profile so that I can reuse it when applying for jobs."""
    raise NotImplementedError
