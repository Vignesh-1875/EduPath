from typing import Dict, List
from uuid import uuid4


def generate_practice(categories: List[str], count: int) -> List[dict]:
    templates = {
        "python": {
            "prompt": "Write a function that returns the first repeated value in a sequence, or None.",
            "answer": "Track seen values in a set and return the first value already present.",
            "criteria": "Correct handling of empty input, duplicates, and linear-time traversal.",
        },
        "sql": {
            "prompt": "Given orders(customer_id, amount), write a query for each customer's total spend.",
            "answer": "SELECT customer_id, SUM(amount) AS total_spend FROM orders GROUP BY customer_id;",
            "criteria": "Groups by customer_id and aggregates amount with SUM.",
        },
        "machine learning": {
            "prompt": "Explain why a train/test split is required and name one sign of data leakage.",
            "answer": "It estimates generalization on unseen data; leakage includes using target-derived features.",
            "criteria": "Separates evaluation data and explains leakage with a valid example.",
        },
    }
    selected = categories or ["python", "sql", "machine learning"]
    questions = []
    for index in range(count):
        category = selected[index % len(selected)].casefold()
        template = templates.get(category, {
            "prompt": "Describe one core concept in " + category + " and apply it to a small example.",
            "answer": None,
            "criteria": "Accurate explanation, relevant example, and clear reasoning.",
        })
        questions.append({
            "id": str(uuid4()),
            "prompt": template["prompt"],
            "question_type": "short_answer",
            "options": [],
            "expected_answer": template["answer"],
            "evaluation_criteria": template["criteria"],
            "skill_category": category,
            "difficulty": "beginner" if index % 2 == 0 else "intermediate",
        })
    return questions
