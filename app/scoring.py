"""Pure quiz-scoring functions."""


def calculate_score(correct_answers: int, total_questions: int) -> int:
    """Return an integer percentage, rounded to the nearest whole number."""
    if total_questions <= 0:
        raise ValueError("total_questions must be greater than zero")
    if correct_answers < 0 or correct_answers > total_questions:
        raise ValueError("correct_answers must be within the question count")
    return (correct_answers * 100 + total_questions // 2) // total_questions
