"""Section 4: Employers and Vacancy Management"""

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




def register_recruiter(name: str, email: str, password: str,
                       organisation_name: str, invitation_code: str,
                       accounts: list, organisations: list,
                       today: str) -> str:
    """US28: As a recruiter, I want to register a new organisation or
    join an existing one by invitation so that I can manage its
    vacancies.
    """
    raise NotImplementedError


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
