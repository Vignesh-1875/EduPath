def _authenticated(client):
    registration = client.post("/api/auth/register", json={
        "name": "Ravi", "email": "ravi@example.com", "password": "secure-password",
    })
    return {"Authorization": "Bearer " + registration.json()["access_token"]}


def test_roadmap_generation_and_task_completion(client):
    headers = _authenticated(client)
    profile = {
        "name": "Ravi",
        "email": "ravi@example.com",
        "current_skills": ["Python"],
        "experience_level": "beginner",
        "education_background": "Self-taught",
        "target_career": "Backend Developer",
        "learning_goals": ["Build APIs"],
        "study_hours_per_day": 2,
        "preferred_learning_style": "hands-on",
    }
    assert client.post("/api/profile", json=profile, headers=headers).status_code == 201
    generated = client.post("/api/roadmap/generate", headers=headers)
    assert generated.status_code == 201
    roadmap = generated.json()
    assert roadmap["tasks"]
    assert all(task["completion_status"] == "pending" for task in roadmap["tasks"])
    assert all(
        link["url"].startswith("https://")
        for task in roadmap["tasks"]
        for link in task["resource_links"]
    )
    task_id = roadmap["tasks"][0]["id"]
    completed = client.put(
        "/api/roadmap/task/" + task_id + "/complete",
        json={"completed": True, "reflection": "Built a small service"},
        headers=headers,
    )
    assert completed.status_code == 200
    assert next(task for task in completed.json()["tasks"] if task["id"] == task_id)["completion_status"] == "completed"


def test_unsupported_career_reports_no_inferred_skill_requirements(client):
    headers = _authenticated(client)
    profile = {
        "name": "Ravi", "email": "ravi@example.com", "current_skills": [],
        "experience_level": "beginner", "education_background": "",
        "target_career": "Quantum Sommelier", "learning_goals": ["Explore"],
        "study_hours_per_day": 1, "preferred_learning_style": "reading",
    }
    client.post("/api/profile", json=profile, headers=headers)
    result = client.post("/api/skills/analyze", headers=headers).json()
    assert result["rubric_supported"] is False
    assert result["missing_skills"] == []
    assert result["assumption"]


def test_roadmap_is_not_visible_to_another_user(client):
    first_headers = _authenticated(client)
    profile = {
        "name": "Ravi", "email": "ravi@example.com", "current_skills": ["Python"],
        "experience_level": "beginner", "education_background": "",
        "target_career": "Backend Developer", "learning_goals": ["APIs"],
        "study_hours_per_day": 1, "preferred_learning_style": "hands-on",
    }
    client.post("/api/profile", json=profile, headers=first_headers)
    roadmap = client.post("/api/roadmap/generate", headers=first_headers).json()
    second = client.post("/api/auth/register", json={
        "name": "Other", "email": "other@example.com", "password": "secure-password",
    }).json()
    second_headers = {"Authorization": "Bearer " + second["access_token"]}
    response = client.get("/api/roadmap/" + roadmap["id"], headers=second_headers)
    assert response.status_code == 404
