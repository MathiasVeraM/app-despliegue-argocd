import calendar
import math
import socket
import time
from datetime import date, timedelta

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for

from app import store


main = Blueprint("main", __name__)
MONTH_NAMES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
WEEKDAY_NAMES = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")


@main.app_context_processor
def add_hostname():
    return {"hostname": socket.gethostname()}


@main.get("/")
def index():
    tasks = store.list_tasks()
    today = date.today()
    due_tasks: dict[date, list[store.Task]] = {}
    pending_tasks = [task for task in tasks if not task["completed"]]

    for task in tasks:
        if task["due_date"]:
            due_date = date.fromisoformat(task["due_date"])
            due_tasks.setdefault(due_date, []).append(task)

    calendar_weeks = [
        [
            {
                "date": day,
                "is_current_month": day.month == today.month,
                "is_today": day == today,
                "tasks": due_tasks.get(day, []),
            }
            for day in week
        ]
        for week in calendar.Calendar(firstweekday=0).monthdatescalendar(
            today.year, today.month
        )
    ]

    return render_template(
        "index.html",
        tasks=tasks,
        today=today.isoformat(),
        month_label=f"{MONTH_NAMES[today.month - 1].capitalize()} {today.year}",
        weekday_names=WEEKDAY_NAMES,
        calendar_weeks=calendar_weeks,
        pending_count=len(pending_tasks),
        due_today_count=sum(
            task["due_date"] == today.isoformat() for task in pending_tasks
        ),
        overdue_count=sum(
            bool(task["due_date"]) and task["due_date"] < today.isoformat()
            for task in pending_tasks
        ),
        upcoming_count=sum(
            bool(task["due_date"])
            and today.isoformat() <= task["due_date"]
            <= (today + timedelta(days=7)).isoformat()
            for task in pending_tasks
        ),
    )


@main.route("/tasks/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        title = request.form.get("title", "")
        description = request.form.get("description", "")
        due_date = request.form.get("due_date", "")
        try:
            store.create_task(title, description, due_date)
        except ValueError as error:
            flash(str(error), "error")
            return render_template(
                "form.html",
                heading="Nueva tarea",
                action=url_for("main.create"),
                title=title,
                description=description,
                due_date=due_date,
            )
        flash("Tarea creada correctamente.", "success")
        return redirect(url_for("main.index"))

    return render_template(
        "form.html",
        heading="Nueva tarea",
        action=url_for("main.create"),
        title="",
        description="",
        due_date="",
    )


@main.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit(task_id: int):
    task = store.get_task(task_id)
    if task is None:
        abort(404)

    if request.method == "POST":
        title = request.form.get("title", "")
        description = request.form.get("description", "")
        due_date = request.form.get("due_date", "")
        try:
            store.update_task(task_id, title, description, due_date)
        except ValueError as error:
            flash(str(error), "error")
            return render_template(
                "form.html",
                heading="Editar tarea",
                action=url_for("main.edit", task_id=task_id),
                title=title,
                description=description,
                due_date=due_date,
            )
        flash("Tarea actualizada correctamente.", "success")
        return redirect(url_for("main.index"))

    return render_template(
        "form.html",
        heading="Editar tarea",
        action=url_for("main.edit", task_id=task_id),
        title=task["title"],
        description=task["description"],
        due_date=task["due_date"] or "",
    )


@main.post("/tasks/<int:task_id>/delete")
def delete(task_id: int):
    if not store.delete_task(task_id):
        abort(404)
    flash("Tarea eliminada correctamente.", "success")
    return redirect(url_for("main.index"))


@main.post("/tasks/<int:task_id>/toggle")
def toggle(task_id: int):
    if store.toggle_task(task_id) is None:
        abort(404)
    flash("Estado de la tarea actualizado.", "success")
    return redirect(url_for("main.index"))


@main.get("/health")
def health():
    return jsonify(status="ok")


@main.get("/carga")
def carga():
    started = time.perf_counter()
    result = 0.0
    iterations = 0
    while time.perf_counter() - started < 0.5:
        result += math.sqrt((iterations % 1000) + 1)
        iterations += 1

    return jsonify(
        status="ok",
        elapsed_seconds=round(time.perf_counter() - started, 3),
        iterations=iterations,
        result=round(result, 3),
    )
