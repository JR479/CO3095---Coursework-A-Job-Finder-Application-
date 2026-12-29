"""Section 2: Job Search and Discovery"""
from jobfinder import days_between, to_date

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
