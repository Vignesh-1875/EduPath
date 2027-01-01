def test_low_assessment_score_adds_remediation_and_preserves_completed_tasks(client):
    registration = client.post("/api/auth/register", json={
        "name": "Mina", "email": "mina@example.com", "password": "secure-password",
    }).json()
    headers = {"Authorization": "Bearer " + registration["access_token"]}
    client.post("/api/profile", headers=headers, json={
        "name": "Mina", "email": "mina@example.com", "current_skills": ["Python"],
        "experience_level": "beginner", "education_background": "College",
        "target_career": "Backend Developer", "learning_goals": ["APIs"],
        "study_hours_per_day": 1, "preferred_learning_style": "practice",
    })
    roadmap = client.post("/api/roadmap/generate", headers=headers).json()
    completed_task = roadmap["tasks"][0]
    client.put(
        "/api/roadmap/task/" + completed_task["id"] + "/complete",
        headers=headers,
        json={"completed": True},
    )
    generated = client.post("/api/assessment/generate", headers=headers, json={
        "skill_categories": ["python"], "question_count": 2, "roadmap_id": roadmap["id"],
    })
    assert generated.status_code == 201
    submitted = client.post("/api/assessment/submit", headers=headers, json={
        "assessment_id": generated.json()["id"],
        "answers": {},
    })
    assert submitted.status_code == 200
    updated = submitted.json()["updated_roadmap"]
    kept = next(task for task in updated["tasks"] if task["id"] == completed_task["id"])
    assert kept["completion_status"] == "completed"
    assert any(task["title"].startswith("Review and practice") for task in updated["tasks"])
    assert client.get("/api/progress/dashboard", headers=headers).json()["completed_tasks"] >= 1


def test_progress_agent_uses_thresholds_for_each_conditional_route():
    from app.agents.progress_agent import analyze_progress

    assert analyze_progress({"score_percent": 49})["decision"] == "remedial"
    assert analyze_progress({"score_percent": 50})["decision"] == "practice"
    assert analyze_progress({"score_percent": 80})["decision"] == "practice"
    assert analyze_progress({"score_percent": 81})["decision"] == "advance"


def test_high_assessment_score_adds_next_level_work(client):
    registration = client.post("/api/auth/register", json={
        "name": "Jo", "email": "jo@example.com", "password": "secure-password",
    }).json()
    headers = {"Authorization": "Bearer " + registration["access_token"]}
    client.post("/api/profile", headers=headers, json={
        "name": "Jo", "email": "jo@example.com", "current_skills": ["Python"],
        "experience_level": "intermediate", "education_background": "",
        "target_career": "Backend Developer", "learning_goals": ["Build APIs"],
        "study_hours_per_day": 2, "preferred_learning_style": "projects",
    })
    roadmap = client.post("/api/roadmap/generate", headers=headers).json()
    assessment = client.post("/api/assessment/generate", headers=headers, json={
        "skill_categories": ["python"], "question_count": 1, "roadmap_id": roadmap["id"],
    }).json()
    submitted = client.post("/api/assessment/submit", headers=headers, json={
        "assessment_id": assessment["id"],
        "answers": {
            assessment["questions"][0]["id"]:
                "Track seen values in a set and return the first value already present."
        },
    })
    assert submitted.status_code == 200
    result = submitted.json()
    assert result["assessment"]["score_percent"] == 100
    updated = result["updated_roadmap"]
    assert any(task["difficulty"] == "advanced" for task in updated["tasks"])
    assert any(task["completion_status"] == "pending" for task in updated["tasks"])


def test_middle_score_keeps_roadmap_and_recommends_practice(client):
    registration = client.post("/api/auth/register", json={
        "name": "Lee", "email": "lee@example.com", "password": "secure-password",
    }).json()
    headers = {"Authorization": "Bearer " + registration["access_token"]}
    client.post("/api/profile", headers=headers, json={
        "name": "Lee", "email": "lee@example.com", "current_skills": ["Python"],
        "experience_level": "beginner", "education_background": "",
        "target_career": "Backend Developer", "learning_goals": ["APIs"],
        "study_hours_per_day": 1, "preferred_learning_style": "practice",
    })
    roadmap = client.post("/api/roadmap/generate", headers=headers).json()
    assessment = client.post("/api/assessment/generate", headers=headers, json={
        "skill_categories": ["python", "sql"], "question_count": 2, "roadmap_id": roadmap["id"],
    }).json()
    submitted = client.post("/api/assessment/submit", headers=headers, json={
        "assessment_id": assessment["id"],
        "answers": {
            assessment["questions"][0]["id"]:
                "Track seen values in a set and return the first value already present."
        },
    })
    assert submitted.status_code == 200
    result = submitted.json()
    assert result["assessment"]["score_percent"] == 50
    assert result["updated_roadmap"]["generation_note"].startswith("Additional practice")
    assert len(result["updated_roadmap"]["tasks"]) == len(roadmap["tasks"])
