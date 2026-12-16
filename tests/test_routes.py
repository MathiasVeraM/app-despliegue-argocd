from datetime import date, timedelta


def test_index_and_create_task(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Tu lista empieza aquí".encode() in response.data

    response = client.post(
        "/tasks/new",
        data={"title": "Estudiar Kubernetes", "description": "Repasar probes"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Estudiar Kubernetes" in response.data
    assert b"Repasar probes" in response.data
    assert b"Tarea creada correctamente" in response.data


def test_create_task_with_due_date_and_version(client):
    due_date = (date.today() + timedelta(days=2)).isoformat()
    response = client.post(
        "/tasks/new",
        data={
            "title": "Preparar demo",
            "description": "Probar la versión nueva",
            "due_date": due_date,
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert due_date.encode() in response.data
    assert "Versión".encode() in response.data
    assert b"3.0.0" in response.data
    assert b"NOVEDAD" in response.data
    assert b"Calendario de vencimientos" in response.data


def test_rejects_empty_title_and_edits_task(client):
    response = client.post(
        "/tasks/new",
        data={"title": "   ", "description": ""},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "El título no puede estar vacío.".encode() in response.data

    client.post("/tasks/new", data={"title": "Antes"})
    response = client.post(
        "/tasks/1/edit",
        data={"title": "Después", "description": "Actualizada"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Despu\xc3\xa9s" in response.data
    assert b"Actualizada" in response.data


def test_edit_task_due_date_and_reject_invalid_date(client):
    client.post("/tasks/new", data={"title": "Preparar entrega"})
    due_date = (date.today() + timedelta(days=4)).isoformat()

    response = client.post(
        "/tasks/1/edit",
        data={"title": "Preparar entrega", "due_date": due_date},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert due_date.encode() in response.data

    response = client.post(
        "/tasks/1/edit",
        data={"title": "Preparar entrega", "due_date": "2026-02-30"},
    )
    assert response.status_code == 200
    assert b"La fecha de vencimiento no es v\xc3\xa1lida." in response.data
    assert b'value="2026-02-30"' in response.data


def test_toggle_and_delete_task(client):
    client.post("/tasks/new", data={"title": "Completar informe"})

    response = client.post("/tasks/1/toggle", follow_redirects=True)
    assert response.status_code == 200
    assert b"Completada" in response.data

    response = client.post("/tasks/1/delete", follow_redirects=True)
    assert response.status_code == 200
    assert b"Completar informe" not in response.data


def test_health_and_cpu_load_endpoints(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}

    response = client.get("/carga")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"
