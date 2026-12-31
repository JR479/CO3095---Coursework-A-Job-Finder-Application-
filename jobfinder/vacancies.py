"""Section 4: Employers and Vacancy Management"""

from jobfinder import (CONTRACT_TYPES, PAY_UNITS, find_account, find_by_id, has_duplicates, is_strong_password, is_valid_email,
                       next_id, save_record)
from jobfinder import to_date


MAX_WEEKLY_HOURS = 48
#These are fields that can not change once people apply
PROTECTED_FIELDS = ["title", "contract_type", "arrangement"]
#The names that are accepted for the days of the week
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday"]
#Adverts require this before publishing
ADVERT_FIELDS = ["title", "description", "arrangement", "contract_type",
                 "deadline"]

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
    #Undos Join or create if a save fails
    if found is not None:
        found[1]["used"] = False
    else:
        organisations.remove(organisation)

def _restore(record, backup):
    #Changes the record back to how it was after the save fails
    record.clear()
    record.update(backup)

def _is_valid_url(url):
    #A check for web addresses
    if " " in url:
        return False
    if not (url.startswith("http://") or url.startswith("https://")):
        return False
    return "." in url.split("//")[1]

def _owns(recruiter, record):
    #True only if the recruiter works for the organisation in the records.
    return (recruiter.get("role") == "recruiter"
            and recruiter.get("organisation_id", "") != ""
            and recruiter["organisation_id"] == record.get(
                "organisation_id"))

def _can_save_draft(recruiter, existing):
    #Checks if the recruiter can save a vacancy as a draft.
    #A new draft needs only a recruiter account, existing vacancy must belong to recruiter organisation
    if recruiter.get("role") != "recruiter":
        return False
    if existing is None:
        return True
    return _owns(recruiter, existing) and existing["status"] == "draft"

def _store_draft(vacancies, draft, recruiter):
    #Adds new draft vacancy or updates current draft being edited.
    existing = find_by_id(vacancies, draft.get("id", ""))
    if existing is not None:
        existing.update(draft)
        existing["revision"] = existing["revision"] + 1
        return existing
    vacancy = {"id": next_id(vacancies, "V"),
               "organisation_id": recruiter["organisation_id"],
               "organisation": "", "recruiter": recruiter["email"],
               "title": "", "description": "", "location": "",
               "arrangement": "",
               "sites": [], "remote_regions": [], "onsite_days": 0,
               "required_weekdays": [], "contract_type": "",
               "start_date": "", "end_date": "", "weekly_hours": 0,
               "paid_weeks": 52, "pay_min": 0, "pay_max": 0,
               "pay_unit": "", "essential_skills": [],
               "essential_qualifications": [],
               "min_experience_months": 0, "cv_required": True,
               "cover_letter_required": False, "publish_date": "",
               "deadline": "", "status": "draft", "revision": 1}
    vacancy.update(draft)
    vacancy["id"] = next_id(vacancies, "V")
    vacancies.append(vacancy)
    return vacancy

def _skill_names(vacancy):
    #Returns the names of the essential skills needed for the vacancy
    names = []
    for skill in vacancy.get("essential_skills", []):
        names.append(skill["name"])
    return names

def _missing_advert_fields(vacancy):
    #Returns adverts that are blank
    missing = []
    for field in ADVERT_FIELDS:
        if str(vacancy.get(field, "")).strip() == "":
            missing.append(field)
    return missing

def _workplace_error(vacancy):
    #Checks the office details on edited ones or new ones
    sites = vacancy.get("sites", [])
    days = vacancy.get("onsite_days", 0)
    #Only whole days are counter
    if days not in [0, 1, 2, 3, 4, 5, 6, 7]:
        return "Error: days on site must be a whole number from 0 to 7"
    if vacancy.get("arrangement") == "remote":
        if (vacancy.get("onsite_days", 0) != 0
                or vacancy.get("required_weekdays")):
            return "Error: a remote job cannot have required office days"
    elif not sites:
        return "Error: a job with office days needs at least one site"
    required = vacancy.get("required_weekdays", [])
    if has_duplicates(required):
        return "Error: the same weekday is listed twice"
    for day in required:
        #Capitals is the first letter and lowercase after
        if day[:1].upper() + day[1:].lower() not in WEEKDAYS:
            return "Error: '" + day + "' is not a day of the week"
    if len(required) > days:
        return "Error: there are more required weekdays than days on site"
    # Search uses the first office as the location when a draft is saved.
    location = "Remote"
    if sites:
        location = sites[0]
    if vacancy.get("location", location) != location:
        return "Error: the advert location should be " + location
    return ""

def _detail_error(vacancy):
    #Checks for skills, experience and pay on adverts
    for skill in vacancy.get("essential_skills", []):
        # the same 1 to 5 scale that job seekers use (US08)
        if (skill["name"].strip() == ""
                or skill["level"] not in [1, 2, 3, 4, 5]):
            return ("Error: each essential skill needs a name and a level "
                    "from 1 to 5")
    months = vacancy.get("min_experience_months", 0)
    # US12 counts experience in complete months
    if months < 0 or months % 1 != 0:
        return ("Error: the months of experience needed must be a whole "
                "number, 0 or more")
    low = vacancy.get("pay_min", 0)
    high = vacancy.get("pay_max", 0)
    if high != 0 and high < low:
        return "Error: the highest pay is less than the lowest pay"
    if (low != 0 or high != 0) and vacancy.get("pay_unit") not in PAY_UNITS:
        return "Error: pay must be per hour, month or year"
    # US16 cannot work out hourly pay per year without the weekly hours
    if (vacancy.get("pay_unit") == "hour" and (low != 0 or high != 0)
            and vacancy.get("weekly_hours", 0) <= 0):
        return "Error: hourly pay needs the weekly hours"
    if not 1 <= vacancy.get("paid_weeks", 52) <= 52:
        return "Error: paid weeks a year must be from 1 to 52"
    return ""

def _changes_field(vacancy, changes, fields):
    #Outputs true if the changes produces a new value to any of the fields listed
    for field in fields:
        if field in changes and changes[field] != vacancy.get(field):
            return True
    return False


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
    name = changes.get("name", "").strip()
    website = changes.get("website", "").strip()
    locations = changes.get("locations", [])
    primary_site = changes.get("primary_site", "").strip()
    # 1.
    if recruiter.get("organisation_id") != organisation["id"]:
        return "Error: you can only edit your own organisation"
    # 2.
    if organisation["revision"] != started_revision:
        return "Error: the profile was changed after you opened it"
    # 3.
    if name == "":
        return "Error: the organisation needs a name"
    other = _find_organisation(organisations, name)
    # 4.
    if other is not None and other["id"] != organisation["id"]:
        return "Error: another organisation already uses that name"
    # 5.
    if website != "" and not _is_valid_url(website):
        return "Error: the website should start with http:// or https://"
    # 6.
    if has_duplicates(locations):
        return "Error: the same location has been entered twice"
    # 7.
    if primary_site != "" and primary_site not in locations:
        return "Error: the primary site must be one of the locations"
    # 8.
    if publish and (website == "" or primary_site == ""
                    or changes.get("description", "").strip() == ""):
        return ("Error: a website, a description and a primary site are "
                "needed before the profile can be published")
    backup = dict(organisation)
    organisation["name"] = name
    organisation["website"] = website
    organisation["description"] = changes.get("description", "").strip()
    organisation["locations"] = locations
    organisation["primary_site"] = primary_site
    organisation["public"] = publish
    organisation["revision"] = organisation["revision"] + 1
    # 9.
    if not save_record("organisations", organisation):
        _restore(organisation, backup)
        return "Error: the company profile could not be saved"
    return ("Company profile saved (public: "
            + str(organisation["public"]) + ")")


def save_vacancy_draft(recruiter: dict, draft: dict,
                       vacancies: list) -> str:
    """US30: As a recruiter, I want to save an incomplete vacancy draft
    while catching contradictory details early so that I can finish it
    later.
    """
    existing = find_by_id(vacancies, draft.get("id", ""))
    start = draft.get("start_date", "")
    end = draft.get("end_date", "")
    opens = draft.get("publish_date", "")
    closes = draft.get("deadline", "")
    # 1.
    if not _can_save_draft(recruiter, existing):
        return "Error: you are not allowed to save this vacancy as a draft"
    # 2.
    if draft.get("title", "").strip() == "":
        return "Error: the vacancy needs a title"
    # 3.
    if draft.get("contract_type", "") not in [""] + CONTRACT_TYPES:
        return "Error: the contract type must be permanent or fixed-term"
    # 4.
    if start != "" and end != "" and end < start:
        return "Error: the contract ends before it starts"
    # 5.
    if opens != "" and closes != "" and closes < opens:
        return "Error: the advert closes before it opens"
    # 6.
    if not 0 <= draft.get("weekly_hours", 0) <= MAX_WEEKLY_HOURS:
        return ("Error: weekly hours must be between 0 and "
                + str(MAX_WEEKLY_HOURS))
    # 7.
    if draft.get("pay_unit", "") not in [""] + PAY_UNITS:
        return "Error: pay must be per hour, month or year"
    # 8.
    if draft.get("pay_max", 0) != 0 and (draft["pay_max"]
                                         < draft.get("pay_min", 0)):
        return "Error: the highest pay is less than the lowest pay"
    # 9.
    if has_duplicates(_skill_names(draft)):
        return "Error: the same essential skill has been entered twice"
    vacancy = _store_draft(vacancies, draft, recruiter)
    return "Draft " + vacancy["id"] + " saved: " + vacancy["title"]


def publish_vacancy(vacancy: dict, recruiter: dict, organisation: dict,
                    today: str) -> str:
    """US31: As a recruiter, I want to validate a draft for immediate
    or scheduled publication so that job seekers see an advert they can
    use.
    """
    # 1.
    if not _owns(recruiter, vacancy):
        return "Error: you can only publish your own organisation's vacancies"
    # 2. only a draft can be published (a closed one is reopened instead)
    if vacancy["status"] != "draft":
        return "Error: this vacancy has already been published"
    # 3.
    if not organisation.get("public", False):
        return ("Error: publish your company profile first so job "
                "seekers can see who you are")
    missing = _missing_advert_fields(vacancy)
    # 4.
    if len(missing) > 0:
        return "Error: the advert still needs: " + ", ".join(missing)
    # 5 and 6. Check offices and compulsory days before publishing.
    error = _workplace_error(vacancy)
    if error:
        return error
    # The draft menu also lets through skills, experience and pay that
    # job seekers cannot use.
    error = _detail_error(vacancy)
    if error:
        return error
    # 7.
    if to_date(vacancy["deadline"]) is None:
        return "Error: the deadline must be a real date (YYYY-MM-DD)"
    if vacancy["publish_date"] and to_date(vacancy["publish_date"]) is None:
        return "Error: the opening date must be a real date (YYYY-MM-DD)"
    if vacancy["deadline"] < today:
        return "Error: the deadline has already passed"
    if vacancy["deadline"] < vacancy["publish_date"]:
        return "Error: the advert closes before it opens"
    backup = dict(vacancy)
    # 8.
    if vacancy["publish_date"] > today:
        message = ("Vacancy scheduled. It will be shown from "
                   + vacancy["publish_date"])
    else:
        vacancy["publish_date"] = today
        message = "Vacancy published"
    vacancy["status"] = "published"
    vacancy["revision"] = vacancy["revision"] + 1
    # 9.
    if not save_record("vacancies", vacancy):
        _restore(vacancy, backup)
        return "Error: the vacancy could not be published, try again"
    return message


def edit_published_vacancy(vacancy: dict, recruiter: dict, changes: dict,
                           started_revision: int, application_count: int,
                           today: str) -> str:
    """US32: As a recruiter, I want to amend a published vacancy and
    highlight material changes so that applicants can review what
    changed.
    """
    # 1.
    if not vacancy:
        return "Error: that vacancy does not exist"
    # 2.
    if not _owns(recruiter, vacancy):
        return "Error: you can only edit your own organisation's vacancies"
    # 3.
    deadline = vacancy.get("deadline", "")
    if (vacancy["status"] != "published"
            or (deadline != "" and deadline < today)):
        return "Error: only a published vacancy that is open can be edited"
    # 4.
    if vacancy["revision"] != started_revision:
        return "Error: the vacancy was changed after you opened it"
    proposed = dict(vacancy)
    proposed.update(changes)
    if proposed == vacancy:
        return "Nothing was changed."
    if "title" in changes and changes["title"].strip() == "":
        return "Error: the vacancy needs a title"
    # 5.
    if application_count > 0 and _changes_field(vacancy, changes,
                                                PROTECTED_FIELDS):
        return ("Error: the title, contract type and work arrangement "
                "cannot change once people have applied")
    # 6.
    if "deadline" in changes:
        if to_date(changes["deadline"]) is None:
            return "Error: the new deadline must be a real date (YYYY-MM-DD)"
        if changes["deadline"] < today:
            return "Error: the new deadline is in the past"
        if changes["deadline"] < vacancy.get("publish_date", ""):
            return "Error: the advert closes before it opens"
    error = _workplace_error(proposed)
    if error:
        return error
    # For example, new pay on an advert that had no pay unit.
    error = _detail_error(proposed)
    if error:
        return error
    highlights = []
    # 7.
    if _changes_field(vacancy, changes, ["pay_min", "pay_max", "pay_unit"]):
        highlights.append("Pay has changed")
    # 8.
    if application_count > 0 and _changes_field(vacancy, changes,
                                                ["deadline"]):
        highlights.append("Deadline has changed: applicants will be told")
    backup = dict(vacancy)
    vacancy.update(changes)
    # Keep the earlier highlights too, so applicants can still see them.
    earlier = []
    for old in backup.get("highlights", []):
        if old not in highlights:
            earlier.append(old)
    vacancy["highlights"] = highlights + earlier
    vacancy["revision"] = vacancy["revision"] + 1
    # 9.
    if not save_record("vacancies", vacancy):
        _restore(vacancy, backup)
        return "Error: the changes could not be saved"
    return ("Vacancy updated. Changes to highlight: "
            + str(len(highlights)))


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
