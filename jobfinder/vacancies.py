"""Section 4: Employers and Vacancy Management"""


def register_employer(email, password, confirm_password, company_name, existing_emails):
    """US28: As a recruiter, I want to register for an employer account so that I can manage recruitment for my organisation."""
    raise NotImplementedError


def create_company_profile(employer, company_name, description, website, company_size):
    """US29: As a recruiter, I want to create a company profile so that job seekers can learn about my organisation when viewing a vacancy."""
    raise NotImplementedError


def draft_vacancy(employer, title, responsibilities, requirements, employment_details):
    """US30: As a recruiter, I want to draft a vacancy with its responsibilities, requirements and employment details so that I can prepare the advert before it goes live."""
    raise NotImplementedError


def publish_vacancy(vacancy, employer, today):
    """US31: As a recruiter, I want to publish a drafted vacancy so that job seekers can find it and apply."""
    raise NotImplementedError


def edit_vacancy(vacancy, employer, changes):
    """US32: As a recruiter, I want to edit a published vacancy so that I can correct mistakes or update the role details."""
    raise NotImplementedError


def close_vacancy(vacancy, employer, reason):
    """US33: As a recruiter, I want to close a vacancy so that I stop receiving applications once the role is filled."""
    raise NotImplementedError


def view_applicants(vacancy, employer, applications):
    """US34: As a recruiter, I want to view the applicants for a specific vacancy so that I can see who has applied for that role."""
    raise NotImplementedError


def read_application(application, employer):
    """US35: As a recruiter, I want to open an application and read the candidate's submitted profile, CV and cover letter, if provided, so that I can assess their suitability."""
    raise NotImplementedError


def update_application_status(application, employer, new_status):
    """US36: As a recruiter, I want to update an application's status so that the candidate can see whether they are under review, shortlisted or unsuccessful."""
    raise NotImplementedError
