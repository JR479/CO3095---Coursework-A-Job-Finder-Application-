"""Section 4: Employers and Vacancy Management"""

from jobfinder import (find_account, is_strong_password, is_valid_email,
                       next_id, save_record)


def _find_organisation(organisations, name):
    #Finds the organisation with the name that its searching for
    for organisation in organisations:
        if organisation["name"].lower() == name.strip().lower():
            return organisation
    return None

def _find_invitation(organisations, code):
    for organisation in organisations:
        for invitation in organisation.get("invitations", []):
            if invitation["code"] == code.strip():
                return [organisation, invitation]
    return None

def _join_or_create(organisations, organisation_name, found):
#Takes the invitation and then returns the organisation that sent it, or creates a new one
    if found is not None:
        found[1]["used"] = True
        return found[0]
    organisation = {"id": next_id(organisations, "O"),
                    "name": organisation_name.strip(), "website": "",
                    "description": "", "locations": [], "primary_site": "",
                    "public": False, "revision": 1, "invitations": []}
    organisations.append(organisation)
    return organisation

def _undo_join_or_create(organisations, organisation, found):
    """Reverse _join_or_create after a failed save."""
    if found is not None:
        found[1]["used"] = False
    else:
        organisations.remove(organisation)



def register_recruiter(name: str, email: str, password: str,
                       organisation_name: str, invitation_code: str,
                       accounts: list, organisations: list,
                       today: str) -> str:
    """US28: As a recruiter, I want to register a new organisation or
    join an existing one by invitation so that I can manage its
    vacancies.
    """
    joining = invitation_code.strip() != ""
    # 1.
    if name.strip() == "" or password == "":
        return "Error: your name and a password are needed"
    # 2.
    if not is_valid_email(email):
        return "Error: that does not look like an email address"
    # 3.
    if find_account(accounts, email) is not None:
        return "Error: an account with that email already exists"
    # 4.
    if not is_strong_password(password):
        return ("Error: the password needs 8 characters with a capital, "
                "a small letter and a number")
    # 5.
    if not joining and organisation_name.strip() == "":
        return "Error: enter the name of your organisation"
    # 6.
    if (not joining and _find_organisation(organisations,
                                           organisation_name) is not None):
        return ("Error: that organisation is already registered. Ask a "
                "colleague for an invitation code to join it")
    found = _find_invitation(organisations, invitation_code)
    # 7.
    if joining and (found is None or found[1]["used"]
                    or found[1]["expires"] < today):
        return "Error: that invitation code is not valid or has expired"
    # 8.
    if joining and found[1]["email"].lower() != email.strip().lower():
        return "Error: that invitation was sent to a different email"
    organisation = _join_or_create(organisations, organisation_name, found)
    account = {"id": next_id(accounts, "U"), "name": name.strip(),
               "email": email.strip().lower(), "password": password,
               "role": "recruiter", "organisation_id": organisation["id"],
               "verified": True, "disabled": False, "failed_attempts": 0,
               "locked_until": ""}
    accounts.append(account)
    # 9.
    if not (save_record("accounts", account)
            and save_record("organisations", organisation)):
        accounts.remove(account)
        _undo_join_or_create(organisations, organisation, found)
        return "Error: the registration could not be saved"
    return ("Recruiter account created for " + account["email"] + " at "
            + organisation["name"])


def save_company_profile(organisation: dict, changes: dict,
                         started_revision: int, recruiter: dict,
                         organisations: list, publish: bool) -> str:
    """US29: As a recruiter, I want to save company information
    privately and publish it when complete so that seekers see accurate
    employer details.
    """
    raise NotImplementedError


def save_vacancy_draft(recruiter: dict, draft: dict,
                       vacancies: list) -> str:
    """US30: As a recruiter, I want to save an incomplete vacancy draft
    while catching contradictory details early so that I can finish it
    later.
    """
    raise NotImplementedError


def publish_vacancy(vacancy: dict, recruiter: dict, organisation: dict,
                    today: str) -> str:
    """US31: As a recruiter, I want to validate a draft for immediate
    or scheduled publication so that job seekers see an advert they can
    use.
    """
    raise NotImplementedError


def edit_published_vacancy(vacancy: dict, recruiter: dict, changes: dict,
                           started_revision: int, application_count: int,
                           today: str) -> str:
    """US32: As a recruiter, I want to amend a published vacancy and
    highlight material changes so that applicants can review what
    changed.
    """
    raise NotImplementedError


def change_vacancy_availability(vacancy: dict, recruiter: dict, action: str,
                                effective_date: str, new_deadline: str,
                                queued_applications: int,
                                today: str) -> str:
    """US33: As a recruiter, I want to close or reopen a vacancy
    without losing existing applications so that I can manage when new
    applications are accepted.
    """
    raise NotImplementedError


def build_applicant_queue(recruiter: dict, vacancy: dict,
                          applications: list, status_filter: str,
                          date_from: str, date_to: str,
                          complete_only: bool) -> tuple:
    """US34: As a recruiter, I want to build a review queue using
    application status, dates and document completeness so that I can
    prioritise submissions.
    """
    raise NotImplementedError


def save_candidate_assessment(application: dict, recruiter: dict,
                              vacancy: dict, ratings: list, final: bool,
                              started_revision: int) -> str:
    """US35: As a recruiter, I want to save a structured assessment
    against the vacancy criteria so that my decision can be explained
    later.
    """
    raise NotImplementedError


def update_application_status(application: dict, recruiter: dict,
                              new_status: str, reason: str,
                              interview_date: str, started_revision: int,
                              today: str) -> str:
    """US36: As a recruiter, I want to update a candidate's status
    using valid transitions so that the candidate receives an accurate
    history of their application.
    """
    raise NotImplementedError
