"""Section 3: Shortlisting and Applying"""
from jobfinder import find_by_id, yearly_pay_range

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
