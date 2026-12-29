from io import BytesIO
from html import escape

from flask import (
    Blueprint,
    request,
    jsonify,
    Response,
    current_app,
    send_file,
)
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from models import db, Project, Review, Finding
from services import ai
from services.analysis import analyse, score
from services.github_import import import_repository

reviews = Blueprint("reviews", __name__)

FIELDS = (
    "severity",
    "issue",
    "explanation",
    "suggestion",
    "file_name",
    "line_number",
)


def mine():
    return Review.query.join(Project).filter(
        Project.user_id == int(get_jwt_identity())
    )


def to_dict(r, full=False):
    data = {
        "id": r.id,
        "name": r.project.project_name,
        "score": r.review_score,
        "summary": r.summary,
        "created_at": r.created_at.isoformat(),
    }

    if full:
        data.update(
            details=r.details,
            findings=[
                {key: getattr(f, key) for key in FIELDS}
                for f in r.findings
            ],
        )

    return data


def read_files():
    files = {}

    code = request.form.get("code", "").strip()

    if code:
        filename = secure_filename(
            request.form.get("filename", "")
        ) or "snippet.py"

        files[filename] = code

    for upload in request.files.getlist("files"):
        name = secure_filename(upload.filename or "")

        if name.lower().endswith((".py", ".js", ".jsx", ".java")):
            files[name] = upload.read().decode(
                "utf-8",
                errors="replace",
            )

    return files


@reviews.post("")
@jwt_required()
def create():
    github_url = request.form.get("github_url", "").strip()

    if github_url:
        try:
            files = import_repository(github_url)
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
    else:
        files = read_files()

    if not files or len(files) > 10:
        return jsonify(
            error="Add 1 to 10 Python, JavaScript, or Java files, or paste code"
        ), 400

    found, metrics = analyse(files)

    result_score = score(found)
    summary = "Static analysis only."
    docs = ""

    result_score = score(found)

    try:
        result = ai.review(files)

        if result:
            summary = result.get("summary", "")
            docs = result.get("documentation", "")

            found += [
                {key: finding.get(key) for key in FIELDS}
                for finding in result.get("findings", [])
            ]

            ai_score = int(result["score"])

            result_score = (
                ai_score
                if result_score is None
                else (result_score + ai_score) // 2
            )

    except Exception  as exc:
        current_app.logger.exception("AI review failed")
        current_app.logger.error(
            "AI ERROR DETAILS: %s",
            getattr(exc, "body", str(exc))
        )
        summary = "AI review failed. Static results are shown."

    for finding in found:
        finding["severity"] = (
            str(finding.get("severity") or "low").lower()[:10]
        )

        if not isinstance(finding.get("line_number"), int):
            finding["line_number"] = None

        if github_url:
            repository_name = github_url.rstrip("/").split("/")[-1]
            if repository_name.endswith(".git"):
                repository_name = repository_name[:-4]
        else:
            repository_name = next(iter(files))

        project = Project(
            user_id=int(get_jwt_identity()),
            project_name=(
                request.form.get("project_name")
                or repository_name
            )[:120],
            upload_type=(
                "github" if github_url
                else "upload" if request.files
                else "paste"
            ),
        )

    review = Review(
        project=project,
        review_score=result_score,
        summary=summary,
        details={
            "metrics": metrics,
            "documentation": docs,
        },
        findings=[
            Finding(**finding)
            for finding in found
        ],
    )

    db.session.add(review)
    db.session.commit()

    return jsonify(to_dict(review, True)), 201


@reviews.get("")
@jwt_required()
def index():
    query = mine()

    if q := request.args.get("q"):
        query = query.filter(
            Project.project_name.ilike(f"%{q}%")
        )

    if (low := request.args.get("min_score", type=int)) is not None:
        query = query.filter(
            Review.review_score >= low
        )

    return jsonify([
        to_dict(review)
        for review in query.order_by(Review.id.desc())
    ])


@reviews.route("/<int:rid>", methods=["GET", "DELETE"])
@jwt_required()
def one(rid):
    review = mine().filter(
        Review.id == rid
    ).first_or_404()

    if request.method == "DELETE":
        db.session.delete(review)
        db.session.commit()
        return "", 204

    return jsonify(to_dict(review, True))


# PROJECT COMPARISON
@reviews.get("/compare")
@jwt_required()
def compare():
    first_id = request.args.get("first_id", type=int)
    second_id = request.args.get("second_id", type=int)

    if not first_id or not second_id:
        return jsonify(
            error="Please select two reviews to compare."
        ), 400

    if first_id == second_id:
        return jsonify(
            error="Please select two different reviews."
        ), 400

    selected_reviews = mine().filter(
        Review.id.in_([first_id, second_id])
    ).all()

    review_map = {
        review.id: review
        for review in selected_reviews
    }

    first = review_map.get(first_id)
    second = review_map.get(second_id)

    if not first or not second:
        return jsonify(
            error="One or both reviews were not found."
        ), 404

    def comparison_data(review):
        findings = review.findings

        return {
            "id": review.id,
            "project_name": review.project.project_name,
            "score": review.review_score,
            "summary": review.summary,
            "created_at": review.created_at.isoformat(),

            "metrics": (
                (review.details or {}).get("metrics", {})
            ),

            "findings": {
                "high": sum(
                    1 for f in findings
                    if (f.severity or "").lower() == "high"
                ),
                "medium": sum(
                    1 for f in findings
                    if (f.severity or "").lower() == "medium"
                ),
                "low": sum(
                    1 for f in findings
                    if (f.severity or "").lower() == "low"
                ),
                "total": len(findings)
            }
        }

    return jsonify({
        "first": comparison_data(first),
        "second": comparison_data(second)
    }), 200



# EXISTING MARKDOWN EXPORT
@reviews.get("/<int:rid>/export")
@jwt_required()
def export(rid):
    review = mine().filter(
        Review.id == rid
    ).first_or_404()

    lines = [
        f"# {review.project.project_name}",
        f"Score: {review.review_score}",
        review.summary or "",
        "## Findings",
    ]

    for finding in review.findings:
        lines.append(
            f"- **{finding.severity}** "
            f"{finding.file_name}:{finding.line_number} "
            f"{finding.issue} {finding.suggestion or ''}"
        )

    lines += [
        "## Documentation",
        (review.details or {}).get("documentation", ""),
    ]

    return Response(
        "\n".join(lines),
        mimetype="text/markdown",
        headers={
            "Content-Disposition": 'attachment; filename="review.md"'
        },
    )


# NEW HTML EXPORT
@reviews.get("/<int:rid>/export/html")
@jwt_required()
def export_html(rid):
    review = mine().filter(
        Review.id == rid
    ).first_or_404()

    findings_html = ""

    for finding in review.findings:
        severity = escape(finding.severity or "low")

        findings_html += f"""
        <div class="finding">
            <h3>{severity.upper()}: {escape(finding.issue or "")}</h3>
            <p><b>File:</b> {escape(finding.file_name or "")}</p>
            <p><b>Line:</b> {finding.line_number or "N/A"}</p>
            <p>{escape(finding.explanation or "")}</p>
            <p><b>Suggestion:</b> {escape(finding.suggestion or "")}</p>
        </div>
        """

    metrics = (review.details or {}).get("metrics", {})

    metrics_html = ""

    for filename, values in metrics.items():
        metrics_html += f"<h3>{escape(filename)}</h3><ul>"

        for key, value in values.items():
            metrics_html += (
                f"<li>{escape(key.replace('_', ' ').title())}: "
                f"{escape(str(value))}</li>"
            )

        metrics_html += "</ul>"

    documentation = escape(
        (review.details or {}).get("documentation", "")
    )

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Code Review Report</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 900px;
                margin: 40px auto;
                padding: 20px;
                color: #222;
                background: #f5f7fa;
            }}
            h1, h2 {{
                color: #243b70;
            }}
            .card {{
                background: white;
                padding: 20px;
                margin: 15px 0;
                border-radius: 8px;
            }}
            .finding {{
                background: white;
                border-left: 5px solid #d97706;
                padding: 15px;
                margin: 15px 0;
            }}
            pre {{
                white-space: pre-wrap;
                overflow-wrap: anywhere;
            }}
        </style>
    </head>
    <body>
        <h1>AI Code Review Assistant</h1>

        <div class="card">
            <h2>{escape(review.project.project_name)}</h2>
            <h3>Score: {review.review_score if review.review_score is not None else "Not scored"}</h3>
            <p>{escape(review.summary or "")}</p>
            <p>Created: {escape(review.created_at.isoformat())}</p>
        </div>

        <div class="card">
            <h2>Code Metrics</h2>
            {metrics_html}
        </div>

        <div class="card">
            <h2>Findings</h2>
            {findings_html or "<p>No findings detected.</p>"}
        </div>

        <div class="card">
            <h2>Documentation</h2>
            <pre>{documentation}</pre>
        </div>
    </body>
    </html>
    """

    return Response(
        html,
        mimetype="text/html",
        headers={
            "Content-Disposition": 'attachment; filename="review.html"'
        },
    )


# NEW PDF EXPORT
@reviews.get("/<int:rid>/export/pdf")
@jwt_required()
def export_pdf(rid):
    review = mine().filter(
        Review.id == rid
    ).first_or_404()

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#243b70"),
    )

    story = []

    story.append(
        Paragraph("AI Code Review Assistant", title_style)
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            escape(review.project.project_name),
            styles["Heading1"],
        )
    )

    score_text = (
        str(review.review_score)
        if review.review_score is not None
        else "Not scored"
    )

    story.append(
        Paragraph(f"<b>Code Quality Score:</b> {score_text}/100", styles["Normal"])
    )

    story.append(Spacer(1, 10))

    story.append(
        Paragraph("Review Summary", styles["Heading2"])
    )

    story.append(
        Paragraph(
            escape(review.summary or "No summary available."),
            styles["BodyText"],
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        Paragraph("Code Metrics", styles["Heading2"])
    )

    metrics = (review.details or {}).get("metrics", {})

    for filename, values in metrics.items():
        story.append(
            Paragraph(escape(filename), styles["Heading3"])
        )

        table_data = [["Metric", "Value"]]

        for key, value in values.items():
            table_data.append([
                key.replace("_", " ").title(),
                str(value),
            ])

        table = Table(
            table_data,
            colWidths=[75 * mm, 75 * mm],
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#243b70")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7),
        ]))

        story.append(table)
        story.append(Spacer(1, 12))

    story.append(
        Paragraph("Code Review Findings", styles["Heading2"])
    )

    if not review.findings:
        story.append(
            Paragraph("No findings detected.", styles["BodyText"])
        )

    for finding in review.findings:
        story.append(
            Paragraph(
                f"<b>{escape(finding.severity or 'low').upper()}: "
                f"{escape(finding.issue or '')}</b>",
                styles["BodyText"],
            )
        )

        story.append(
            Paragraph(
                f"File: {escape(finding.file_name or '')} | "
                f"Line: {finding.line_number or 'N/A'}",
                styles["Normal"],
            )
        )

        story.append(
            Paragraph(
                escape(finding.explanation or ""),
                styles["BodyText"],
            )
        )

        story.append(
            Paragraph(
                f"<b>Suggestion:</b> {escape(finding.suggestion or '')}",
                styles["BodyText"],
            )
        )

        story.append(Spacer(1, 10))

    documentation = (
        (review.details or {}).get("documentation", "")
    )

    if documentation:
        story.append(
            Paragraph("Generated Documentation", styles["Heading2"])
        )

        for line in documentation.splitlines():
            if line.strip():
                story.append(
                    Paragraph(
                        escape(line),
                        styles["BodyText"],
                    )
                )

    document.build(story)

    buffer.seek(0)

    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="review.pdf",
    )