"""Section 3: Shortlisting and Applying"""

from jobfinder import FINISHED_STATUSES, to_date


def _details(entry, vacancies):
    """Return the live vacancy, or the saved copy if it was removed."""
    vacancy = find_by_id(vacancies, entry["vacancy_id"])
    if vacancy is None:
        return entry["saved"]
    return vacancy


def compare_shortlisted_vacancies(selected_ids: list, shortlist: list,
                                  vacancies: list,
                                  include_archived: bool) -> tuple:
    """US20: As a job seeker, I want to compare selected shortlisted
    vacancies by pay, work arrangement and requirements so that I can
    choose where to apply.

    Returns (message, rows) with one row (a dictionary) per vacancy.
    """
    # 1.
    if len(selected_ids) < 2:
        return ("Error: choose at least two vacancies to compare", [])
    # 2.
    if len(selected_ids) > 4:
        return ("Error: no more than four vacancies can be compared", [])
    rows = []
    seen = []
    for vacancy_id in selected_ids:
        # 3.
        if vacancy_id in seen:
            return ("Error: " + vacancy_id + " was chosen twice", [])
        seen.append(vacancy_id)
        entry = _find_entry(shortlist, vacancy_id)
        # 4.
        if entry is None:
            return ("Error: " + vacancy_id + " is not on your shortlist",
                    [])
        # 5.
        if entry["archived"] and not include_archived:
            return ("Error: " + vacancy_id + " is archived. Choose to "
                    "include archived entries to compare it", [])
        details = _details(entry, vacancies)
        row = {"id": vacancy_id, "title": details.get("title", ""),
               "arrangement": details.get("arrangement", ""),
               "status": "open"}
        # 6.
        if find_by_id(vacancies, vacancy_id) is None:
            row["status"] = "REMOVED"
        elif details.get("status") == "closed":
            row["status"] = "CLOSED"
        pay = yearly_pay_range(details)
        # 7.
        if pay is None:
            row["pay"] = "cannot be compared"
        else:
            row["pay"] = f"£{pay[0]:,.0f} to £{pay[1]:,.0f} a year"
        requirements = (len(details.get("essential_skills", []))
                        + len(details.get("essential_qualifications", [])))
        # 8.
        if requirements == 0:
            row["requirements"] = "none listed"
        else:
            row["requirements"] = str(requirements) + " essential"
        # 9.
        if details.get("deadline", "") == "":
            row["deadline"] = "no deadline given"
        else:
            row["deadline"] = details["deadline"]
        rows.append(row)
    return ("Comparing " + str(len(rows)) + " vacancies", rows)


def _find_application(applications, user_id, vacancy_id):
    """Return this user's latest application for the vacancy, or None."""
    found = None
    for application in applications:
        if (application["user_id"] == user_id
                and application["vacancy_id"] == vacancy_id):
            found = application
    return found


def _missing_profile_fields(profile):
    """Return the names of the contact details the profile lacks."""
    missing = []
    for field in ["name", "phone", "postcode"]:
        if str(profile.get(field, "")).strip() == "":
            missing.append(field)
    return missing


def check_cv_file(cv):
    """Describe a saved CV for the preview: {} if there is not one."""
    if not cv:
        return {}

    path = cv.get("path", "")
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    full_path = os.path.join(project_root, path)

    return {"label": cv.get("label", ""),
            "path": path,
            "readable": os.path.isfile(full_path)}


def start_application(user: dict, vacancy: dict, profile: dict,
                      applications: list, today: str) -> str:
    """US21: As a job seeker, I want to start a draft using my saved
    profile and CV so that I can apply without re-entering my details.
    """
    # 1.
    if not vacancy:
        return "Error: that vacancy does not exist"

    # 2.
    if vacancy["status"] != "published":
        return "Error: that vacancy is not published"

    # 3.
    if vacancy["publish_date"] > today:
        return ("Error: applications do not open until "
                + vacancy["publish_date"])

    # 4.
    if vacancy.get("deadline", "") != "" and vacancy["deadline"] < today:
        return "Error: the deadline for this vacancy has passed"

    existing = _find_application(applications, user["id"], vacancy["id"])

    # 5.
    if existing is not None and existing["status"] == "draft":
        return "Draft " + existing["id"] + " reopened"

    # 6.
    if (existing is not None
            and existing["status"] not in ["withdrawn", "unsuccessful"]):
        return ("Error: you have already applied (application "
                + existing["id"] + ")")

    if not profile:
        return "Error: your profile could not be found"

    draft = {"id": next_id(applications, "A"), "user_id": user["id"],
             "email": user["email"], "name": profile.get("name", ""),
             "phone": profile.get("phone", ""),
             "postcode": profile.get("postcode", ""),
             "vacancy_id": vacancy["id"], "vacancy_title": vacancy["title"],
             "organisation_id": vacancy.get("organisation_id", ""),
             "status": "draft", "cv": dict(profile.get("cv", {})),
             "cover_letter": "", "warnings": [], "revision": 1,
             "profile_revision": profile["revision"],
             "vacancy_revision": vacancy.get("revision", 1),
             "created": today, "submitted": "", "history": [],
             "follow_up": "", "request_id": "", "receipt": "",
             "assessment": {}, "assessment_revision": 0}

    missing = _missing_profile_fields(profile)

    # 7.
    if len(missing) > 0:
        draft["warnings"].append("Missing from your profile: "
                                 + ", ".join(missing))

    # 8.
    if not check_cv_file(draft["cv"]).get("readable", False):
        draft["warnings"].append("No CV is available to attach")

    applications.append(draft)

    # 9.
    if not save_record("applications", draft):
        applications.remove(draft)
        return "Error: the draft could not be saved"

    return ("Draft " + draft["id"] + " started with "
            + str(len(draft["warnings"])) + " warning(s)")


MAX_LETTER_LENGTH = 2000
REQUIRED_FIELDS = ["name", "job_title", "company"]
OPTIONAL_FIELDS = ["skill", "referee"]
# Cover letter templates. A word in {braces} is replaced by a value.
# A line with an optional word is left out if no value is given for it.
COVER_LETTER_TEMPLATES = {
    "standard": ("Dear {company} recruitment team,\n"
                 "I would like to apply for the {job_title} role.\n"
                 "My strongest skill for this job is {skill}.\n"
                 "{referee} suggested that I apply.\n"
                 "I look forward to hearing from you.\n"
                 "Yours faithfully,\n"
                 "{name}"),
    "short": ("Dear {company},\n"
              "Please accept my application for {job_title}.\n"
              "Kind regards,\n"
              "{name}"),
}


def _find_placeholders(template):
    """Return the names inside {braces}, or None if the braces are wrong."""
    names = []
    name = None         # None means we are not inside a placeholder
    for character in template:
        if character == "{":
            if name is not None:
                return None
            name = ""
        elif character == "}":
            if name is None or name == "":
                return None
            if name not in names:
                names.append(name)
            name = None
        elif name is not None:
            name = name + character
    if name is not None:
        return None
    return names


def _drop_lines_with(text, marker):
    """Remove every line of the text that contains the marker."""
    kept = []
    for line in text.split("\n"):
        if marker not in line:
            kept.append(line)
    return "\n".join(kept)


def render_cover_letter(application: dict, template_name: str,
                        templates: dict, values: dict,
                        confirm_replace: bool) -> str:
    """US22: As a job seeker, I want to personalise a cover letter from
    a template so that I can reuse its structure while tailoring it to
    a vacancy.
    """

    # Only draft applications can be edited
    if application["status"] != "draft":
        return "Error: only a draft application can be changed"

    # Check that the selected template exists
    if template_name not in templates:
        return "Error: there is no template called '" + template_name + "'"

    template = templates[template_name]

    if template.strip() == "":
        return "Error: that template is empty"

    # Find the placeholders that need to be filled in
    names = _find_placeholders(template)

    if names is None:
        return "Error: the template has a mistake in its {placeholders}"

    letter = template

    for name in names:
        value = str(values.get(name, "")).strip()

        # Make sure the placeholder is one we support
        if name not in REQUIRED_FIELDS + OPTIONAL_FIELDS:
            return ("Error: the template uses {" + name
                    + "}, which is not supported")

        # Required information cannot be left blank
        if value == "" and name in REQUIRED_FIELDS:
            return "Error: a value is needed for {" + name + "}"

        # Remove the line if optional information was not provided
        if value == "":
            letter = _drop_lines_with(letter, "{" + name + "}")
        else:
            # Replace the placeholder with the user's information
            letter = value.join(letter.split("{" + name + "}"))

    if len(letter) > MAX_LETTER_LENGTH:
        return ("Error: the letter is longer than "
                + str(MAX_LETTER_LENGTH) + " characters")

    # Keep the original letter if the user does not want to replace it
    if application["cover_letter"] != "" and not confirm_replace:
        return "Your existing cover letter was kept"

    application["cover_letter"] = letter
    application["revision"] = application["revision"] + 1

    return "Cover letter written (" + str(len(letter)) + " characters)"


def _is_open(vacancy, today):
    """A vacancy stays open until the end of its deadline date."""
    if vacancy.get("status") != "published":
        return False
    if vacancy.get("publish_date", "") > today:
        return False
    deadline = vacancy.get("deadline", "")
    return not deadline or deadline >= today


def changed_draft_fields(draft, profile):
    """The profile and CV can change independently."""
    changed = []
    if profile["revision"] != draft["profile_revision"]:
        changed.append("profile")
    if profile.get("cv", {}).get("version", 0) != draft.get("cv", {}).get("version", 0):
        changed.append("cv")
    return changed


def refresh_application_draft(draft: dict, started_revision: int,
                              profile: dict, vacancy: dict, choices: dict,
                              today: str) -> str:
    """US23: Refresh a draft while keeping the edits the applicant wants."""
    if not draft:
        return "Error: that draft does not exist"
    if draft["status"] != "draft":
        return "Error: this application has already been submitted"
    if draft["revision"] != started_revision:
        return "Error: the draft was changed after you opened it"
    if not profile:
        return "Error: your profile could not be found"

    # Work on a copy so a failed save leaves the original draft alone.
    updated = draft.copy()
    notes = []
    for item in changed_draft_fields(draft, profile):
        choice = choices.get(item)
        if choice not in ("update", "keep"):
            return "Error: choose update or keep for your " + item
        notes.append(item + ": " + choice)
        if choice == "keep":
            continue

        if item == "profile":
            for field in ("name", "email", "phone", "postcode"):
                updated[field] = profile.get(field, draft.get(field, ""))
            updated["profile_revision"] = profile["revision"]
        else:
            updated["cv"] = dict(profile.get("cv", {}))

    # Keep the applicant's letter even if the employer changes the job title.
    if not vacancy:
        notes.append("the vacancy has been removed, so it cannot be submitted")
    else:
        if vacancy.get("revision", 1) != draft["vacancy_revision"]:
            notes.append("the vacancy has changed, so check its details")
        updated["vacancy_revision"] = vacancy.get("revision", 1)
        updated["vacancy_title"] = vacancy.get("title", draft["vacancy_title"])

    updated["can_submit"] = _is_open(vacancy, today)
    if vacancy.get("deadline") and vacancy["deadline"] < today:
        notes.append("the deadline has passed, so it cannot be submitted")
    elif vacancy and not updated["can_submit"]:
        notes.append("the vacancy is not open for applications")

    updated["revision"] += 1
    if not save_record("applications", updated):
        return "Error: the refreshed draft could not be saved"

    draft.update(updated)
    return ("Draft refreshed. " + "; ".join(notes)).rstrip()


def preview_cv_details(cv):
    """Check that the attached CV can be opened and isn't empty."""
    details = check_cv_file(cv)
    if not details or not details["readable"]:
        return details

    # The app may be launched from outside the project folder.
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, details["path"])
    try:
        # Reading one byte works for both text and binary files.
        with open(path, "rb") as cv_file:
            details["readable"] = bool(cv_file.read(1))
    except OSError:
        details["readable"] = False
    return details


def _preview_text(draft, vacancy, cv_details):
    """Show the contact details saved in the draft, including any edits."""
    title = vacancy.get("title") or draft.get("vacancy_title") or "Unknown vacancy"
    cv_label = "none attached"
    if cv_details:
        cv_label = cv_details.get("label") or "attached CV"

    lines = ["Application for: " + title,
             "Name: " + (draft.get("name") or ""),
             "Email: " + (draft.get("email") or ""),
             "Phone: " + (draft.get("phone") or ""),
             "CV: " + cv_label,
             "Cover letter:",
             draft.get("cover_letter") or "(none)"]
    return "\n".join(lines)


def prepare_application_preview(draft: dict, profile: dict, vacancy: dict,
                                cv_details: dict, today: str) -> tuple:
    """US24: Return the preview, blocking issues and warnings separately."""
    if not draft:
        return "", ["There is no draft to preview"], []
    if draft.get("status", "draft") != "draft":
        return "", ["Only draft applications can be previewed"], []

    blocking = []
    warnings = []
    vacancy = vacancy or {}
    contact_fields = ("name", "email", "phone")
    if any(not (draft.get(field) or "").strip() for field in contact_fields):
        blocking.append("Your name, email and phone number are needed")

    if vacancy and vacancy.get("cv_required", True) and not cv_details:
        blocking.append("This vacancy needs a CV")
    if cv_details and not cv_details.get("readable"):
        blocking.append("Your CV file cannot be opened")

    # An optional letter can be left out without stopping submission.
    if vacancy and not (draft.get("cover_letter") or "").strip():
        if vacancy.get("cover_letter_required", False):
            blocking.append("This vacancy needs a cover letter")
        else:
            warnings.append("No cover letter (it is optional)")

    if profile and profile.get("revision", 0) > draft.get("profile_revision", 0):
        warnings.append("Your profile has changed since the draft was made")
    if vacancy and vacancy.get("revision", 1) != draft.get("vacancy_revision", 1):
        warnings.append("The vacancy has changed since the draft was made")

    if not _is_open(vacancy, today):
        blocking.append("The vacancy is not taking applications")

    return _preview_text(draft, vacancy, cv_details), blocking, warnings


def submit_application(draft: dict, email: str, request: dict,
                       vacancy: dict, blocking_issues: list,
                       today: str) -> str:
    """US25: As a job seeker, I want to submit a valid draft once and
    receive a receipt so that I can confirm my application was
    recorded.

    request holds an id for this attempt, the draft and vacancy
    revisions that were previewed and whether the user confirmed.
    """
    if not draft:
        return "Error: that application does not exist"
    # 1.
    if draft["email"] != email:
        return "Error: this draft belongs to another user"
    # 2. the same request sent twice gets the same receipt back
    if draft["receipt"] != "" and draft["request_id"] == request["id"]:
        return "Already submitted. Your receipt is " + draft["receipt"]
    # 3.
    if draft["status"] != "draft":
        return ("Error: this application is " + draft["status"]
                + " and cannot be submitted")
    # 4.
    if draft["revision"] != request["draft_revision"]:
        return "Error: the draft changed after the preview, preview again"
    # 5.
    if vacancy.get("revision", 1) != request["vacancy_revision"]:
        return "Error: the vacancy changed after the preview, preview again"
    # 6.
    if not _is_open(vacancy, today):
        return "Error: the vacancy is not taking applications"
    # 7.
    if len(blocking_issues) > 0:
        return ("Error: fix this before submitting: "
                + "; ".join(blocking_issues))
    # 8.
    if not request["confirmed"]:
        return "Submission cancelled. Your draft has been kept"
    updated = dict(draft)
    updated["status"] = "submitted"
    updated["submitted"] = today
    updated["request_id"] = request["id"]
    updated["receipt"] = "R-" + draft["id"] + "-" + today.replace("-", "")
    updated["history"] = draft["history"] + [
        {"date": today, "status": "submitted", "note": ""}]
    updated["revision"] = updated["revision"] + 1
    # 9.
    if not save_record("applications", updated):
        return "Error: the application could not be recorded, try again"
    draft.update(updated)
    return "Application submitted. Your receipt is " + updated["receipt"]


def _history_text(application):
    """Return the application's status history, one step per line."""
    lines = []
    for step in application["history"]:
        lines.append(step["date"] + "  " + step["status"] + "  "
                     + step.get("note", ""))
    return "\n".join(lines)


def manage_application_follow_up(application: dict, follow_up_date: str,
                                 confirm_replace: bool, today: str) -> str:
    """US26: As a job seeker, I want to track application history and
    manage a follow-up date so that I know when to contact an employer.

    Leave follow_up_date blank to see the history and the reminder.
    """
    # 1.
    if not application:
        return "Error: that application does not exist"
    # 2.
    if application["status"] == "draft":
        return "Error: this application has not been submitted yet"
    finished = application["status"] in FINISHED_STATUSES
    if finished:
        application["follow_up"] = ""
    # 3.
    if not application.get("history"):
        return "Error: this application has no status history"
    reminder = application.get("follow_up", "")
    # 4. Finished applications still have a readable history.
    if finished and follow_up_date:
        return ("This application is " + application["status"]
                + ", so it cannot have a follow-up reminder")
    note = ""
    # 9.
    if reminder != "" and reminder < today:
        note = " (overdue)"
    # 5.
    if follow_up_date == "":
        return (_history_text(application) + "\nFollow-up reminder: "
                + (reminder or "none") + note)
    # 6.
    if to_date(follow_up_date) is None:
        return "Error: the follow-up date must be a real date (YYYY-MM-DD)"
    # 7.
    if follow_up_date < application["submitted"]:
        return "Error: the follow-up date is before you applied"
    # 8.
    if reminder != "" and not confirm_replace:
        return ("The reminder for " + reminder + note + " was kept")
    application["follow_up"] = follow_up_date
    return "Follow-up reminder set for " + follow_up_date


def withdraw_application(application: dict, email: str, reason: str,
                         confirmed: bool, today: str) -> str:
    """US27: As a job seeker, I want to withdraw an active application
    and cancel its reminder so that the employer knows I am no longer
    available.
    """
    raise NotImplementedError


# User story 19 (Commited by JR479

"""Section 3: Shortlisting and Applying"""
import os

from jobfinder import find_by_id, yearly_pay_range, next_id, save_record
MAX_NOTES_LENGTH = 200


# Helper functions

def _find_entry(shortlist, vacancy_id):
    """Return the shortlist entry for this vacancy, or None."""
    for entry in shortlist:
        if entry["vacancy_id"] == vacancy_id:
            return entry
    return None


def _entry_for(shortlist, action, vacancy, existing):
    """Return the shortlist entry that an action should change.

    "add" makes a new entry. The other actions use the entry that is
    already there. None means there is nothing to change.
    """
    if action == "add":
        entry = {"vacancy_id": vacancy["id"], "priority": 3, "notes": "",
                 "archived": False, "applied": False,
                 "saved": dict(vacancy)}
        shortlist.append(entry)
        return entry
    if action in ["prioritise", "annotate", "archive", "restore"]:
        return existing
    return None


def _archived_after(action, archived):
    """Return whether the entry is archived once the action is done."""
    if action == "archive":
        return True
    if action == "restore":
        return False
    return archived
def update_shortlist(shortlist: list, action: str, vacancy_id: str,
                     priority: int, notes: str, vacancies: list,
                     applied_ids: list) -> str:
    """US19: As a job seeker, I want to add, prioritise, annotate,
    archive and restore shortlisted vacancies so that I can manage the
    roles I am considering.

    action is "add", "prioritise", "annotate", "archive" or "restore".
    The priority (1 is highest, 5 is lowest) and the notes are stored
    every time, so pass the current values if they are not changing.
    """
    vacancy = find_by_id(vacancies, vacancy_id)
    existing = _find_entry(shortlist, vacancy_id)
    # 1.
    if action == "add" and vacancy is None:
        return "Error: that vacancy does not exist"
    # 2.
    if action == "add" and vacancy["status"] == "closed":
        return "Error: that vacancy is closed"

    if action == "add" and vacancy["status"] != "published":
        return "Error: that vacancy is not published"
    # 3.
    if action == "add" and existing is not None:
        return "Error: that vacancy is already on your shortlist"
    # 4.
    if type(priority) is not int or priority < 1 or priority > 5:
        return "Error: the priority must be from 1 (highest) to 5"
    # 5.
    if len(notes) > MAX_NOTES_LENGTH:
        return ("Error: the notes are longer than "
                + str(MAX_NOTES_LENGTH) + " characters")
    # 7.
    if action == "archive" and existing is not None and existing["archived"]:
        return "Error: that entry is already archived"
    # 8.
    if (action == "restore" and existing is not None
            and not existing["archived"]):
        return "Error: that entry is not archived"
    # 9. the employer removed the advert, so only our saved copy is left
    if action == "restore" and existing is not None and vacancy is None:
        return ("This listing has been removed, so it stays archived. "
                "Saved details: " + existing["saved"].get("title", "")
                + " at " + existing["saved"].get("organisation", ""))
    entry = _entry_for(shortlist, action, vacancy, existing)
    if entry is None:
        return "Error: there is nothing on your shortlist to " + action
    # 6.
    if vacancy_id in applied_ids:
        entry["applied"] = True
    entry["priority"] = priority
    entry["notes"] = notes
    entry["archived"] = _archived_after(action, entry["archived"])
    return "Shortlist updated (" + action + " " + vacancy_id + ")"

