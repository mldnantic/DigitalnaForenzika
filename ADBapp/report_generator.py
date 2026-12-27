import hashlib
from pathlib import Path
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from database import (
    get_session_details,
    get_session_artifacts
)


BASE_DIR = Path(__file__).resolve().parent
REPORTS_DIR = BASE_DIR / "reports"


def calculate_sha256(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def verify_artifact(artifact):
    file_path = Path(artifact["file_path"])

    if not file_path.is_file():
        return "MISSING", None

    try:
        calculated_hash = calculate_sha256(file_path)
    except OSError:
        return "UNREADABLE", None

    stored_hash = artifact["sha256"]

    if calculated_hash.lower() == stored_hash.lower():
        return "VERIFIED", calculated_hash

    return "MODIFIED", calculated_hash


def generate_report(session_id):
    session = get_session_details(session_id)

    if session is None:
        raise ValueError(
            f"Session {session_id} does not exist."
        )

    artifacts = get_session_artifacts(session_id)

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    report_path = (
        REPORTS_DIR
        / f"forensic_report_session_{session_id}_{timestamp}.pdf"
    )

    document = SimpleDocTemplate(
        str(report_path),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()
    story = []

    def safe(value):
        if value is None:
            return "N/A"
        return escape(str(value))

    def add_field(label, value):
        story.append(
            Paragraph(
                f"<b>{safe(label)}:</b> {safe(value)}",
                styles["Normal"]
            )
        )
        story.append(Spacer(1, 6))

    story.append(
        Paragraph(
            "ANDROID DIGITAL FORENSICS REPORT",
            styles["Title"]
        )
    )

    story.append(Spacer(1, 20))

    # Report information
    story.append(
        Paragraph("1. Report Information", styles["Heading2"])
    )

    add_field("Session ID", session["session_id"])
    add_field(
        "Report Generated",
        datetime.now().astimezone().isoformat()
    )

    story.append(Spacer(1, 15))

    # Device information
    story.append(
        Paragraph("2. Device Information", styles["Heading2"])
    )

    add_field("Serial Number", session["serial_number"])
    add_field("Manufacturer", session["manufacturer"])
    add_field("Brand", session["brand"])
    add_field("Model", session["model"])
    add_field("Android Version", session["android_version"])

    story.append(Spacer(1, 15))

    # Session information
    story.append(
        Paragraph("3. Forensic Session", styles["Heading2"])
    )

    add_field("Start Time", session["start_time"])
    add_field("End Time", session["end_time"])
    add_field("Status", session["status"])

    story.append(Spacer(1, 15))

    # Artifacts
    story.append(
        Paragraph("4. Collected Artifacts", styles["Heading2"])
    )

    add_field("Total Artifacts", len(artifacts))

    story.append(Spacer(1, 10))

    verification_results = []

    for artifact in artifacts:
        status, calculated_hash = verify_artifact(artifact)
        verification_results.append(status)

        story.append(
            Paragraph(
                f"Artifact #{artifact['id']}",
                styles["Heading3"]
            )
        )

        fields = [
            ("Type", artifact["artifact_type"]),
            ("File", artifact["file_path"]),
            ("Collection Time", artifact["collection_time"]),
            ("Stored SHA-256", artifact["sha256"]),
            ("Calculated SHA-256", calculated_hash),
            ("Integrity Status", status)
        ]

        for label, value in fields:
            story.append(
                Paragraph(
                    f"<b>{safe(label)}:</b> {safe(value)}",
                    styles["Normal"]
                )
            )
            story.append(Spacer(1, 5))

        story.append(Spacer(1, 12))

    # Integrity summary
    story.append(
        Paragraph(
            "5. Integrity Verification Summary",
            styles["Heading2"]
        )
    )

    verified = verification_results.count("VERIFIED")
    modified = verification_results.count("MODIFIED")
    missing = verification_results.count("MISSING")
    unreadable = verification_results.count("UNREADABLE")

    summary_data = [
        ["Status", "Count"],
        ["Verified", str(verified)],
        ["Modified", str(modified)],
        ["Missing", str(missing)],
        ["Unreadable", str(unreadable)]
    ]

    summary_table = Table(
        summary_data,
        colWidths=[250, 150]
    )

    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
        ])
    )

    story.append(summary_table)
    story.append(Spacer(1, 20))

    # Notes
    story.append(
        Paragraph("6. Notes", styles["Heading2"])
    )

    story.append(
        Paragraph(
            "SHA-256 verification confirms whether the "
            "current file contents match the hash values "
            "stored in the database. It does not independently "
            "prove the authenticity of the original device data.",
            styles["Normal"]
        )
    )

    document.build(story)

    return report_path