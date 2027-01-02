"""Job Finder: the text menu for the whole application.

Run this file to start the program. Each section of the menu collects
what the user types, calls the user story functions in the jobfinder
package and prints what they return. All data is read from the data
file at the start and written back after every action.
"""
import random
from datetime import datetime

from jobfinder import (ARRANGEMENTS, CONTRACT_TYPES, QUALIFICATION_TYPES,
                       add_days, find_account, find_by_id, load_data,
                       next_id, save_data, to_date)
from jobfinder import accounts, applications, search, vacancies

data = {}                  # everything from the data file
session = {"email": "", "role": "", "pending": {}}
pending_code = {}          # code waiting for a change of email (US05)
results = []               # vacancies found by the last search or filter

NO_VACANCY = "There is no vacancy with that id."
NO_APPLICATION = "You do not have an application with that id."
DEFAULT_PREFERENCES = {"remote_only": False, "region": "", "locations": [],
                       "onsite_days": 5,
                       "weekdays": ["Monday", "Tuesday", "Wednesday",
                                    "Thursday", "Friday"],
                       "contract_types": ["permanent", "fixed-term"],
                       "available_from": "", "available_until": "",
                       "min_contract_months": 0, "max_weekly_hours": 40,
                       "target_salary": 0}
EDITABLE_FIELDS = ["title", "description", "location", "arrangement",
                   "contract_type", "deadline", "pay_min", "pay_max",
                   "pay_unit"]


# ---------------------------------------------------------------------
# Small helpers used by every section
# ---------------------------------------------------------------------

def records(name):
    """Return one list from the data, making it if it is not there."""
    if name not in data:
        data[name] = []
    return data[name]


def now():
    """The date and time the app is using, as YYYY-MM-DD HH:MM.

    The data file can fix this (main menu option 5) so that the sample
    vacancies look the same whenever the program is run.
    """
    if data.get("app_time", "") != "":
        return data["app_time"]
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def today():
    """The date the app is using, as YYYY-MM-DD."""
    return now()[:10]


def save():
    """Write everything to the data file."""
    if not save_data(data):
        print("Warning: the data file could not be written.")


def ask(prompt):
    """Ask a question and return the answer without spaces at the ends."""
    return input(prompt).strip()


def ask_default(prompt, current):
    """Ask for text. Enter keeps the current value and - clears it."""
    answer = ask(prompt + " [" + str(current) + "]: ")
    if answer == "":
        return current
    if answer == "-":
        return ""
    return answer


def ask_number(prompt, current):
    """Ask for a number. Enter (or something else) keeps the current one."""
    answer = ask(prompt + " [" + str(current) + "]: ")
    if answer == "":
        return current
    try:
        if "." in answer:
            return float(answer)
        return int(answer)
    except ValueError:
        print("That is not a number, so " + str(current) + " was kept.")
        return current


def ask_date(prompt, current):
    """Ask for a date. Enter keeps the current one and - clears it.
    Anything that is not a date like 2027-01-31 is not accepted."""
    answer = ask_default(prompt, current)
    if answer != "" and to_date(answer) is None:
        print("That is not a date like 2027-01-31, so it was not changed.")
        return current
    return answer


def ask_pay(prompt, current):
    """Ask for a pay figure. One below 0 is not accepted."""
    amount = ask_number(prompt, current)
    if amount < 0:
        print("Pay cannot be less than 0, so " + str(current)
              + " was kept.")
        return current
    return amount


def ask_yes(prompt):
    """Ask a yes or no question. Only y counts as yes."""
    return ask(prompt + " (y/n): ").lower() == "y"


def ask_choice(prompt, options):
    """Keep asking until one of the options is typed."""
    answer = ask(prompt + " (" + ", ".join(options) + "): ").lower()
    while answer not in options:
        answer = ask("Please type one of " + ", ".join(options) + ": ")
        answer = answer.lower()
    return answer


def ask_list(prompt, current):
    """Ask for values separated by commas. Enter keeps the current list
    and - gives an empty list."""
    answer = ask(prompt + " [" + ", ".join(current) + "]: ")
    if answer == "":
        return current
    if answer == "-":
        return []
    items = []
    for item in answer.split(","):
        if item.strip() != "":
            items.append(item.strip())
    return items


def print_list(title, items):
    """Print a heading and then each item on its own line."""
    print(title + ":")
    if len(items) == 0:
        print("  (none)")
    for item in items:
        print("  " + str(item))


def signed_in_as(role):
    """True if a user with this role is signed in. If not, say so."""
    if session["email"] == "":
        print("Please sign in first (Accounts menu, option 2).")
        return False
    if session["role"] != role:
        print("This part of the menu is for a " + role + " account.")
        return False
    return True


def my_account():
    """The account of the user who is signed in."""
    return find_account(records("accounts"), session["email"])


def my_profile():
    """The profile of the job seeker who is signed in."""
    return find_by_id(records("profiles"), my_account()["id"])


def my_organisation():
    """The organisation of the recruiter who is signed in."""
    return find_by_id(records("organisations"),
                      my_account().get("organisation_id", ""))


def my_applications():
    """The applications made by the job seeker who is signed in."""
    found = []
    for application in records("applications"):
        if application["user_id"] == my_account()["id"]:
            found.append(application)
    return found


def applied_ids():
    """Ids of the vacancies the job seeker has an active application for."""
    ids = []
    for application in my_applications():
        if application["status"] not in ["draft", "withdrawn"]:
            ids.append(application["vacancy_id"])
    return ids


def my_shortlist():
    """The shortlist entries of the job seeker who is signed in."""
    user_id = my_account()["id"]
    record = find_by_id(records("shortlists"), user_id)
    if record is None:
        record = {"id": user_id, "entries": []}
        records("shortlists").append(record)
    return record["entries"]


def is_advertised(vacancy):
    """True once a vacancy is published and its advert has opened.

    The search menu does not show a job seeker a vacancy before then,
    the same as the list of open vacancies (US10).
    """
    return (vacancy["status"] != "draft"
            and vacancy["publish_date"] <= today())


def has_passed(deadline):
    """True if the deadline is a date and it was before today."""
    return to_date(deadline) is not None and deadline < today()


def choose_vacancy():
    """Ask for a vacancy id. Returns {} if there is no such vacancy."""
    vacancy = find_by_id(records("vacancies"), ask("Vacancy id: ").upper())
    if vacancy is None:
        return {}
    return vacancy


def choose_application(choices):
    """Ask for an application id. Returns {} if it is not in choices."""
    application = find_by_id(choices, ask("Application id: ").upper())
    if application is None:
        return {}
    return application


def vacancy_of(application):
    """The vacancy an application is for ({} if it has been removed)."""
    vacancy = find_by_id(records("vacancies"), application["vacancy_id"])
    if vacancy is None:
        return {}
    return vacancy


def open_vacancies():
    """The vacancies a job seeker can see today (uses US10)."""
    groups = search.group_open_vacancies(records("vacancies"), [], today())
    found = []
    for name in groups:
        for item in groups[name]:
            found.append(find_by_id(records("vacancies"), item["id"]))
    return found


def known_locations():
    """Every location that appears on a vacancy."""
    locations = []
    for vacancy in records("vacancies"):
        if vacancy["location"] not in locations + [""]:
            locations.append(vacancy["location"])
    return locations


def pay_text(vacancy):
    """Describe a vacancy's pay in a few words."""
    if vacancy.get("pay_min", 0) == 0 and vacancy.get("pay_max", 0) == 0:
        return "pay not shown"
    return ("£" + str(vacancy.get("pay_min", 0)) + " to £"
            + str(vacancy.get("pay_max", 0)) + " per "
            + vacancy.get("pay_unit", "?"))


def closes_text(deadline):
    """Say when a vacancy closes."""
    if deadline == "":
        return "no closing date"
    return "closes " + deadline


def print_vacancy_line(vacancy):
    """Print one line about a vacancy."""
    print("  " + vacancy["id"] + "  " + vacancy["title"] + ", "
          + vacancy["organisation"] + ", " + vacancy["location"] + ", "
          + pay_text(vacancy) + ", " + closes_text(vacancy["deadline"]))


def remember_results(found):
    """Keep the last search results so that they can be ranked (US17)."""
    results.clear()
    results.extend(found)


def set_app_time():
    """Main menu option 5: fix the date and time the app uses."""
    print("The app is using " + now())
    answer = ask("New date and time as YYYY-MM-DD HH:MM "
                 "(Enter to use the computer's clock): ")
    if answer == "":
        data["app_time"] = ""
        print("Now using the computer's clock.")
        return
    try:
        moment = datetime.strptime(answer, "%Y-%m-%d %H:%M")
    except ValueError:
        print("That is not a date and time, so nothing was changed.")
        return
    # stored with the zeros in, so 2026-12-2 9:00 becomes 2026-12-02 09:00
    data["app_time"] = str(moment)[:16]
    print("The app is now using " + data["app_time"])


# ---------------------------------------------------------------------
# Section 1: accounts and profiles (US01 to US09)
# ---------------------------------------------------------------------

def register_seeker():
    """US01"""
    name = ask("Name: ")
    email = ask("Email: ")
    password = ask("Password: ")
    confirm = ask("Password again: ")
    message = accounts.register_job_seeker(name, email, password, confirm,
                                           records("accounts"),
                                           accounts.COMMON_PASSWORDS)
    print(message)
    if message.startswith("Account created"):
        account = find_account(records("accounts"), email)
        records("profiles").append(accounts.new_profile(account))


def sign_in():
    """US02"""
    email = ask("Email: ")
    password = ask("Password: ")
    print(accounts.sign_in(email, password, records("accounts"), session,
                           now()))


def reset_password():
    """US03"""
    email = ask("Email: ")
    code = accounts.issue_reset_code(email, records("accounts"),
                                     records("reset_codes"), now())
    if code == "":
        print("There is no account with that email.")
        return
    print("Test mailbox: the reset code for " + email + " is " + code)
    code = ask("Reset code: ")
    password = ask("New password: ")
    confirm = ask("New password again: ")
    print(accounts.complete_password_reset(email, code, password, confirm,
                                           records("accounts"),
                                           records("reset_codes"), now()))


def sign_out():
    """US04"""
    action = ""
    saved_record = {}
    if session["email"] != "" and session["pending"]:
        print("You have unsaved changes: "
              + str(session["pending"]["changes"]))
        action = ask("Type save, discard or cancel: ").lower()
        saved_record = my_profile()
    print(accounts.resolve_sign_out(session, action, saved_record))
    if session["email"] == "":
        # the next person to sign in should not get these results or
        # be asked for a code that was sent for someone else
        results.clear()
        pending_code.clear()


def show_profile():
    """Print the signed-in job seeker's profile."""
    profile = my_profile()
    print("\n" + profile["name"] + " (" + profile["email"] + ")")
    print("Phone: " + profile["phone"] + "   Postcode: "
          + profile["postcode"])
    print("Headline: " + profile["headline"])
    jobs = []
    for job in profile["jobs"]:
        jobs.append(job["id"] + "  " + job["title"] + " at "
                    + job["employer"] + ", " + job["start_date"] + " to "
                    + (job["end_date"] or "now"))
    print_list("Jobs", jobs)
    qualifications = []
    for item in profile["qualifications"]:
        qualifications.append(item["id"] + "  " + item["title"] + " ("
                              + item["type"] + ", " + item["status"]
                              + ") awarded: "
                              + (item["award_date"] or "-") + " expires: "
                              + (item["expiry_date"] or "-"))
    print_list("Qualifications", qualifications)
    skills = []
    for skill in profile["skills"]:
        skills.append(skill["id"] + "  " + skill["name"] + " level "
                      + str(skill["level"]) + ", evidence: "
                      + str(len(skill["evidence"])) + " record(s)")
    print_list("Skills", skills)
    print("CV: " + profile["cv"].get("label", "none"))


def edit_headline():
    """Change the headline. It can be left unsaved to show US04."""
    profile = my_profile()
    # Start from a headline that was typed earlier but not saved yet.
    unsaved = session["pending"].get("changes", {})
    headline = ask_default("Headline",
                           unsaved.get("headline", profile["headline"]))
    if ask_yes("Save it now?"):
        profile["headline"] = headline
        profile["revision"] = profile["revision"] + 1
        session["pending"] = {}
        print("Headline saved.")
    else:
        session["pending"] = {"collection": "profiles",
                              "changes": {"headline": headline},
                              "revision": profile["revision"]}
        print("Not saved yet. You will be asked about it when you sign out.")


def update_contact():
    """US05"""
    profile = my_profile()
    account = my_account()
    started = profile["revision"]
    phone = ask_default("Phone", profile["phone"])
    postcode = ask_default("Postcode", profile["postcode"])
    email = ask_default("Sign-in email", profile["email"])
    code = ""
    if pending_code.get("email", "") == email.lower():
        code = ask("Confirmation code sent to " + email + ": ")
    message = accounts.update_contact_details(
        profile, phone, postcode, email, code, started, records("accounts"),
        pending_code, now())
    if message.startswith("A confirmation code"):
        print(message)
        print("Test mailbox: the code is " + pending_code["code"])
        code = ask("Confirmation code: ")
        message = accounts.update_contact_details(
            profile, phone, postcode, email, code, started,
            records("accounts"), pending_code, now())
    print(message)
    if message.startswith("Contact details and sign-in email"):
        # keep the session and this user's applications on the new email
        session["email"] = account["email"]
        for application in my_applications():
            application["email"] = account["email"]


def save_job():
    """US06"""
    profile = my_profile()
    job_id = ask("Job id to change (Enter for a new job): ").upper()
    old = find_by_id(profile["jobs"], job_id)
    if old is None:
        old = {"employer": "", "title": "", "start_date": "",
               "end_date": ""}
    job = {"id": job_id,
           "employer": ask_default("Employer", old["employer"]),
           "title": ask_default("Job title", old["title"]),
           "start_date": ask_default("Start date (YYYY-MM-DD)",
                                     old["start_date"]),
           "current": ask_yes("Is this your current job?"),
           "end_date": ask_default("End date (YYYY-MM-DD, blank if "
                                   "current)", old["end_date"])}
    print(accounts.save_employment_record(profile, job, today()))


def save_qualification():
    """US07"""
    profile = my_profile()
    item_id = ask("Qualification id to change (Enter for a new one): ")
    old = find_by_id(profile["qualifications"], item_id.upper())
    if old is None:
        old = {"title": "", "start_date": "", "award_date": "",
               "result": "", "expiry_date": ""}
    qualification = {
        "id": item_id.upper(),
        "title": ask_default("Title", old["title"]),
        "type": ask_choice("Type", QUALIFICATION_TYPES),
        "start_date": ask_default("Start date (YYYY-MM-DD)",
                                  old["start_date"]),
        "status": ask_choice("Status", ["completed", "ongoing"]),
        "award_date": ask_default("Award date (blank if ongoing)",
                                  old["award_date"]),
        "result": ask_default("Result (blank if ongoing)", old["result"]),
        "expiry_date": ask_date("Expiry date (blank if it does not "
                                "expire)", old["expiry_date"])}
    print(accounts.save_qualification(profile, qualification, today()))


def accounts_menu():
    """Section 1: Job Seeker Accounts and Profiles (US01 to US09)"""
    print("\n--- Accounts and profiles ---")
    print("1. Register as a job seeker")
    print("2. Sign in")
    print("3. Reset a forgotten password")
    print("4. Sign out")
    print("5. View my profile")
    print("6. Change my headline")
    print("7. Update my contact details")
    print("8. Add or change a job")
    print("9. Add or change a qualification")
    choice = ask("Choose an option (Enter to go back): ")
    if choice == "1":
        register_seeker()
    elif choice == "2":
        sign_in()
    elif choice == "3":
        reset_password()
    elif choice == "4":
        sign_out()
    elif choice not in ["5", "6", "7", "8", "9"]:
        return
    elif not signed_in_as("seeker"):
        return
    elif choice == "5":
        show_profile()
    elif choice == "6":
        edit_headline()
    elif choice == "7":
        update_contact()
    elif choice == "8":
        save_job()
    elif choice == "9":
        save_qualification()


# ---------------------------------------------------------------------
# Section 2: search and discovery (US10 to US18)
# ---------------------------------------------------------------------

def show_open_vacancies():
    """US10. List open jobs by urgency and show whether you applied."""
    groups = search.group_open_vacancies(records("vacancies"),
                                         applied_ids(), today())
    for name in groups:
        print("\n" + name.upper())
        if len(groups[name]) == 0:
            print("  (none)")
        for item in groups[name]:
            print("  " + item["id"] + "  " + item["title"] + ", "
                  + closes_text(item["deadline"]) + "  [" + item["status"]
                  + "]")


def show_vacancy():
    """Print the full details of one vacancy."""
    vacancy = choose_vacancy()
    if not vacancy or not is_advertised(vacancy):
        print(NO_VACANCY)
        return
    print("\n" + vacancy["title"] + " at " + vacancy["organisation"]
          + " (" + vacancy["status"] + ")")
    print(vacancy["description"])
    print("Where: " + vacancy["arrangement"] + ", offices: "
          + ", ".join(vacancy["sites"]) + ", days on site: "
          + str(vacancy["onsite_days"]) + " "
          + ", ".join(vacancy["required_weekdays"]))
    print("Contract: " + vacancy["contract_type"] + ", start: "
          + (vacancy["start_date"] or "not set") + ", end: "
          + (vacancy["end_date"] or "none") + ", "
          + str(vacancy["weekly_hours"]) + " hours a week")
    print("Pay: " + pay_text(vacancy))
    skills = []
    for skill in vacancy["essential_skills"]:
        skills.append(skill["name"] + " (level " + str(skill["level"]) + ")")
    print_list("Essential skills", skills)
    print_list("Essential qualifications",
               vacancy["essential_qualifications"])
    print("Experience needed: " + str(vacancy["min_experience_months"])
          + " months")
    print("Advertised: " + vacancy["publish_date"] + "   Closes: "
          + (vacancy["deadline"] or "no closing date"))
    print_list("Recent changes", vacancy.get("highlights", []))


def keyword_search():
    """US11. Find open jobs that match the search words."""
    query = ask('Search, for example python "data analyst" -senior: ')
    # Check the query even if there are no open vacancies.
    result = search.match_vacancy_keywords(query, {})
    if result.startswith("Error"):
        print(result)
        # Clear the old results if the query is invalid.
        remember_results([])
        return
    found = []
    for vacancy in open_vacancies():
        if search.match_vacancy_keywords(query, vacancy) == "Match":
            found.append(vacancy)
            print_vacancy_line(vacancy)
    if len(found) == 1:
        print("1 vacancy found.")
    else:
        print(str(len(found)) + " vacancies found.")
    remember_results(found)


def profile_fit():
    """US12. Check one job against the signed-in user's profile."""
    vacancy = choose_vacancy()
    if not vacancy or not is_advertised(vacancy):
        print(NO_VACANCY)
        return
    result, met, not_met, incomplete = search.assess_profile_fit(
        vacancy, my_profile(), today())
    print("Result: " + result)
    print_list("Met", met)
    print_list("Not met", not_met)
    print_list("Evidence incomplete", incomplete)


def filter_vacancies():
    """US13. Filter jobs by place, work arrangement, contract and pay."""
    print("Press Enter to leave a filter out.")
    print("Locations: " + ", ".join(known_locations()))
    location = ask("Location: ")
    arrangement = ask("Work arrangement (" + ", ".join(ARRANGEMENTS)
                      + "): ").lower()
    contract_type = ask("Contract type (" + ", ".join(CONTRACT_TYPES)
                        + "): ").lower()
    minimum_salary = ask_number("Minimum salary per year", 0)
    message, matches = search.apply_vacancy_filters(
        open_vacancies(), known_locations(), location, arrangement,
        contract_type, minimum_salary)
    print(message)
    for vacancy in matches:
        print_vacancy_line(vacancy)
    remember_results(matches)


def ask_contract_types(current):
    """Use lower case to match the contract types in the adverts."""
    wanted = []
    for item in ask_list("Contract types you want", current):
        wanted.append(item.lower())
    return wanted


def availability_error(preferences):
    """Check the answers before saving any of them."""
    for day in preferences["weekdays"]:
        if day not in ["Monday", "Tuesday", "Wednesday", "Thursday",
                       "Friday", "Saturday", "Sunday"]:
            return "Unknown day: " + day + "."
    for contract_type in preferences["contract_types"]:
        if contract_type not in CONTRACT_TYPES:
            return "Unknown contract type: " + contract_type + "."
    until = preferences["available_until"]
    if until != "" and until < preferences["available_from"]:
        return "The end date is before the start."
    if (preferences["onsite_days"] < 0
            or preferences["min_contract_months"] < 0
            or preferences["max_weekly_hours"] < 0
            or preferences["target_salary"] < 0):
        return "Days, months, hours and pay cannot be negative."
    if preferences["onsite_days"] % 1 != 0:
        return "Use a whole number of days."
    if preferences["min_contract_months"] % 1 != 0:
        return "Use a whole number of months."
    return ""


def set_preferences():
    """Save the job seeker's availability and preferences."""
    profile = my_profile()
    old = profile["preferences"]
    if not old:
        old = DEFAULT_PREFERENCES
    # Pressing Enter keeps the previous answer.
    remote = "n"
    if old["remote_only"]:
        remote = "y"
    preferences = {
        "remote_only": ask_default("Do you only want remote work? y or n",
                                   remote).lower() == "y",
        "region": ask_default("Region you live in", old["region"]),
        "locations": ask_list("Places you can travel to", old["locations"]),
        "onsite_days": ask_number("Most days a week you can be on site",
                                  old["onsite_days"]),
        "weekdays": ask_list("Weekdays you can be on site",
                             old["weekdays"]),
        "contract_types": ask_contract_types(old["contract_types"]),
        "available_from": ask_date("Available from (YYYY-MM-DD)",
                                   old["available_from"]),
        "available_until": ask_date("Available until (Enter to keep, "
                                    "- for no end)", old["available_until"]),
        "min_contract_months": ask_number("Shortest contract in months",
                                          old["min_contract_months"]),
        "max_weekly_hours": ask_number("Most hours a week",
                                       old["max_weekly_hours"]),
        "target_salary": ask_number("Lowest salary per year you want",
                                    old["target_salary"])}
    preferences["weekdays"] = search.available_weekdays(
        preferences["weekdays"])
    error = availability_error(preferences)
    if error:
        print(error + " Availability not saved.")
        return
    days = len(preferences["weekdays"])
    if preferences["onsite_days"] > days:
        preferences["onsite_days"] = days
        print("Maximum days on site set to " + str(days)
              + " to match the different days you listed.")
    profile["preferences"] = preferences
    print("Availability saved.")


def compare_with_availability(story):
    """Check the chosen vacancy against the saved preferences."""
    preferences = my_profile()["preferences"]
    if not preferences:
        print("Record your availability first (option 10).")
        return
    error = availability_error(preferences)
    if error:
        print(error + " Check your availability in option 10.")
        return
    vacancy = choose_vacancy()
    if not vacancy or not is_advertised(vacancy):
        print(NO_VACANCY)
    elif story == "US14":
        print(search.assess_work_arrangement(vacancy, preferences))
    elif story == "US15":
        print(search.assess_contract_fit(vacancy, preferences))


def search_menu():
    """Section 2: Job Search and Discovery (US10 to US18)"""
    if not signed_in_as("seeker"):
        return
    print("\n--- Search and discovery ---")
    print("1. Open vacancies grouped by urgency")
    print("2. Search by keywords")
    print("3. Check a vacancy against my profile")
    print("4. Filter vacancies")
    print("5. Check a vacancy's work arrangement")
    print("6. Check a vacancy's contract")
    print("10. Record my availability")
    print("11. View a vacancy")
    choice = ask("Choose an option (Enter to go back): ")
    if choice == "1":
        show_open_vacancies()
    elif choice == "2":
        keyword_search()
    elif choice == "3":
        profile_fit()
    elif choice == "4":
        filter_vacancies()
    elif choice == "5":
        compare_with_availability("US14")
    elif choice == "6":
        compare_with_availability("US15")
    elif choice == "10":
        set_preferences()
    elif choice == "11":
        show_vacancy()


# ---------------------------------------------------------------------
# Section 3: shortlisting and applying (US19 to US27)
# ---------------------------------------------------------------------
def find_entry(shortlist, vacancy_id):
    """Return the shortlist entry for a vacancy, or None."""
    for entry in shortlist:
        if entry["vacancy_id"] == vacancy_id:
            return entry
    return None


def show_shortlist():
    """Print the job seeker's shortlist."""
    lines = []
    for entry in my_shortlist():
        line = (entry["vacancy_id"] + "  " + entry["saved"]["title"]
                + ", priority " + str(entry["priority"]))
        if entry["archived"]:
            line = line + ", archived"
        if entry["applied"]:
            line = line + ", applied"
        lines.append(line + "  " + entry["notes"])
    print_list("My shortlist", lines)


def change_shortlist():
    """US19"""
    shortlist = my_shortlist()
    show_shortlist()
    action = ask("add, prioritise, annotate, archive or restore: ").lower()
    vacancy_id = ask("Vacancy id: ").upper()
    vacancy = find_by_id(records("vacancies"), vacancy_id)

    if action == "add" and vacancy is not None and not is_advertised(vacancy):
        print(NO_VACANCY)
        return

    if (action == "add" and vacancy is not None
            and has_passed(vacancy.get("deadline", ""))):
        print("The deadline for that vacancy has passed.")
        return

    priority = 3
    notes = ""
    entry = find_entry(shortlist, vacancy_id)

    if entry is not None:
        priority = entry["priority"]
        notes = entry["notes"]

    if action in ["add", "prioritise"]:
        priority = ask_number("Priority from 1 (highest) to 5", priority)

    if action in ["add", "annotate"]:
        notes = ask_default("Notes", notes)

    print(applications.update_shortlist(
        shortlist, action, vacancy_id,
        priority, notes, records("vacancies"),
        applied_ids()
    ))


def compare_shortlist():
    """US20"""
    show_shortlist()
    selected = ask_list("Vacancy ids to compare (2 to 4)", [])
    ids = []
    for vacancy_id in selected:
        ids.append(vacancy_id.upper())
    include_archived = ask_yes("Include archived entries?")
    message, rows = applications.compare_shortlisted_vacancies(
        ids, my_shortlist(), records("vacancies"), include_archived)
    print(message)
    for row in rows:
        status = row["status"]
        if status == "open" and has_passed(row["deadline"]):
            # US20 is not given today's date, so this is checked here
            status = "deadline passed"
        print("  " + row["id"] + "  " + row["title"] + " (" + status + ")")
        print("      pay: " + row["pay"] + ", work: " + row["arrangement"]
              + ", requirements: " + row["requirements"] + ", deadline: "
              + row["deadline"])


def show_applications():
    """Print the job seeker's applications."""
    lines = []
    for application in my_applications():
        lines.append(application["id"] + "  " + application["vacancy_title"]
                     + " (" + application["vacancy_id"] + "), "
                     + application["status"] + ", follow-up: "
                     + (application["follow_up"] or "none"))
    print_list("My applications", lines)


def start_application():
    """US21"""
    print(applications.start_application(my_account(), choose_vacancy(),
                                         my_profile(),
                                         records("applications"), today()))

def write_cover_letter():
    """US22: Allow a job seeker to write a personalised cover letter."""
    application = choose_application(my_applications())

    if not application:
        print(NO_APPLICATION)
        return

    templates = applications.COVER_LETTER_TEMPLATES
    template_name = ask("Template (" + ", ".join(templates) + "): ")

    # Use saved details and ask for any additional information
    values = {
        "name": my_profile()["name"],
        "job_title": application["vacancy_title"],
        "company": vacancy_of(application).get("organisation", ""),
        "skill": ask("Your strongest skill for this job (optional): "),
        "referee": ask("Who suggested you apply (optional): ")
    }

    # Ask before replacing an existing cover letter
    confirm = True

    if application["cover_letter"] != "":
        confirm = ask_yes("Replace the cover letter you already have?")

    print(applications.render_cover_letter(
        application, template_name, templates, values, confirm
    ))

    print(application["cover_letter"])


def refresh_draft():
    """US23: Ask which parts of the application to refresh."""
    draft = choose_application(my_applications())
    if not draft:
        print(NO_APPLICATION)
        return
    if draft["status"] != "draft":
        print("Only draft applications can be refreshed.")
        return

    profile = my_profile()
    if not profile:
        print("Error: your profile could not be found")
        return

    started_revision = draft["revision"]
    choices = {}
    for item in applications.changed_draft_fields(draft, profile):
        prompt = "Your " + item + " has changed. Update it or keep the draft version?"
        choices[item] = ask_choice(prompt, ["update", "keep"])

    # Another session may have saved the draft while we were answering.
    saved = load_data()
    if not saved:
        print("Error: the saved draft could not be checked")
        return
    data.update(saved)
    current = find_by_id(my_applications(), draft["id"])
    if not current:
        print(NO_APPLICATION)
        return

    print(applications.refresh_application_draft(
        current, started_revision, my_profile(), vacancy_of(current), choices, today()
    ))


def preview_application(draft):
    """US24: Show the application and flag anything that needs fixing."""
    vacancy = vacancy_of(draft) if draft else {}
    cv_details = {}
    if draft and draft.get("status") == "draft":
        cv_details = applications.preview_cv_details(draft.get("cv"))

    preview, blocking, warnings = applications.prepare_application_preview(
        draft, my_profile(), vacancy, cv_details, today()
    )
    if preview:
        print("\n" + preview)
    print_list("Must be fixed before you can submit", blocking)
    print_list("Warnings", warnings)
    return blocking


def applications_menu():
    """Section 3: Shortlisting and Applying (US19 to US27)"""
    if not signed_in_as("seeker"):
        return

    print("\n--- Shortlisting and applying ---")
    print("1. View my shortlist")
    print("2. Change my shortlist")
    print("3. Compare shortlisted vacancies")
    print("4. View my applications")
    print("5. Start or reopen an application")
    print("6. Write a cover letter from a template")
    print("7. Refresh a draft with newer details")
    print("8. Preview an application")

    choice = ask("Choose an option (Enter to go back): ")

    if choice == "1":
        show_shortlist()
    elif choice == "2":
        change_shortlist()
    elif choice == "3":
        compare_shortlist()
    elif choice == "4":
        show_applications()
    elif choice == "5":
        start_application()
    elif choice == "6":
        write_cover_letter()
    elif choice == "7":
        refresh_draft()
    elif choice == "8":
        preview_application(choose_application(my_applications()))


# ---------------------------------------------------------------------
# Section 4: employers and vacancy management (US28 to US36)
# ---------------------------------------------------------------------
def register_recruiter():
    """US28"""
    name = ask("Name: ")
    email = ask("Work email: ")
    password = ask("Password: ")
    code = ask("Invitation code (Enter to register a new organisation): ")
    organisation_name = ""
    if code == "":
        organisation_name = ask("Organisation name: ")
    print(vacancies.register_recruiter(name, email, password,
                                       organisation_name, code,
                                       records("accounts"),
                                       records("organisations"), today()))


def invite_colleague():
    """Make an invitation code so that a colleague can join (US28)."""
    organisation = my_organisation()
    invitation = {"code": (organisation["id"] + "-"
                           + str(random.randint(1000, 9999))),
                  "email": ask("Colleague's work email: ").lower(),
                  "expires": add_days(today(), 7), "used": False}
    organisation["invitations"].append(invitation)
    print("Invitation code " + invitation["code"] + " can be used by "
          + invitation["email"] + " until " + invitation["expires"])


def vacancies_menu():
    """Section 4: Employers and Vacancy Management (US28 to US36)"""
    print("\n--- Employers and vacancies ---")
    print("1. Register as a recruiter")
    print("2. Edit the company profile")
    print("3. Invite a colleague")
    print("4. View my organisation's vacancies")
    print("5. Save a vacancy draft")
    choice = ask("Choose an option (Enter to go back): ")
    if choice == "1":
        register_recruiter()
    elif choice not in ["2", "3", "4", "5"]:
        return
    elif not signed_in_as("recruiter"):
        return
    elif choice == "2":
        edit_company_profile()
    elif choice == "3":
        invite_colleague()
    elif choice == "4":
        show_my_vacancies()
    elif choice == "5":
        save_draft()


def my_vacancies():
    """The vacancies of the signed-in recruiter's organisation."""
    found = []
    for vacancy in records("vacancies"):
        if vacancy["organisation_id"] == my_account()["organisation_id"]:
            found.append(vacancy)
    return found

def edit_company_profile():
    """US29"""
    organisation = my_organisation()
    started = organisation["revision"]
    print("Public: " + str(organisation["public"]))
    changes = {"name": ask_default("Name", organisation["name"]),
               "website": ask_default("Website", organisation["website"]),
               "description": ask_default("Description",
                                          organisation["description"]),
               "locations": ask_list("Locations",
                                     organisation["locations"]),
               "primary_site": ask_default("Primary site",
                                           organisation["primary_site"])}
    publish = ask_yes("Publish the profile to job seekers?")
    message = vacancies.save_company_profile(
        organisation, changes, started, my_account(),
        records("organisations"), publish)
    print(message)
    if message.startswith("Company profile saved") and publish:
        # the adverts show the organisation's name, so keep them in step
        # once the new details are public
        for vacancy in my_vacancies():
            vacancy["organisation"] = organisation["name"]


def applications_for(vacancy, statuses):
    #Counts the current applications to a vacancy with the specified status
    count = 0
    for application in records("applications"):
        if (application["vacancy_id"] == vacancy.get("id")
                and application["status"] in statuses):
            count = count + 1
    return count

def show_my_vacancies():
    #Shows the organisations current vacancies
    lines = []
    active = ["submitted", "under review", "shortlisted", "interview",
              "offered", "unsuccessful"]
    for vacancy in my_vacancies():
        lines.append(vacancy["id"] + "  " + vacancy["title"] + ", "
                     + vacancy["status"] + ", opens "
                     + vacancy["publish_date"] + ", "
                     + closes_text(vacancy["deadline"])
                     + ", applications: "
                     + str(applications_for(vacancy, active)))
    print_list("Vacancies for " + my_organisation()["name"], lines)

def ask_skills(current):
    #Looks for essential skills typed as "name:level"
    shown = []
    for skill in current:
        shown.append(skill["name"] + ":" + str(skill["level"]))
    skills = []
    for item in ask_list("Essential skills as name:level", shown):
        parts = item.split(":")
        level = 1
        if len(parts) == 2 and parts[1].strip().isdigit():
            level = int(parts[1])
        skills.append({"name": parts[0].strip(), "level": level})
    return skills

def save_draft():
    #Main function for US30
    vacancy_id = ask("Draft id to change (Enter for a new vacancy): ")
    old = find_by_id(records("vacancies"), vacancy_id.upper())
    if old is None:
        old = {"title": "", "description": "", "arrangement": "",
               "sites": [], "remote_regions": [], "onsite_days": 0,
               "required_weekdays": [], "contract_type": "",
               "start_date": "", "end_date": "", "weekly_hours": 0,
               "paid_weeks": 52, "pay_min": 0, "pay_max": 0,
               "pay_unit": "", "essential_skills": [],
               "essential_qualifications": [], "min_experience_months": 0,
               "publish_date": "", "deadline": ""}
    print("Only the title is needed. Press Enter to skip anything else.")
    draft = {
        "id": vacancy_id.upper(),
        "organisation": my_organisation()["name"],
        "title": ask_default("Title", old["title"]),
        "description": ask_default("Description", old["description"]),
        "arrangement": ask_default("Work arrangement ("
                                   + ", ".join(ARRANGEMENTS) + ")",
                                   old["arrangement"]).lower(),
        "sites": ask_list("Offices, main one first", old["sites"]),
        "remote_regions": ask_list("Regions remote staff must live in",
                                   old["remote_regions"]),
        "onsite_days": ask_number("Days a week on site",
                                  old["onsite_days"]),
        "required_weekdays": ask_list("Weekdays that must be on site",
                                      old["required_weekdays"]),
        "contract_type": ask_default("Contract type ("
                                     + ", ".join(CONTRACT_TYPES) + ")",
                                     old["contract_type"]),
        "start_date": ask_date("Job starts (YYYY-MM-DD)",
                               old["start_date"]),
        "end_date": ask_date("Job ends (blank if permanent)",
                             old["end_date"]),
        "weekly_hours": ask_number("Hours a week", old["weekly_hours"]),
        "paid_weeks": ask_number("Paid weeks a year", old["paid_weeks"]),
        "pay_min": ask_pay("Lowest pay", old["pay_min"]),
        "pay_max": ask_pay("Highest pay", old["pay_max"]),
        "pay_unit": ask_default("Pay is per (hour, month or year)",
                                old["pay_unit"]),
        "essential_skills": ask_skills(old["essential_skills"]),
        "essential_qualifications": ask_list(
            "Essential qualifications", old["essential_qualifications"]),
        "min_experience_months": ask_number("Months of experience needed",
                                            old["min_experience_months"]),
        "cv_required": ask_yes("Is a CV required?"),
        "cover_letter_required": ask_yes("Is a cover letter required?"),
        "publish_date": ask_date("Advert opens (blank for straight "
                                 "away)", old["publish_date"]),
        "deadline": ask_date("Advert closes (YYYY-MM-DD)",
                             old["deadline"])}
    if draft["arrangement"] not in [""] + ARRANGEMENTS:
        print("'" + draft["arrangement"] + "' is not a work arrangement, "
              "so it was left as it was.")
        draft["arrangement"] = old["arrangement"]
    # the location used for searching is the main office
    draft["location"] = "Remote"
    if len(draft["sites"]) > 0:
        draft["location"] = draft["sites"][0]
    print(vacancies.save_vacancy_draft(my_account(), draft,
                                       records("vacancies")))


def main():
    """Load the saved data, then show the main menu until the user quits."""
    data.update(load_data())
    if not data:
        print("The data file is missing or cannot be read, so the app "
              "is starting empty.")
    while True:
        print("\n=== Job Finder ===")
        print("Date: " + now() + "   Signed in: "
              + (session["email"] or "nobody"))
        print("1. Accounts and profiles   (Section 1)")
        print("2. Search and discovery    (Section 2)")
        print("3. Shortlisting and applying (Section 3)")
        print("4. Employers and vacancies (Section 4)")
        print("5. Change the date the app uses")
        print("0. Quit")
        choice = input("Choose an option: ").strip()

        if choice == "0":
            if session["pending"]:
                # unsaved changes are asked about before leaving (US04)
                sign_out()
                if session["pending"]:
                    continue
            save()
            print("Goodbye.")
            break
        elif choice == "1":
            accounts_menu()
        elif choice == "2":
            search_menu()
        elif choice == "3":
            applications_menu()
        elif choice == "4":
            vacancies_menu()
        elif choice == "5":
            set_app_time()
        else:
            print("Invalid option, please try again.")
        save()


if __name__ == "__main__":
    main()

