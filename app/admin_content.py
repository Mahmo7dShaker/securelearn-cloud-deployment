"""Validation and content-shape helpers for the admin area.

Everything here is a pure function: no database access, no Flask context.
That keeps the rules unit-testable without PostgreSQL and keeps the route
code focused on reading and writing rows.
"""

import json
import re

MAX_QUESTION_TEXT = 2000
MAX_EXPLANATION = 3000
MAX_SCENARIO_CONTEXT = 2000
MAX_OPTION_TEXT = 500
MIN_OPTIONS = 2
MAX_OPTIONS = 8

MAX_CATEGORY_NAME = 80
MAX_CATEGORY_SLUG = 80
MAX_CATEGORY_DESCRIPTION = 500

MAX_MODULE_TITLE = 180
MAX_MODULE_SUMMARY = 1000
MAX_MODULE_TEXT = 6000
MAX_MODULE_LIST_ITEMS = 15
MAX_MODULE_LIST_ITEM = 500

MAX_IMPORT_QUESTIONS = 500
MAX_TOPIC = 80
MAX_TAGS = 10
MAX_TAG_LENGTH = 40
MIN_POINTS = 1
MAX_POINTS = 100
DIFFICULTIES = ("beginner", "intermediate", "advanced")
MAX_IMPORT_BYTES = 512 * 1024

QUESTION_TYPES = (
    "mcq",
    "scenario",
    "true_false",
    "multi_select",
    "fill_in",
    "short_answer",
    "matching",
    "ordering",
)
TEXT_TYPES = ("fill_in", "short_answer")
NO_OPTION_TYPES = ("fill_in", "short_answer", "matching")
MAX_ACCEPTED_ANSWERS = 10
MAX_ACCEPTED_LENGTH = 200
MAX_MATCH_PAIRS = 6
MIN_MATCH_PAIRS = 2
MAX_TEXT_ANSWER = 2000
MULTI_ANSWER_TYPES = ("multi_select",)
TRUE_FALSE_OPTIONS = ("True", "False")
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def slugify(value):
    """Return a URL-safe slug in the same shape the content importer uses."""
    text = re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")
    return text[:MAX_CATEGORY_SLUG].strip("-")


def _clean_text(value, limit, field, errors, required=True):
    if value is None:
        value = ""
    if not isinstance(value, str):
        errors.append(f"{field} must be text.")
        return ""
    value = value.strip()
    if required and not value:
        errors.append(f"{field} is required.")
        return ""
    if len(value) > limit:
        errors.append(f"{field} must be {limit} characters or fewer.")
    return value


def _split_lines(value, limit):
    """One entry per line, trimmed, blanks dropped, capped."""
    if not isinstance(value, str):
        return []
    lines = [line.strip() for line in value.splitlines()]
    return [line for line in lines if line][:limit]


def _parse_pairs(value):
    """Lines of 'left | right' into [{'left': ..., 'right': ...}]."""
    pairs = []
    for line in _split_lines(value, MAX_MATCH_PAIRS):
        left, separator, right = line.partition("|")
        left, right = left.strip(), right.strip()
        if (
            not separator
            or not left
            or not right
            or len(left) > MAX_ACCEPTED_LENGTH
            or len(right) > MAX_ACCEPTED_LENGTH
        ):
            return []
        pairs.append({"left": left, "right": right})
    return pairs


def parse_tags(value):
    """Split a comma-separated tag string into unique, trimmed names."""
    if not isinstance(value, str):
        return []
    tags = []
    seen = set()
    for part in value.split(","):
        name = re.sub(r"\s+", " ", part.strip())[:MAX_TAG_LENGTH]
        if not name:
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        tags.append(name)
    return tags


def _flag_value(value):
    return str(value or "").strip().lower() in ("1", "true", "on", "yes")


def _flag(form, key):
    """Read a checkbox the way a browser posts it: hidden "0" first, then "1" when checked."""
    if hasattr(form, "getlist"):
        return any(_flag_value(value) for value in form.getlist(key))
    return _flag_value(form.get(key))


def _parse_options_from_form(form):
    """Read option_0..option_7 in order, dropping only trailing blank boxes."""
    options = []
    for index in range(MAX_OPTIONS):
        value = form.get(f"option_{index}", "")
        options.append(value.strip() if isinstance(value, str) else "")
    while options and not options[-1]:
        options.pop()
    return options


def _parse_lines(value, field, errors, minimum=1):
    if not isinstance(value, str):
        value = ""
    items = [line.strip() for line in value.splitlines()]
    items = [item for item in items if item]
    if len(items) < minimum:
        errors.append(f"{field} needs at least {minimum} entry.")
    if len(items) > MAX_MODULE_LIST_ITEMS:
        errors.append(f"{field} accepts at most {MAX_MODULE_LIST_ITEMS} entries.")
    if any(len(item) > MAX_MODULE_LIST_ITEM for item in items):
        errors.append(
            f"Each {field.lower()} entry must be {MAX_MODULE_LIST_ITEM} characters or fewer."
        )
    return items


def normalize_category_form(form):
    """Validate the category form. Returns (data, errors)."""
    errors = []
    name = _clean_text(form.get("name"), MAX_CATEGORY_NAME, "Category name", errors)
    slug_input = _clean_text(
        form.get("slug"), MAX_CATEGORY_SLUG, "Slug", errors, required=False
    )
    slug = slug_input.lower() if slug_input else slugify(name)
    if not slug or not SLUG_RE.fullmatch(slug):
        errors.append(
            "Slug must be lowercase letters, numbers and single hyphens, for example data-privacy."
        )
    description = _clean_text(
        form.get("description"),
        MAX_CATEGORY_DESCRIPTION,
        "Description",
        errors,
        required=False,
    )
    return {
        "name": name,
        "slug": slug,
        "description": description,
        "is_active": _flag(form, "is_active"),
    }, errors


def normalize_question_form(form, valid_category_ids):
    """Validate the question form. Returns (data, errors)."""
    errors = []
    try:
        category_id = int(str(form.get("category_id", "")).strip())
    except (TypeError, ValueError):
        category_id = None
    if category_id not in valid_category_ids:
        errors.append("Choose an existing category.")

    question_text = _clean_text(
        form.get("question_text"), MAX_QUESTION_TEXT, "Question text", errors
    )

    question_type = str(form.get("question_type", "")).strip().lower()
    options = _parse_options_from_form(form)
    if (
        question_type not in NO_OPTION_TYPES
        and not MIN_OPTIONS <= len(options) <= MAX_OPTIONS
    ):
        errors.append(
            f"Provide between {MIN_OPTIONS} and {MAX_OPTIONS} answer options."
        )
    elif question_type not in NO_OPTION_TYPES and any(not option for option in options):
        errors.append("Answer options cannot be left blank in the middle of the list.")
    elif question_type not in NO_OPTION_TYPES and any(
        len(option) > MAX_OPTION_TEXT for option in options
    ):
        errors.append(
            f"Each answer option must be {MAX_OPTION_TEXT} characters or fewer."
        )

    if question_type not in QUESTION_TYPES:
        errors.append("Choose a question type.")

    if question_type == "true_false":
        options = list(TRUE_FALSE_OPTIONS)
    elif question_type in NO_OPTION_TYPES:
        options = []

    accepted_answers = []
    if question_type in TEXT_TYPES:
        accepted_answers = _split_lines(
            form.get("accepted_answers"), MAX_ACCEPTED_ANSWERS
        )
        if not accepted_answers:
            errors.append("Give at least one accepted answer for a text question.")
        elif any(len(answer) > MAX_ACCEPTED_LENGTH for answer in accepted_answers):
            errors.append(
                f"Each accepted answer must be {MAX_ACCEPTED_LENGTH} characters or fewer."
            )

    match_pairs = []
    if question_type == "matching":
        match_pairs = _parse_pairs(form.get("match_pairs"))
        if not MIN_MATCH_PAIRS <= len(match_pairs) <= MAX_MATCH_PAIRS:
            errors.append(
                f"A matching question needs between {MIN_MATCH_PAIRS} and "
                f"{MAX_MATCH_PAIRS} pairs, one per line as 'left | right'."
            )

    correct_options = []
    if question_type in MULTI_ANSWER_TYPES:
        for index in range(len(options)):
            if _flag(form, f"correct_option_{index}"):
                correct_options.append(index)
        if len(correct_options) < 2:
            errors.append(
                "Mark at least two options as correct for a multi-select question."
            )
    elif question_type in TEXT_TYPES or question_type == "matching":
        correct_options = []
    elif question_type == "ordering":
        correct_options = [0] if options else []
    else:
        try:
            correct_option = int(str(form.get("correct_option", "")).strip())
        except (TypeError, ValueError):
            correct_option = None
        if correct_option is None or not 0 <= correct_option < len(options):
            errors.append("Choose which answer option is the correct one.")
        else:
            correct_options = [correct_option]

    # correct_option stays NOT NULL for historical reasons; text and matching questions have no
    # single correct option, so they store 0 and are graded from their own fields.
    correct_option = correct_options[0] if correct_options else 0

    scenario_context = _clean_text(
        form.get("scenario_context"),
        MAX_SCENARIO_CONTEXT,
        "Scenario context",
        errors,
        required=False,
    )
    explanation = _clean_text(
        form.get("explanation"), MAX_EXPLANATION, "Explanation", errors
    )

    difficulty = str(form.get("difficulty") or "beginner").strip().lower()
    if difficulty not in DIFFICULTIES:
        errors.append("Choose a difficulty.")

    points_text = str(form.get("points") or "1").strip()
    points = int(points_text) if points_text.lstrip("-").isdigit() else None
    if points is None or not MIN_POINTS <= points <= MAX_POINTS:
        errors.append(
            f"Points must be a whole number between {MIN_POINTS} and {MAX_POINTS}."
        )

    topic = _clean_text(form.get("topic"), MAX_TOPIC, "Topic", errors, required=False)

    tags = parse_tags(form.get("tags"))
    if len(tags) > MAX_TAGS:
        errors.append(f"Use at most {MAX_TAGS} tags.")

    data = {
        "category_id": category_id,
        "question_text": question_text,
        "options": options,
        "correct_option": correct_option,
        "correct_options": correct_options,
        "accepted_answers": accepted_answers,
        "match_pairs": match_pairs,
        "correct_order": list(range(len(options)))
        if question_type == "ordering"
        else [],
        "explanation": explanation,
        "question_type": question_type,
        "scenario_context": scenario_context or None,
        "is_active": _flag(form, "is_active"),
        "difficulty": difficulty,
        "points": points,
        "topic": topic,
        "tags": tags,
    }
    return data, errors


def normalize_question_record(record, index):
    """Validate one JSON import record in the content/quiz_questions.json shape."""
    position = index + 1
    if not isinstance(record, dict):
        return None, [f"Question {position}: each entry must be a JSON object."]
    errors = []

    category = record.get("category")
    if not isinstance(category, str) or not category.strip():
        errors.append(f"Question {position}: 'category' is required.")
        category = ""
    else:
        category = category.strip()
        if len(category) > MAX_CATEGORY_NAME:
            errors.append(
                f"Question {position}: 'category' must be {MAX_CATEGORY_NAME} characters or fewer."
            )

    question_text = record.get("question")
    if not isinstance(question_text, str) or not question_text.strip():
        errors.append(f"Question {position}: 'question' is required.")
        question_text = ""
    else:
        question_text = question_text.strip()
        if len(question_text) > MAX_QUESTION_TEXT:
            errors.append(
                f"Question {position}: 'question' must be {MAX_QUESTION_TEXT} characters or fewer."
            )

    question_type = record.get("question_type", "mcq")
    if question_type not in QUESTION_TYPES:
        errors.append(
            f"Question {position}: 'question_type' must be one of "
            f"{', '.join(QUESTION_TYPES)}."
        )

    options = record.get("options")
    if question_type in NO_OPTION_TYPES:
        # Text and matching questions have no option list; anything sent is ignored.
        options = []
    elif (
        not isinstance(options, list) or not MIN_OPTIONS <= len(options) <= MAX_OPTIONS
    ):
        errors.append(
            f"Question {position}: 'options' must list between {MIN_OPTIONS} and {MAX_OPTIONS} answers."
        )
        options = []
    else:
        cleaned = []
        for option in options:
            if not isinstance(option, str) or not option.strip():
                errors.append(
                    f"Question {position}: every option must be non-empty text."
                )
                break
            cleaned.append(option.strip())
        options = cleaned if len(cleaned) == len(options) else []
        if any(len(option) > MAX_OPTION_TEXT for option in options):
            errors.append(
                f"Question {position}: each option must be {MAX_OPTION_TEXT} characters or fewer."
            )

    correct = record.get("correct_index")
    correct_indexes = record.get("correct_indexes")
    if question_type in MULTI_ANSWER_TYPES:
        if correct_indexes is None and type(correct) is int:
            correct_indexes = [correct]
        if (
            not isinstance(correct_indexes, list)
            or len(correct_indexes) < 2
            or any(
                type(value) is not int or not options or not 0 <= value < len(options)
                for value in correct_indexes
            )
        ):
            errors.append(
                f"Question {position}: a multi-select question needs 'correct_indexes' "
                f"listing at least two option positions."
            )
            correct_indexes = []
        else:
            correct_indexes = sorted(set(correct_indexes))
            correct = correct_indexes[0]
    elif question_type in NO_OPTION_TYPES:
        # Text and matching questions have no single correct option; they are graded from
        # their own fields, so `correct_index` is stored as 0 for the NOT NULL column.
        correct = 0
        correct_indexes = []
    else:
        if type(correct) is not int or not options or not 0 <= correct < len(options):
            errors.append(
                f"Question {position}: 'correct_index' must point at one of the options."
            )
            correct_indexes = []
        else:
            correct_indexes = [correct]

    accepted_answers = []
    if question_type in TEXT_TYPES:
        raw_accepted = record.get("accepted_answers")
        if raw_accepted is None:
            raw_accepted = []
        if (
            not isinstance(raw_accepted, list)
            or not raw_accepted
            or any(
                not isinstance(value, str)
                or not value.strip()
                or len(value) > MAX_ACCEPTED_LENGTH
                for value in raw_accepted
            )
        ):
            errors.append(
                f"Question {position}: a text question needs 'accepted_answers' with "
                f"1-{MAX_ACCEPTED_ANSWERS} non-empty strings of at most "
                f"{MAX_ACCEPTED_LENGTH} characters."
            )
            accepted_answers = []
        else:
            accepted_answers = [value.strip() for value in raw_accepted][
                :MAX_ACCEPTED_ANSWERS
            ]

    match_pairs = []
    if question_type == "matching":
        raw_pairs = record.get("match_pairs")
        if (
            not isinstance(raw_pairs, list)
            or not MIN_MATCH_PAIRS <= len(raw_pairs) <= MAX_MATCH_PAIRS
            or any(
                not isinstance(pair, dict)
                or not isinstance(pair.get("left"), str)
                or not isinstance(pair.get("right"), str)
                or not pair["left"].strip()
                or not pair["right"].strip()
                or len(pair["left"]) > MAX_ACCEPTED_LENGTH
                or len(pair["right"]) > MAX_ACCEPTED_LENGTH
                for pair in raw_pairs
            )
        ):
            errors.append(
                f"Question {position}: a matching question needs 'match_pairs' with "
                f"{MIN_MATCH_PAIRS}-{MAX_MATCH_PAIRS} left/right pairs."
            )
            match_pairs = []
        else:
            match_pairs = [
                {"left": pair["left"].strip(), "right": pair["right"].strip()}
                for pair in raw_pairs
            ]

    correct_order = []
    if question_type == "ordering":
        raw_order = record.get("correct_order")
        if raw_order is None:
            correct_order = list(range(len(options)))
        elif not isinstance(raw_order, list) or sorted(raw_order) != list(
            range(len(options))
        ):
            errors.append(
                f"Question {position}: 'correct_order' must list every option position once."
            )
            correct_order = []
        else:
            correct_order = list(raw_order)

    scenario_context = record.get("scenario_context")
    if scenario_context is not None:
        if not isinstance(scenario_context, str):
            errors.append(
                f"Question {position}: 'scenario_context' must be text or null."
            )
            scenario_context = None
        else:
            scenario_context = scenario_context.strip() or None
            if scenario_context and len(scenario_context) > MAX_SCENARIO_CONTEXT:
                errors.append(
                    f"Question {position}: 'scenario_context' must be {MAX_SCENARIO_CONTEXT} characters or fewer."
                )
    explanation = record.get("explanation")
    if not isinstance(explanation, str) or not explanation.strip():
        errors.append(f"Question {position}: 'explanation' is required.")
        explanation = ""
    else:
        explanation = explanation.strip()
        if len(explanation) > MAX_EXPLANATION:
            errors.append(
                f"Question {position}: 'explanation' must be {MAX_EXPLANATION} characters or fewer."
            )

    question_id = record.get("id")
    if question_id is not None and (type(question_id) is not int or question_id <= 0):
        errors.append(
            f"Question {position}: 'id' must be a positive whole number when present."
        )

    difficulty = str(record.get("difficulty") or "beginner").strip().lower()
    if difficulty not in DIFFICULTIES:
        errors.append(
            f"Question {position}: 'difficulty' must be beginner, intermediate or advanced."
        )
    points_value = record.get("points", 1)
    if type(points_value) is not int or not MIN_POINTS <= points_value <= MAX_POINTS:
        errors.append(
            f"Question {position}: 'points' must be a whole number between "
            f"{MIN_POINTS} and {MAX_POINTS}."
        )
        points_value = 1
    topic = record.get("topic")
    if topic is not None and not isinstance(topic, str):
        errors.append(f"Question {position}: 'topic' must be text or null.")
        topic = None
    elif isinstance(topic, str):
        topic = topic.strip()[:MAX_TOPIC] or None
    tags = record.get("tags")
    if tags is None:
        tags = []
    elif not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
        errors.append(f"Question {position}: 'tags' must be a list of strings.")
        tags = []
    else:
        tags = parse_tags(", ".join(tags))
        if len(tags) > MAX_TAGS:
            errors.append(f"Question {position}: use at most {MAX_TAGS} tags.")

    data = {
        "id": question_id,
        "category": category,
        "question_text": question_text,
        "options": options,
        "correct_option": correct,
        "correct_options": correct_indexes,
        "accepted_answers": accepted_answers,
        "match_pairs": match_pairs,
        "correct_order": correct_order,
        "explanation": explanation,
        "question_type": question_type,
        "scenario_context": scenario_context,
        "difficulty": difficulty,
        "points": points_value,
        "topic": topic,
        "tags": tags,
    }
    return data, errors


def parse_import_payload(text):
    """Parse and validate a JSON import document. Returns (records, errors)."""
    if not isinstance(text, str) or not text.strip():
        return [], ["Paste JSON content or choose a .json file to import."]
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        return [], [f"Invalid JSON: {exc.msg} at line {exc.lineno} column {exc.colno}."]
    if isinstance(payload, dict):
        payload = payload.get("questions")
    if not isinstance(payload, list) or not payload:
        return [], ["The import must be a non-empty JSON array of questions."]
    if len(payload) > MAX_IMPORT_QUESTIONS:
        return [], [f"Import at most {MAX_IMPORT_QUESTIONS} questions at a time."]

    records = []
    errors = []
    seen = set()
    for index, entry in enumerate(payload):
        record, record_errors = normalize_question_record(entry, index)
        errors.extend(record_errors)
        if record is not None:
            key = (record["category"].lower(), record["question_text"].lower())
            if key in seen:
                errors.append(
                    f"Question {index + 1}: duplicates an earlier question in this file."
                )
            seen.add(key)
            records.append(record)
    if errors:
        return [], errors
    return records, []


def export_payload(rows):
    """Turn question rows into the content/quiz_questions.json shape."""
    payload = []
    for row in rows:
        options = row["options"]
        if isinstance(options, str):
            options = json.loads(options)
        payload.append(
            {
                "id": row["id"],
                "category": row["category"],
                "question": row["question_text"],
                "options": list(options),
                "correct_index": row["correct_option"],
                "explanation": row["explanation"],
                "question_type": row["question_type"],
                "scenario_context": row["scenario_context"],
            }
        )
    return payload


def normalize_module_form(form):
    """Validate the academy module form. Returns (data, errors)."""
    errors = []
    title = _clean_text(form.get("title"), MAX_MODULE_TITLE, "Title", errors)
    category = _clean_text(form.get("category"), MAX_CATEGORY_NAME, "Topic", errors)
    summary = _clean_text(form.get("summary"), MAX_MODULE_SUMMARY, "Summary", errors)
    what_is_it = _clean_text(
        form.get("what_is_it"), MAX_MODULE_TEXT, "What is it", errors
    )
    why_it_matters = _clean_text(
        form.get("why_it_matters"), MAX_MODULE_TEXT, "Why it matters", errors
    )
    warning_signs = _parse_lines(form.get("warning_signs"), "Warning signs", errors)
    safe_practices = _parse_lines(form.get("safe_practices"), "Safe practices", errors)
    what_to_do = _clean_text(
        form.get("what_to_do"), MAX_MODULE_TEXT, "What to do", errors
    )
    data = {
        "title": title,
        "category": category,
        "summary": summary,
        "what_is_it": what_is_it,
        "why_it_matters": why_it_matters,
        "warning_signs": warning_signs,
        "safe_practices": safe_practices,
        "what_to_do": what_to_do,
        "is_active": _flag(form, "is_active"),
    }
    return data, errors


def module_content(module_id, data):
    """Build the content_json document that module.html renders."""
    return {
        "id": module_id,
        "title": data["title"],
        "category": data["category"],
        "summary": data["summary"],
        "what_is_it": data["what_is_it"],
        "why_it_matters": data["why_it_matters"],
        "warning_signs": list(data["warning_signs"]),
        "safe_practices": list(data["safe_practices"]),
        "what_to_do": data["what_to_do"],
    }
