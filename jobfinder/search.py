"""Section 2: Job Search and Discovery"""
from jobfinder import (ARRANGEMENTS, CONTRACT_TYPES, EXPIRING_TYPES,
                       add_days, days_between, months_between, to_date,
                       yearly_pay_range)

CLOSING_SOON_DAYS = 7
NEW_LISTING_DAYS = 3
MAX_QUERY_LENGTH = 100
SEARCH_FIELDS = ["title", "organisation", "location", "description"]
PUNCTUATION = ".,;:!?()'\""


def _clean_words(text):
    """Put words in lower case and trim punctuation at either end."""
    words = []
    for word in text.lower().split():
        word = word.strip(PUNCTUATION)
        if word != "":
            words.append(word)
    return words


def _split_query(query):
    """Split the search into words, quoted phrases and words to leave out.

    For example, python "data analyst" -senior looks for both python
    and the phrase "data analyst". Jobs that mention senior drop out.
    """
    words = []
    phrases = []
    excluded = []
    parts = query.split('"')
    for index in range(len(parts)):
        if index % 2 == 1:
            # Quoted text is in parts[1], parts[3] and so on.
            phrase = " ".join(_clean_words(parts[index]))
            if phrase != "":
                phrases.append(phrase)
        else:
            for token in parts[index].split():
                if token.startswith("-"):
                    excluded.append(token[1:].strip(PUNCTUATION).lower())
                else:
                    words = words + _clean_words(token)
    return words, phrases, excluded


def _find_conflict(words, phrases, excluded):
    """Find the first word the search both asks for and rules out."""
    required = words
    for phrase in phrases:
        required = required + phrase.split()
    for term in excluded:
        if term in required:
            return term
    return ""


def _searchable_text(vacancy):
    """Keep a phrase within one field of the advert.

    Suppose the job title ends in "data" and the employer is called
    "Analyst Ltd". Without a full stop between the fields,
    a search for "data analyst" would match by mistake.
    """
    parts = []
    for field in SEARCH_FIELDS:
        # Leave missing details blank so a search for "none" skips them.
        words = _clean_words(str(vacancy.get(field) or ""))
        if len(words) > 0:
            parts.append(" ".join(words))
    return " . ".join(parts)


def _contains(text, term):
    """Match whole words so "art" can't match the end of "part"."""
    return " " + term + " " in " " + text + " "


def _first_found(terms, text):
    """Return the first term that appears in the text, or ""."""
    for term in terms:
        if _contains(text, term):
            return term
    return ""


def _first_missing(terms, text):
    """Return the first term that does not appear in the text, or ""."""
    for term in terms:
        if not _contains(text, term):
            return term
    return ""


def _find_skill(skills, name):
    """Return the profile skill with this name, or None."""
    for skill in skills:
        if skill["name"].lower() == name.lower():
            return skill
    return None


def _find_qualification(qualifications, title, today):
    """Use the newest award that is still valid.

    If none is valid, the latest completed award can tell us why,
    for example if a licence has expired. Only fall back on a course
    in progress or a future award if nothing has been awarded yet.
    """
    found = None
    valid = None
    pending = None
    for qualification in qualifications:
        if qualification["title"].lower() != title.lower():
            continue
        award = qualification.get("award_date", "")
        if qualification["status"] != "completed" or award > today:
            pending = qualification
            continue
        if found is None or award > found.get("award_date", ""):
            found = qualification
        expiry = qualification.get("expiry_date", "")
        if not expiry:
            if qualification.get("type", "") in EXPIRING_TYPES:
                continue
        elif expiry < today:
            continue
        if valid is None or award > valid.get("award_date", ""):
            valid = qualification
    if valid is not None:
        return valid
    if found is None:
        return pending
    return found


def _employment_periods(jobs, today):
    """List jobs by start date and count experience only up to today.

    The app lets you turn the clock back. Skip jobs that haven't
    started yet and use today as the end date for jobs still running.
    """
    periods = []
    for job in jobs:
        if job["start_date"] > today:
            continue
        if job.get("end_date", "") == "":
            end = today
        else:
            end = min(job["end_date"], today)
        periods.append([job["start_date"], end])
    return sorted(periods)


def _total_months(periods):
    """Add up the full months worked across the merged jobs."""
    total = 0
    for period in periods:
        total = total + _contract_months(period[0], period[1])
    return total


def _passes(value, wanted):
    """A blank filter lets any value through."""
    if wanted == "":
        return True
    return value == wanted


def _to_penny(amount):
    """Round yearly pay to the nearest penny. Half a penny rounds up.

    At £16.83 an hour for 37.5 hours a week and 49 paid weeks, the
    total is £30,925.125. Python can get 30925.124999999996, just
    below the half penny. Rounding the pence to six places first
    gives £30,925.13 once we add 0.5 and take the whole pence.
    """
    pence = round(amount * 100, 6)
    return int(pence + 0.5) / 100


def _pays_at_least(vacancy, amount):
    """Check if the highest pay on offer reaches the minimum.

    A minimum of zero lets adverts through even if they leave pay blank.
    """
    if amount == 0:
        return True
    pay = yearly_pay_range(vacancy)
    if pay is None:
        return False
    # £16.15 for 2,000 hours should pass a £32,300 minimum.
    return _to_penny(pay[1]) >= amount


def _in_list(item, items):
    """Look for an exact match, ignoring case."""
    for other in items:
        if (other or "").lower() == item.lower():
            return True
    return False


def _first_shared(items, allowed):
    """Find the first item on both lists, or return ""."""
    for item in items:
        if _in_list(item, allowed):
            return item
    return ""


def _first_not_in(items, allowed):
    """Find the first item missing from the allowed list, or return ""."""
    for item in items:
        if not _in_list(item, allowed):
            return item
    return ""


def available_weekdays(days):
    """List each day once. Keep the order the user gave."""
    weekdays = []
    for day in days:
        name = day.strip()
        name = name[:1].upper() + name[1:].lower()
        if name not in weekdays:
            weekdays.append(name)
    return weekdays


def _contract_months(start, end):
    """Count complete months including the last day of a job or contract."""
    if end == "9999-12-31":
        # Python dates stop at 31 December 9999. The last day adds a
        # full month only if the contract started on the first.
        months = months_between(start, end)
        if to_date(start).day == 1:
            months = months + 1
        return months
    return months_between(start, add_days(end, 1))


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

    Example query: python "data analyst" -senior
    Returns "Match", or a message starting with "No match" or "Error".
    """
    words, phrases, excluded = _split_query(query)
    # 1. A search like "..." has no words left to look for.
    if len(words + phrases + excluded) == 0:
        return "Error: type at least one word to search for"
    # 2. Spaces and quotes count towards the 100 characters.
    if len(query) > MAX_QUERY_LENGTH:
        return ("Error: the search is longer than "
                + str(MAX_QUERY_LENGTH) + " characters")
    # 3. Each opening quote needs a closing quote.
    if query.count('"') % 2 == 1:
        return "Error: a quotation mark has not been closed"
    # 4. A minus sign needs a word after it.
    if "" in excluded:
        return "Error: put a word straight after the minus sign"
    conflict = _find_conflict(words, phrases, excluded)
    # 5. A search like '"data analyst" -data' contradicts itself.
    if conflict != "":
        return "Error: '" + conflict + "' is both required and excluded"
    text = _searchable_text(vacancy)
    # 6. An empty advert never matches, even for "-senior".
    if text == "":
        return "No match: the vacancy has no text to search"
    found = _first_found(excluded, text)
    # 7. For example, -senior rules out a job with senior in the title.
    if found != "":
        return "No match: contains the excluded term '" + found + "'"
    missing = _first_missing(words, text)
    # 8. Report just the first missing word.
    if missing != "":
        return "No match: the word '" + missing + "' was not found"
    missing = _first_missing(phrases, text)
    # 9. Quoted words must appear together in the same order.
    if missing != "":
        return "No match: the phrase '" + missing + "' was not found"
    return "Match"


def assess_profile_fit(vacancy: dict, profile: dict, today: str) -> tuple:
    """US12: As a job seeker, I want to see which essential
    requirements I meet and where my evidence is incomplete so that I
    can judge whether to apply.

    Returns (result, met, not_met, incomplete). The last three lists
    explain which requirements the applicant meets, where they fall
    short and what the profile still needs.
    """
    needed_skills = vacancy.get("essential_skills", [])
    needed_qualifications = vacancy.get("essential_qualifications", [])
    needed_months = vacancy.get("min_experience_months", 0)
    # 1. A job might ask only for experience.
    if (len(needed_skills + needed_qualifications) == 0
            and needed_months == 0):
        return ("no essential criteria", [], [], [])
    skills = profile.get("skills", [])
    qualifications = profile.get("qualifications", [])
    jobs = profile.get("jobs", [])
    # 2. A profile with contact details alone still counts as empty.
    if len(skills + qualifications + jobs) == 0:
        return ("profile empty", [], [], [])
    met = []
    not_met = []
    incomplete = []
    for needed in needed_skills:
        skill = _find_skill(skills, needed["name"])
        # 3. Show which skill is missing from the profile.
        if skill is None:
            not_met.append(needed["name"] + ": not on your profile")
        # 4. Matching the required level is enough.
        elif skill["level"] < needed["level"]:
            not_met.append(needed["name"] + ": level "
                           + str(skill["level"]) + " but level "
                           + str(needed["level"]) + " is needed")
        else:
            met.append(needed["name"] + ": level " + str(skill["level"]))
    for title in needed_qualifications:
        qualification = _find_qualification(qualifications, title, today)
        # 5. Check the title first. The course might still be in progress.
        if qualification is None:
            not_met.append(title + ": not on your profile")
        elif qualification["status"] != "completed":
            not_met.append(title + ": course still ongoing")
        elif qualification.get("award_date", "") > today:
            not_met.append(title + ": not yet awarded")
        # 6. A qualification is valid on its expiry date.
        elif (qualification.get("expiry_date")
              and qualification["expiry_date"] < today):
            not_met.append(title + ": expired on "
                           + qualification["expiry_date"])
        # 7. A missing expiry date matters only for awards that expire.
        elif (qualification["type"] in EXPIRING_TYPES
              and not qualification.get("expiry_date")):
            incomplete.append(title + ": expiry date not recorded")
        else:
            met.append(title)
    # If two jobs overlap, count the shared days once.
    merged = []
    for period in _employment_periods(jobs, today):
        # 8. Two jobs back to back can add up to a full month.
        if (len(merged) > 0
                and days_between(merged[-1][1], period[0]) <= 1):
            merged[-1][1] = max(merged[-1][1], period[1])
        else:
            merged.append(period)
    total_months = _total_months(merged)
    experience = ("experience: " + str(total_months) + " months ("
                  + str(needed_months) + " needed)")
    # 9. A few extra days cannot make up a missing month.
    if total_months < needed_months:
        not_met.append(experience)
    else:
        met.append(experience)
    return ("assessed", met, not_met, incomplete)


def apply_vacancy_filters(vacancies: list, known_locations: list,
                          location: str, arrangement: str,
                          contract_type: str, minimum_salary: int) -> tuple:
    """US13: As a job seeker, I want to combine location, work
    arrangement, contract and salary filters so that I can narrow my
    search in one step.

    A blank filter (or 0 for the salary) means "any". Returns
    (message, list of matching vacancies).
    """
    # 1. With no filters, keep the full list in its original order.
    if location + arrangement + contract_type == "" and minimum_salary == 0:
        return ("No filters chosen, so every vacancy is listed", vacancies)
    # 2. "leicester" matches "Leicester" in the list of places.
    if not _in_list(location, [""] + known_locations):
        return ("Error: '" + location + "' is not a known location", [])
    # 3. Leave the arrangement blank to include all three options.
    if arrangement not in [""] + ARRANGEMENTS:
        return ("Error: '" + arrangement
                + "' is not a work arrangement", [])
    # 4. Check the contract type even if there are no jobs to filter.
    if contract_type not in [""] + CONTRACT_TYPES:
        return ("Error: '" + contract_type
                + "' is not a contract type", [])
    # 5. Zero means any salary. Only negative amounts give an error.
    if minimum_salary < 0:
        return ("Error: the minimum salary cannot be negative", [])
    matches = []
    for vacancy in vacancies:
        # 6. If you choose a place, jobs with no location drop out.
        place = vacancy.get("location") or ""
        if not _passes(place.lower(), location.lower()):
            continue
        # 7. A remote role can still have a location on the advert.
        if not _passes(vacancy.get("arrangement", ""), arrangement):
            continue
        # 8. Skip other contract types if the user picked one.
        if not _passes(vacancy.get("contract_type", ""), contract_type):
            continue
        # 9. A £25,000 to £30,000 range meets a £30,000 minimum.
        if not _pays_at_least(vacancy, minimum_salary):
            continue
        matches.append(vacancy)
    return (str(len(matches)) + " of " + str(len(vacancies))
            + " vacancies match", matches)


def assess_work_arrangement(vacancy: dict, availability: dict) -> str:
    """US14: As a job seeker, I want to compare a role's remote
    restrictions, offices and required on-site days with my
    availability so that I can judge whether it is practical.

    The answer starts with "Practical", "Not practical" or "Unknown".
    """
    arrangement = vacancy.get("arrangement", "")
    # 1. Is the job remote, hybrid or on site?
    if arrangement == "":
        return "Unknown: the advert does not say where the work is done"
    # 2. Hybrid jobs still involve going into the office.
    if arrangement != "remote" and availability["remote_only"]:
        return ("Not practical: this role has office days but you only "
                "want remote work")
    regions = vacancy.get("remote_regions", [])
    # 3. Check the region only if the advert limits remote work.
    if (arrangement != "on-site" and len(regions) > 0
            and availability["region"] == ""):
        return ("Unknown: remote work is limited to certain regions, "
                "so add your region to check")
    # 4. The employer may only accept people in certain regions.
    if (arrangement != "on-site" and len(regions) > 0
            and not _in_list(availability["region"], regions)):
        return ("Not practical: remote work is only open to people in "
                + ", ".join(regions))
    sites = vacancy.get("sites", [])
    # 5. We need an office location to check the journey.
    if arrangement != "remote" and len(sites) == 0:
        return "Unknown: the advert does not list an office"
    note = ""
    # 6. Try the main office first, then check the other sites.
    if (arrangement != "remote"
            and not _in_list(sites[0], availability["locations"])):
        other_site = _first_shared(sites[1:], availability["locations"])
        # 7. The applicant only needs to reach one of the offices.
        if other_site == "":
            return ("Not practical: none of the offices is somewhere "
                    "you can travel to")
        note = (" (at the " + other_site + " office, because "
                + sites[0] + " is too far)")
    required = vacancy.get("required_weekdays", [])
    # If Monday and Tuesday are both compulsory, that means at least
    # two days on site even if the advert says one.
    needed = max(vacancy.get("onsite_days", 0),
                 len(available_weekdays(required)))
    # 8. Check the total before checking individual weekdays.
    if needed > availability["onsite_days"]:
        return ("Not practical: " + str(needed)
                + " days a week on site are needed but you can do "
                + str(availability["onsite_days"]))
    clash = _first_not_in(required, availability["weekdays"])
    # 9. Someone free for two days may still be busy on Monday.
    if clash != "":
        return ("Not practical: you must be on site on " + clash
                + " but you are not free that day")
    # "Tuesday" and "tuesday" still count as one day.
    days = available_weekdays(availability["weekdays"])
    if needed > len(days):
        return "Not practical: you have not listed enough different weekdays"
    return "Practical" + note


def assess_contract_fit(vacancy: dict, availability: dict) -> str:
    """US15: As a job seeker, I want to compare contract dates,
    duration and hours with my availability so that I can identify
    roles I can commit to.

    The answer starts with "Suitable", "Not suitable", "Unknown" or
    "Error".
    """
    contract = vacancy.get("contract_type", "")
    start = vacancy.get("start_date", "")
    end = vacancy.get("end_date", "")
    until = availability.get("available_until", "")
    # 1. Check the type of contract before the dates.
    if contract not in availability["contract_types"]:
        return ("Not suitable: you are not looking for '" + contract
                + "' work")
    # 2. A fixed-term contract needs two valid dates.
    if contract == "fixed-term" and (to_date(start) is None
                                     or to_date(end) is None):
        return "Unknown: the advert does not give both contract dates"
    # 3. A one-day contract has the same start and end date.
    if end != "" and end < start:
        return "Error: the contract ends before it starts"
    # 4. The job can start on the first day the applicant is free.
    if start != "" and start < availability["available_from"]:
        return ("Not suitable: the job starts on " + start
                + ", before you are available")
    # 5. A fixed term can finish on the last available day.
    if contract == "fixed-term" and until != "" and end > until:
        return ("Not suitable: the contract runs until " + end
                + ", after your availability ends")
    # 6. A set leaving date rules out a permanent job.
    if contract == "permanent" and until != "":
        return ("Not suitable: a permanent job does not fit an "
                "availability that ends on " + until)
    # 7. A contract from 1 to 31 March counts as a whole month.
    if (contract == "fixed-term"
            and _contract_months(start, end)
            < availability["min_contract_months"]):
        return ("Not suitable: the contract is shorter than your minimum "
                "of " + str(availability["min_contract_months"])
                + " months")
    hours = vacancy.get("weekly_hours", 0)
    # 8. Zero means the advert left the hours blank.
    if hours == 0:
        return "Unknown: the advert does not give the weekly hours"
    # 9. A 40-hour job fits a 40-hour limit.
    if hours > availability["max_weekly_hours"]:
        return ("Not suitable: " + str(hours) + " hours a week is more "
                "than your limit of "
                + str(availability["max_weekly_hours"]))
    return "Suitable"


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
