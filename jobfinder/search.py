"""Section 2: Job Search and Discovery"""
from jobfinder import days_between, to_date

CLOSING_SOON_DAYS = 7
NEW_LISTING_DAYS = 3


def group_open_vacancies(vacancies: list, applied_ids: list,
                         today: str) -> dict:
    """US10: As a job seeker, I want open vacancies grouped by urgency
    and marked with my application status so that I can decide what to
    view first.

    Each open vacancy goes in one list. A job posted today and
    closing tomorrow goes in "closing soon", even though it is new.
    The dictionary also includes groups with no vacancies.
    """
    groups = {"closing today": [], "closing soon": [], "new": [],
              "later": [], "no deadline": []}
    for vacancy in vacancies:
        # 1. A date on a draft doesn't make it public.
        if vacancy["status"] == "draft":
            continue
        # 2. The posting date must be valid and no later than today.
        if to_date(vacancy.get("publish_date")) is None:
            continue
        if vacancy["publish_date"] > today:
            continue
        # 3. A closed job can still have a future deadline.
        if vacancy["status"] != "published":
            continue
        deadline = vacancy.get("deadline", "")
        # 5. A blank or unreadable deadline goes in "no deadline".
        if to_date(deadline) is None:
            group = "no deadline"
        # 4. Leave out jobs whose deadline has passed.
        elif deadline < today:
            continue
        # 6. You can still apply on the closing day.
        elif deadline == today:
            group = "closing today"
        # 7. "Closing soon" takes priority over "new".
        elif days_between(today, deadline) <= CLOSING_SOON_DAYS:
            group = "closing soon"
        # 8. A posting exactly three days old still counts as new.
        elif days_between(vacancy["publish_date"], today) <= NEW_LISTING_DAYS:
            group = "new"
        else:
            group = "later"
        # 9. Keep jobs in the list after the user applies.
        if vacancy["id"] in applied_ids:
            status = "applied"
        else:
            status = "not applied"
        groups[group].append({"id": vacancy["id"],
                              "title": vacancy["title"],
                              "deadline": deadline,
                              "status": status})
    return groups


def match_vacancy_keywords(query: str, vacancy: dict) -> str:
    """US11: As a job seeker, I want to search with required words,
    exact phrases and excluded terms so that I can find relevant jobs.
    """
    raise NotImplementedError


def assess_profile_fit(vacancy: dict, profile: dict, today: str) -> tuple:
    """US12: As a job seeker, I want to see which essential
    requirements I meet and where my evidence is incomplete so that I
    can judge whether to apply.
    """
    raise NotImplementedError


def apply_vacancy_filters(vacancies: list, known_locations: list,
                          location: str, arrangement: str,
                          contract_type: str, minimum_salary: int) -> tuple:
    """US13: As a job seeker, I want to combine location, work
    arrangement, contract and salary filters so that I can narrow my
    search in one step.
    """
    raise NotImplementedError


def assess_work_arrangement(vacancy: dict, availability: dict) -> str:
    """US14: As a job seeker, I want to compare a role's remote
    restrictions, offices and required on-site days with my
    availability so that I can judge whether it is practical.
    """
    raise NotImplementedError


def assess_contract_fit(vacancy: dict, availability: dict) -> str:
    """US15: As a job seeker, I want to compare contract dates,
    duration and hours with my availability so that I can identify
    roles I can commit to.
    """
    raise NotImplementedError


def assess_pay_fit(pay_minimum: float, pay_maximum: float, pay_unit: str,
                   weekly_hours: float, paid_weeks: float,
                   target_salary: float) -> str:
    """US16: As a job seeker, I want to compare hourly, monthly and
    annual pay ranges against my minimum salary so that I can assess
    offers consistently.
    """
    raise NotImplementedError


def rank_vacancies(vacancies: list, criteria: list, query: str) -> tuple:
    """US17: As a job seeker, I want to choose how relevance, pay and
    posting date rank my results so that the most useful vacancies
    appear first.
    """
    raise NotImplementedError


def compare_saved_search_results(saved_search: dict, current_matches: list,
                                 vacancies: list) -> tuple:
    """US18: As a job seeker, I want to rerun a saved search and see
    what changed so that I can focus on new opportunities.
    """
    raise NotImplementedError
