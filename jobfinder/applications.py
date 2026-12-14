"""Section 3: Shortlisting and Applying"""


def update_shortlist(shortlist: list, action: str, vacancy_id: str,
                     priority: int, notes: str, vacancies: list,
                     applied_ids: list) -> str:
    """US19: As a job seeker, I want to add, prioritise, annotate,
    archive and restore shortlisted vacancies so that I can manage the
    roles I am considering.
    """
    raise NotImplementedError


def compare_shortlisted_vacancies(selected_ids: list, shortlist: list,
                                  vacancies: list,
                                  include_archived: bool) -> tuple:
    """US20: As a job seeker, I want to compare selected shortlisted
    vacancies by pay, work arrangement and requirements so that I can
    choose where to apply.
    """
    raise NotImplementedError


def start_application(user: dict, vacancy: dict, profile: dict,
                      applications: list, today: str) -> str:
    """US21: As a job seeker, I want to start a draft using my saved
    profile and CV so that I can apply without re-entering my details.
    """
    raise NotImplementedError


def render_cover_letter(application: dict, template_name: str,
                        templates: dict, values: dict,
                        confirm_replace: bool) -> str:
    """US22: As a job seeker, I want to personalise a cover letter from
    a template so that I can reuse its structure while tailoring it to
    a vacancy.
    """
    raise NotImplementedError


def refresh_application_draft(draft: dict, started_revision: int,
                              profile: dict, vacancy: dict, choices: dict,
                              today: str) -> str:
    """US23: As a job seeker, I want to control how an existing draft
    incorporates newer profile, CV and vacancy details so that I can
    preserve my edits.
    """
    raise NotImplementedError


def prepare_application_preview(draft: dict, profile: dict, vacancy: dict,
                                cv_details: dict, today: str) -> tuple:
    """US24: As a job seeker, I want to preview what the employer will
    receive and distinguish blocking issues from warnings so that I can
    fix my application.
    """
    raise NotImplementedError


def submit_application(draft: dict, email: str, request: dict,
                       vacancy: dict, blocking_issues: list,
                       today: str) -> str:
    """US25: As a job seeker, I want to submit a valid draft once and
    receive a receipt so that I can confirm my application was
    recorded.
    """
    raise NotImplementedError


def manage_application_follow_up(application: dict, follow_up_date: str,
                                 confirm_replace: bool, today: str) -> str:
    """US26: As a job seeker, I want to track application history and
    manage a follow-up date so that I know when to contact an employer.
    """
    raise NotImplementedError


def withdraw_application(application: dict, email: str, reason: str,
                         confirmed: bool, today: str) -> str:
    """US27: As a job seeker, I want to withdraw an active application
    and cancel its reminder so that the employer knows I am no longer
    available.
    """
    raise NotImplementedError
