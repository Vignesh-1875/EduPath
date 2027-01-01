def test_complete_api_flow_and_persistence(client):
    assert client.get("/").json()["name"] == "EduPath AI API"
    assert client.get("/health").json()["database"] == "memory"

    registration = client.post("/api/auth/register", json={
        "name": "Contract Learner",
        "email": "contract@example.com",
        "password": "postman-test-password",
    })
    assert registration.status_code == 201
    identity = registration.json()["user"]
    headers = {"Authorization": "Bearer " + registration.json()["access_token"]}
    assert client.get("/api/auth/me", headers=headers).json()["id"] == identity["id"]
    assert client.get("/api/profile").status_code == 401
    assert client.post("/api/auth/register", json={
        "name": "Bad", "email": "not-email", "password": "short",
    }).status_code == 422

    profile = {
        "name": "Contract Learner",
        "email": "contract@example.com",
        "current_skills": ["Python"],
        "experience_level": "beginner",
        "education_background": "Self-taught",
        "target_career": "Backend Developer",
        "learning_goals": ["Build APIs"],
        "study_hours_per_day": 1.5,
        "preferred_learning_style": "hands-on",
    }
    assert client.post("/api/profile", json=profile, headers=headers).status_code == 201
    assert client.post("/api/profile", json=profile, headers=headers).status_code == 409
    assert client.get("/api/profile", headers=headers).json()["user_id"] == identity["id"]
    profile["current_skills"].append("Git")
    assert client.put("/api/profile", json=profile, headers=headers).json()["current_skills"] == ["Python", "Git"]

    analysis = client.post("/api/skills/analyze", headers=headers)
    assert analysis.status_code == 200
    assert analysis.json()["rubric_supported"] is True
    assert client.get("/api/skills/gaps", headers=headers).json()["target_career"] == "Backend Developer"

    roadmap_response = client.post("/api/roadmap/generate", headers=headers)
    assert roadmap_response.status_code == 201
    roadmap = roadmap_response.json()
    roadmap_id = roadmap["id"]
    task_id = roadmap["tasks"][0]["id"]
    assert client.get("/api/roadmap", headers=headers).json()["items"][0]["id"] == roadmap_id
    assert client.get("/api/roadmap/" + roadmap_id, headers=headers).status_code == 200
    other_user = client.post("/api/auth/register", json={
        "name": "Other", "email": "other-contract@example.com", "password": "postman-test-password",
    }).json()
    other_headers = {"Authorization": "Bearer " + other_user["access_token"]}
    assert client.put("/api/profile", headers=other_headers, json=profile).status_code == 404
    assert client.get("/api/roadmap/" + roadmap_id, headers=other_headers).status_code == 404

    completed = client.put(
        "/api/roadmap/task/" + task_id + "/complete",
        headers=headers,
        json={"completed": True, "reflection": "Contract workflow completed this task"},
    )
    assert completed.status_code == 200
    assert next(task for task in completed.json()["tasks"] if task["id"] == task_id)["completion_status"] == "completed"

    generated = client.post("/api/assessment/generate", headers=headers, json={
        "skill_categories": ["python"], "question_count": 2, "roadmap_id": roadmap_id,
    })
    assert generated.status_code == 201
    assessment_id = generated.json()["id"]
    submission = client.post("/api/assessment/submit", headers=headers, json={
        "assessment_id": assessment_id,
        "answers": {},
    })
    assert submission.status_code == 200
    result = submission.json()
    assert result["assessment"]["score_percent"] == 0
    assert result["updated_roadmap"]["generation_note"].startswith("Updated with remedial")
    assert any(task["id"] == task_id and task["completion_status"] == "completed"
               for task in result["updated_roadmap"]["tasks"])
    assert client.post("/api/assessment/submit", headers=headers, json={
        "assessment_id": assessment_id, "answers": {},
    }).status_code == 409

    second = client.post("/api/assessment/generate", headers=headers, json={
        "skill_categories": ["sql"], "question_count": 1, "roadmap_id": roadmap_id,
    }).json()
    unknown_question = client.post("/api/assessment/submit", headers=headers, json={
        "assessment_id": second["id"], "answers": {"not-a-question": "answer"},
    })
    assert unknown_question.status_code == 422
    history = client.get("/api/assessment/history", headers=headers).json()["items"]
    assert {item["id"] for item in history} >= {assessment_id, second["id"]}

    dashboard = client.get("/api/progress/dashboard", headers=headers).json()
    assert dashboard["completed_tasks"] >= 1
    assert dashboard["assessment_count"] == 1
    events = client.get("/api/progress/history", headers=headers).json()["items"]
    assert any(item["event_type"] == "assessment_submitted" for item in events)

    mentor = client.post("/api/chat", headers=headers, json={
        "message": "What should I focus on next based on my progress?",
    })
    assert mentor.status_code == 200
    assert mentor.json()["answer"]
    chat_history = client.get("/api/chat/history", headers=headers).json()["items"]
    assert chat_history[-1]["message"] == "What should I focus on next based on my progress?"
