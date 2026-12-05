from __future__ import annotations

import argparse
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.models.identity import Permission, Role, RolePermission, User, UserRole
from app.models.public_content import (
    CaseStudy,
    CaseStudySource,
    EducationTopic,
    HomeStat,
    Resource,
    SafetyGuide,
)
from app.models.system import SystemSetting
from app.security.crypto import encrypt_field, hash_password

PERMISSIONS = [
    ("incident.read", "Read assigned/authorized incident records"),
    ("incident.manage", "Change incident workflow status and assignment"),
    ("incident.contact.reveal", "Reveal encrypted reporter contact details; every reveal audited"),
    ("evidence.read", "View evidence metadata and authorized file previews"),
    ("evidence.export", "Generate/download evidence reports and authorized files"),
    ("content.read_restricted", "Read restricted collected content"),
    ("account.read", "Read platform-account metadata (not a real-world identity)"),
    ("classification.read", "Read AI classification output and limitations"),
    ("review.manage", "Claim, release and submit human reviews"),
    ("collection.manage", "Create/cancel scoped collection jobs"),
    ("audit.read", "Read audit log and integrity verification results"),
    ("settings.manage", "Manage system settings and feature flags"),
    ("user.manage", "Invite, deactivate and manage staff accounts"),
    ("role.manage", "Manage role grants and permission assignments"),
    ("cms.manage", "Manage public educational content"),
    ("case_study.manage", "Manage case studies and sources"),
    ("resource.manage", "Manage support resources"),
    ("retention.manage", "Manage deletion requests and retention operations"),
    ("report.manage", "Generate and verify evidence reports"),
]

INVESTIGATOR_PERMS = {
    "incident.read",
    "incident.manage",
    "evidence.read",
    "evidence.export",
    "content.read_restricted",
    "account.read",
    "classification.read",
    "review.manage",
    "collection.manage",
    "report.manage",
}

DEMO_ADMIN_TOTP_SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
DEMO_INVESTIGATOR_TOTP_SECRET = "KRSXG5CTMVRXEZLUKRSXG5CTMVRXEZLU"


def seed_rbac_and_users(db: Session) -> None:
    perm_map: dict[str, Permission] = {}
    for key, desc in PERMISSIONS:
        perm = db.scalar(select(Permission).where(Permission.key == key))
        if perm is None:
            perm = Permission(key=key, description=desc)
            db.add(perm)
            db.flush()
        perm_map[key] = perm

    admin_role = db.scalar(select(Role).where(Role.key == "admin"))
    if admin_role is None:
        admin_role = Role(key="admin", name="Administrator", description="Full platform administration", is_system=True)
        db.add(admin_role)
        db.flush()

    inv_role = db.scalar(select(Role).where(Role.key == "investigator"))
    if inv_role is None:
        inv_role = Role(key="investigator", name="Investigator", description="Evidence review and collection", is_system=True)
        db.add(inv_role)
        db.flush()

    member_role = db.scalar(select(Role).where(Role.key == "member"))
    if member_role is None:
        member_role = Role(key="member", name="Registered Member", description="Self-registered SafeVoice user", is_system=True)
        db.add(member_role)
        db.flush()

    for key, perm in perm_map.items():
        if not db.scalar(select(RolePermission).where(RolePermission.role_id == admin_role.id, RolePermission.permission_id == perm.id)):
            db.add(RolePermission(role_id=admin_role.id, permission_id=perm.id))
        if key in INVESTIGATOR_PERMS:
            if not db.scalar(select(RolePermission).where(RolePermission.role_id == inv_role.id, RolePermission.permission_id == perm.id)):
                db.add(RolePermission(role_id=inv_role.id, permission_id=perm.id))
        if key in {"evidence.read", "evidence.export", "incident.read"}:
            if not db.scalar(select(RolePermission).where(RolePermission.role_id == member_role.id, RolePermission.permission_id == perm.id)):
                db.add(RolePermission(role_id=member_role.id, permission_id=perm.id))

    settings = get_settings()
    admin_user = db.scalar(select(User).where(User.email_norm == settings.seed_admin_email.lower()))
    if admin_user is None:
        admin_user = User(
            email_norm=settings.seed_admin_email.lower(),
            display_name="SafeVoice Admin",
            password_hash=hash_password(settings.seed_admin_password),
            is_active=True,
            email_verified=True,
            onboarding_completed=True,
            mfa_enabled=True,
            mfa_secret_enc=encrypt_field(DEMO_ADMIN_TOTP_SECRET),
        )
        db.add(admin_user)
        db.flush()
        db.add(UserRole(user_id=admin_user.id, role_id=admin_role.id))

    inv_email = "investigator@example.org"
    inv_user = db.scalar(select(User).where(User.email_norm == inv_email))
    if inv_user is None:
        inv_user = User(
            email_norm=inv_email,
            display_name="SafeVoice Investigator",
            password_hash=hash_password("SafeVoiceInv!2026"),
            is_active=True,
            email_verified=True,
            onboarding_completed=True,
            mfa_enabled=True,
            mfa_secret_enc=encrypt_field(DEMO_INVESTIGATOR_TOTP_SECRET),
        )
        db.add(inv_user)
        db.flush()
        db.add(UserRole(user_id=inv_user.id, role_id=inv_role.id))

    defaults = {
        "x_connector_enabled": {"enabled": False},
        "llm_enabled_restricted": {"enabled": False},
        "external_archive_enabled": {"enabled": False},
        "demo_mode_visible": {"enabled": True},
        "abuse_threshold": {"value": 0.5},
    }
    for k, val in defaults.items():
        if db.get(SystemSetting, k) is None:
            db.add(SystemSetting(key=k, value_json=val))
    db.commit()


def seed_public_content(db: Session) -> None:
    now = datetime.now(timezone.utc)
    topics = [
        ("cyberstalking", "Cyberstalking & Location Tracking", "Persistent digital monitoring, tracking, or unwanted surveillance."),
        ("sextortion", "Sextortion & Blackmail", "Coercion or threats to share intimate images or private information."),
        ("non_consensual_images", "Non-Consensual Intimate Images", "Sharing or threatening to share intimate media without consent."),
        ("doxxing", "Doxxing & Private Info Exposure", "Publishing home addresses, phone numbers, or workplace details to intimidate."),
        ("targeted_harassment", "Coordinated & Targeted Harassment", "Organized pile-ons, brigading, and repeated hostile messaging."),
        ("gender_hate", "Gendered Hate Speech", "Dehumanizing language or calls for exclusion targeting women."),
        ("impersonation", "Impersonation & Fake Accounts", "Creating fraudulent profiles to deceive, defame, or harass."),
        ("deepfakes", "Synthetic & Manipulated Media", "AI-altered images, audio, or video used to demean or coerce."),
        ("threats", "Online Threats & Intimidation", "Direct or veiled threats of physical, sexual, or psychological harm."),
        ("workplace_abuse", "Digital Harassment of Public Figures", "Gendered attacks aimed at silencing journalists, activists, and leaders."),
    ]
    for key, title, summary in topics:
        if db.scalar(select(EducationTopic).where(EducationTopic.topic_key == key)) is None:
            db.add(
                EducationTopic(
                    topic_key=key,
                    slug=key.replace("_", "-"),
                    title=title,
                    summary=summary,
                    body_sections={
                        "definition": summary,
                        "explanation": f"{title} is a recognized form of technology-facilitated gender-based violence (TFGBV).",
                        "how_it_happens": "Perpetrators often use public comments, direct messages, or reposted media.",
                        "examples": ["Illustrative example: repeated unwanted messages after a user asks for contact to stop."],
                        "warning_signs": ["Repeated unwanted contact across accounts", "References to offline locations"],
                        "potential_consequences": ["Emotional distress", "Self-censorship", "Safety risks"],
                        "what_you_can_do": ["Document evidence safely", "Review privacy settings", "Reach out to support"],
                        "how_to_preserve_evidence": "Use SafeVoice Live Capture or save unedited screenshots with timestamps and URLs.",
                        "where_to_get_help": "Contact verified support organizations in the Support Directory.",
                    },
                    content_warning="Contains discussion of online harassment patterns." if key in {"sextortion", "non_consensual_images", "threats"} else None,
                    sources=[{"title": "UN Women TFGBV Brief", "publisher": "UN Women", "accessed_date": "2026-11-15"}],
                    locale="en",
                    status="PUBLISHED",
                    last_reviewed_at=now,
                    published_at=now,
                )
            )

    guides = [
        ("preserving_evidence", "Preserving Digital Evidence Safely", "general"),
        ("securing_accounts", "Locking Down Account Security & 2FA", "general"),
        ("facebook_privacy", "Facebook Privacy & Blocking Controls", "facebook"),
        ("telegram_safety", "Telegram Privacy, Phone Number & Group Controls", "telegram"),
        ("tiktok_safety", "TikTok Comment Filters & Account Privacy", "tiktok"),
        ("instagram_safety", "Instagram Hidden Words & Restricted Accounts", "instagram"),
        ("youtube_safety", "YouTube Comment Moderation & Channel Blocking", "youtube"),
        ("x_safety", "X (Twitter) Mute, Block & Reply Controls", "x"),
        ("device_hygiene", "Checking Devices for Unauthorized Access", "general"),
        ("shared_device_safety", "Staying Safe on Shared Devices", "general"),
    ]
    for key, title, platform in guides:
        if db.scalar(select(SafetyGuide).where(SafetyGuide.guide_key == key)) is None:
            db.add(
                SafetyGuide(
                    guide_key=key,
                    slug=key.replace("_", "-"),
                    title=title,
                    platform=platform,
                    steps=[
                        {"step": 1, "title": "Review current settings", "detail": f"Open {title} settings and audit who can message or tag you."},
                        {"step": 2, "title": "Enable two-factor authentication", "detail": "Use an authenticator app rather than SMS where possible."},
                        {"step": 3, "title": "Preserve evidence before blocking", "detail": "Record or capture visible URLs, timestamps, and account handles."},
                    ],
                    sources=[{"title": "Digital Safety Reference", "publisher": "SafeVoice Editorial", "accessed_date": "2026-11-15"}],
                    locale="en",
                    status="PUBLISHED",
                    last_reviewed_at=now,
                    published_at=now,
                )
            )

    cases = [
        (
            "ethiopia-online-abuse-pattern",
            "Normalized Gendered Abuse Against Ethiopian Women Online",
            "Ethiopia",
            "RESEARCH_PATTERN",
            ["GENDER_HATE", "MISOGYNISTIC_ABUSE"],
            ["facebook", "tiktok", "telegram"],
        ),
        (
            "coordinated-harassment-journalists",
            "Coordinated Pile-Ons Targeting Women Journalists",
            "Ethiopia",
            "RESEARCH_PATTERN",
            ["TARGETED_HARASSMENT", "THREAT_INTIMIDATION"],
            ["x", "facebook"],
        ),
        (
            "image-based-coercion-pattern",
            "Non-Consensual Image Threats & Financial Coercion",
            "Africa",
            "DOCUMENTED_CASE",
            ["SEXUAL_HARASSMENT", "THREAT_INTIMIDATION"],
            ["telegram", "instagram"],
        ),
        (
            "impersonation-reputation-harm",
            "Fraudulent Impersonation Profiles Targeting Public Advocates",
            "International",
            "DOCUMENTED_CASE",
            ["TARGETED_HARASSMENT", "MISOGYNISTIC_ABUSE"],
            ["youtube", "tiktok"],
        ),
    ]
    for slug, title, country, kind, types, plats in cases:
        if db.scalar(select(CaseStudy).where(CaseStudy.slug == slug)) is None:
            cs = CaseStudy(
                slug=slug,
                title=title,
                country=country,
                case_kind=kind,
                background_md="Published research and documented reporting highlight systemic online abuse patterns.",
                what_happened_md="Documented facts: Coordinated accounts posted gendered insults and intimidation across public threads [1].",
                tfgbv_types=types,
                platforms=plats,
                impact_md="Targets reported anxiety, reduced public participation, and withdrawal from online spaces.",
                response_outcome_md="Platform reporting responses varied; community support and evidence documentation aided escalation.",
                lessons_md="Our interpretation: Structured evidence preservation and human-reviewed context are essential.",
                prevention_md="Use proactive privacy controls, MFA, and verified support networks.",
                fact_check_status="VERIFIED",
                sources=[{"title": "CIR No Safe Scroll Report", "publisher": "Centre for Information Resilience", "accessed_date": "2026-11-15"}],
                locale="en",
                status="PUBLISHED",
                last_reviewed_at=now,
                published_at=now,
            )
            db.add(cs)
            db.flush()
            db.add(
                CaseStudySource(
                    case_study_id=cs.id,
                    publisher="Centre for Information Resilience",
                    title="No Safe Scroll: Online Abuse of Ethiopian Women",
                    source_url="https://www.info-res.org/",
                    published_date="2025-04-01",
                    accessed_date="2026-11-15",
                    source_type="RESEARCH_REPORT",
                    notes="Publicly published research findings",
                )
            )

    resources = [
        ("ethiopia-police-991", "Ethiopian Federal Police Emergency", "24/7 emergency law enforcement response.", "emergency", "Nationwide", "991", None, True),
        ("ewla-legal-aid", "Ethiopian Women Lawyers Association (EWLA)", "Free legal aid and counseling for women facing violence.", "legal_aid", "Addis Ababa & Regional", "+251115508775", "https://ewla-et.org", False),
        ("setaweet-support", "Setaweet", "Feminist advocacy and survivor-centered support referrals.", "psychosocial", "Addis Ababa", None, "https://setaweet.com", False),
    ]
    for key, name, desc, rtype, area, phone, web, emerg in resources:
        if db.scalar(select(Resource).where(Resource.resource_key == key)) is None:
            db.add(
                Resource(
                    resource_key=key,
                    name=name,
                    description=desc,
                    resource_type=rtype,
                    area=area,
                    phone_public=phone,
                    website_url=web,
                    availability_notes="Verified public helpline / organization contact.",
                    verified_at=now,
                    verification_source="Official organization directory",
                    emergency_priority=emerg,
                    locale="en",
                    status="PUBLISHED",
                )
            )

    stats = [
        ("cir_comments_analyzed", "Comments analyzed in Ethiopia TFGBV study", "17,082", "comments", "https://www.info-res.org/", "Centre for Information Resilience", "2025-04-01", "2026-11-15"),
        ("un_women_tfgbv", "Global prevalence of online violence against women", "38%", "surveyed", "https://www.unwomen.org/", "UN Women", "2024-11-25", "2026-11-15"),
        ("lexicon_terms", "Multilingual harassment lexicon terms tracked", "2,058", "terms", "https://www.info-res.org/", "Centre for Information Resilience", "2025-04-01", "2026-11-15"),
    ]
    for key, label, val, unit, url, pub, sdate, adate in stats:
        if db.scalar(select(HomeStat).where(HomeStat.stat_key == key)) is None:
            db.add(
                HomeStat(
                    stat_key=key,
                    label=label,
                    value=val,
                    unit=unit,
                    source_url=url,
                    source_publisher=pub,
                    source_date=sdate,
                    accessed_date=adate,
                    is_active=True,
                )
            )
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed SafeVoice database")
    parser.add_argument("--rbac", action="store_true", default=True)
    parser.add_argument("--content", action="store_true", default=True)
    args = parser.parse_args()
    with SessionLocal() as db:
        if args.rbac:
            seed_rbac_and_users(db)
        if args.content:
            seed_public_content(db)
    print("Database seeded successfully.")


if __name__ == "__main__":
    main()
