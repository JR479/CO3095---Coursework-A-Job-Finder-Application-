"""Section 3: Shortlisting and Applying"""
import os

from jobfinder import find_by_id, next_id, save_record, yearly_pay_range

MAX_NOTES_LENGTH = 200


# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------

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


def _details(entry, vacancies):
    """Return the live vacancy, or the saved copy if it was removed."""
    vacancy = find_by_id(vacancies, entry["vacancy_id"])
    if vacancy is None:
        return entry["saved"]
    return vacancy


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
    return {"label": cv.get("label", ""), "path": cv.get("path", ""),
            "readable": os.path.isfile(cv.get("path", ""))}


# ---------------------------------------------------------------------
# User stories
# ---------------------------------------------------------------------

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
    # 3.
    if action == "add" and existing is not None:
        return "Error: that vacancy is already on your shortlist"
    # 4.
    if priority < 1 or priority > 5:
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
        if details.get("status") == "closed":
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
    # 6. a withdrawn or unsuccessful application does not block a new one
    if (existing is not None
            and existing["status"] not in ["withdrawn", "unsuccessful"]):
        return ("Error: you have already applied (application "
                + existing["id"] + ")")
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
