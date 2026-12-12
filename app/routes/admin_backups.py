"""Admin routes for content backups and restore."""

import json

from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from app import backup
from app.db import get_db_connection
from app.routes.admin import _csrf_rejected, _valid_csrf_token, admin_required

admin_backups_bp = Blueprint("admin_backups", __name__, url_prefix="/admin/backups")


def _render_page(
    cursor, errors=None, status=200, restore_diff=None, restore_target=None
):
    rows = backup.list_backups(cursor)
    return render_template(
        "admin_backups.html",
        backups=rows,
        errors=errors or [],
        restore_diff=restore_diff,
        restore_target=restore_target,
        retention=backup.DEFAULT_RETENTION,
        active_page="backups",
    ), status


@admin_backups_bp.get("")
@admin_backups_bp.get("/")
@admin_required
def backup_list():
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            return _render_page(cur)
    except Exception:
        current_app.logger.exception("Backup list could not load.")
        return render_template("error.html"), 503


@admin_backups_bp.post("/new")
@admin_required
def backup_new():
    if not _valid_csrf_token():
        return _csrf_rejected()
    label = (request.form.get("label") or "").strip()[:120]
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            backup_id, _, counts = backup.create_backup(
                cur, reason="manual", label=label
            )
        flash(
            f"Backup #{backup_id} created: {counts['questions']} questions, "
            f"{counts['quizzes']} quizzes, {counts['modules']} modules.",
            "success",
        )
        return redirect(url_for("admin_backups.backup_list"))
    except Exception:
        current_app.logger.exception("Backup could not be created.")
        return render_template("error.html"), 503


@admin_backups_bp.get("/<int:backup_id>/download")
@admin_required
def backup_download(backup_id):
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            row = backup.load_backup(cur, backup_id)
        if row is None:
            return "Backup not found", 404
        payload = row["payload"]
        if isinstance(payload, str):
            payload = json.loads(payload)
        body = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        return Response(
            body,
            mimetype="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="securelearn-backup-{backup_id}.json"',
            },
        )
    except Exception:
        current_app.logger.exception("Backup download failed.")
        return render_template("error.html"), 503


@admin_backups_bp.post("/<int:backup_id>/restore")
@admin_required
def backup_restore(backup_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            row = backup.load_backup(cur, backup_id)
            if row is None:
                return "Backup not found", 404
            payload, errors = backup.validate_payload(row["payload"])
            if errors:
                return _render_page(cur, errors=errors[:25], status=400)
            if request.form.get("confirm") != "restore":
                diff = backup.diff_payload(cur, payload)
                return _render_page(
                    cur,
                    restore_diff=diff,
                    restore_target={
                        "id": backup_id,
                        "label": row["label"],
                        "created_at": row["created_at"],
                    },
                )
            # Always snapshot current content before applying a restore.
            safety_id, _, _ = backup.create_backup(
                cur,
                reason="pre_restore",
                label=f"Automatic backup before restoring #{backup_id}",
            )
            summary = backup.restore_payload(cur, payload)
        flash(
            "Restore finished. Questions: "
            f"{summary['questions_inserted']} added, {summary['questions_updated']} updated. "
            f"Quizzes: {summary['quizzes_inserted']} added, {summary['quizzes_updated']} updated. "
            f"Categories: {summary['categories_inserted']} added, "
            f"{summary['categories_updated']} updated. Modules: "
            f"{summary['modules_inserted']} added, {summary['modules_updated']} updated. "
            f"Automatic safety backup: #{safety_id}.",
            "success",
        )
        return redirect(url_for("admin_backups.backup_list"))
    except Exception:
        current_app.logger.exception("Restore failed.")
        return render_template("error.html"), 503


@admin_backups_bp.post("/<int:backup_id>/delete")
@admin_required
def backup_delete(backup_id):
    if not _valid_csrf_token():
        return _csrf_rejected()
    if request.form.get("confirm") != "delete":
        flash("Deleting a backup needs the confirmation checkbox.", "error")
        return redirect(url_for("admin_backups.backup_list"))
    try:
        with get_db_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "DELETE FROM content_backups WHERE id=%s RETURNING id", (backup_id,)
            )
            deleted = cur.fetchone()
        if deleted is None:
            flash(f"Backup #{backup_id} was not found.", "error")
        else:
            flash(f"Backup #{backup_id} deleted.", "success")
        return redirect(url_for("admin_backups.backup_list"))
    except Exception:
        current_app.logger.exception("Backup could not be deleted.")
        return render_template("error.html"), 503
