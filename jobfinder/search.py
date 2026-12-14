"""Section 2: Job Search and Discovery"""


def group_open_vacancies(vacancies: list, applied_ids: list,
                         today: str) -> dict:
    """US10: As a job seeker, I want open vacancies grouped by urgency
    and marked with my application status so that I can decide what to
    view first.
    """
    raise NotImplementedError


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
