"""Fill an empty QuickGigs database with demo users, gigs and applications.

    python manage.py seed_demo
    python manage.py seed_demo --password "something-else"

Safe to re-run: existing demo users, gigs and applications are left alone,
so it never duplicates data or resets a password someone changed.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import UserProfile
from gigs.models import Application, Gig

User = get_user_model()

DEFAULT_PASSWORD = "quickgigs-demo"

EMPLOYERS = [
    {
        "username": "demo_employer",
        "first_name": "Dana",
        "last_name": "Employer",
        "company_name": "Northwind Studio",
        "bio": "Small product studio in Leeds. We hire freelancers for short projects.",
    },
    {
        "username": "brightside_shop",
        "first_name": "Sam",
        "last_name": "Patel",
        "company_name": "Brightside Shop",
        "bio": "Independent online shop selling homeware.",
    },
]

FREELANCERS = [
    {
        "username": "demo_freelancer",
        "first_name": "Alex",
        "last_name": "Freelancer",
        "skills": "Python, Django, JavaScript, Tailwind",
        "hourly_rate": Decimal("35.00"),
        "bio": "Full-stack developer who likes small, well-scoped projects.",
    },
    {
        "username": "maya_designs",
        "first_name": "Maya",
        "last_name": "Okafor",
        "skills": "Figma, Branding, Illustration",
        "hourly_rate": Decimal("40.00"),
        "bio": "Brand and UI designer.",
    },
]

# (employer username, title, category, budget, location, days until deadline, featured)
GIGS = [
    (
        "demo_employer",
        "Build a marketing landing page",
        Gig.Category.WEB_DEV,
        "650",
        "Remote",
        21,
        True,
    ),
    (
        "demo_employer",
        "Fix layout bugs in our Django admin",
        Gig.Category.WEB_DEV,
        "200",
        "Remote",
        7,
        False,
    ),
    (
        "demo_employer",
        "Write five blog posts about remote work",
        Gig.Category.WRITING,
        "300",
        "Remote",
        30,
        False,
    ),
    (
        "demo_employer",
        "Edit a 3-minute product video",
        Gig.Category.VIDEO_EDITING,
        "250",
        "Leeds",
        14,
        False,
    ),
    (
        "brightside_shop",
        "Design a new logo and colour palette",
        Gig.Category.DESIGN,
        "450",
        "Remote",
        28,
        True,
    ),
    (
        "brightside_shop",
        "Set up Instagram ads for a spring sale",
        Gig.Category.MARKETING,
        "350",
        "Manchester",
        10,
        False,
    ),
    (
        "brightside_shop",
        "Enter 400 products into our new shop",
        Gig.Category.DATA_ENTRY,
        "180",
        "Remote",
        None,
        False,
    ),
    (
        "brightside_shop",
        "Translate product pages into Spanish",
        Gig.Category.TRANSLATION,
        "400",
        "Remote",
        35,
        False,
    ),
]

DESCRIPTIONS = {
    Gig.Category.WEB_DEV: (
        "We need a developer to deliver this within the deadline. Clean, responsive "
        "markup, good performance and a short handover note are a must."
    ),
    Gig.Category.WRITING: (
        "Friendly, practical writing for a general audience. We'll share outlines and "
        "our style guide; you handle research and drafts."
    ),
    Gig.Category.VIDEO_EDITING: (
        "Raw footage is ready. We need cuts, captions, simple titles and background music."
    ),
    Gig.Category.DESIGN: (
        "Looking for a fresh, modern identity. Please share a portfolio with similar work."
    ),
    Gig.Category.MARKETING: (
        "Plan, set up and monitor a small paid campaign, then report on results."
    ),
    Gig.Category.DATA_ENTRY: (
        "Copy product names, prices and descriptions from a spreadsheet into the shop admin."
    ),
    Gig.Category.TRANSLATION: (
        "Native-level Spanish required. Around 6,000 words across 20 product pages."
    ),
}

# (freelancer username, gig title, status)
APPLICATIONS = [
    ("demo_freelancer", "Build a marketing landing page", Application.Status.PENDING),
    ("demo_freelancer", "Fix layout bugs in our Django admin", Application.Status.ACCEPTED),
    ("maya_designs", "Design a new logo and colour palette", Application.Status.REVIEWED),
    ("maya_designs", "Build a marketing landing page", Application.Status.PENDING),
]


class Command(BaseCommand):
    help = "Create demo users, gigs and applications. Safe to re-run."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default=DEFAULT_PASSWORD,
            help=f"Password for newly created demo users (default: {DEFAULT_PASSWORD}).",
        )

    @transaction.atomic
    def handle(self, *args, password: str, **options):
        users = {}
        for data in EMPLOYERS:
            users[data["username"]] = self._user(data, UserProfile.Role.EMPLOYER, password)
        for data in FREELANCERS:
            users[data["username"]] = self._user(data, UserProfile.Role.FREELANCER, password)

        today = timezone.localdate()
        gigs = {}
        for employer, title, category, budget, location, days, featured in GIGS:
            gig, created = Gig.objects.get_or_create(
                employer=users[employer],
                title=title,
                defaults={
                    "description": DESCRIPTIONS[category],
                    "category": category,
                    "budget": Decimal(budget),
                    "location": location,
                    "deadline": today + timedelta(days=days) if days else None,
                },
            )
            if created and featured:
                gig.mark_featured()
            gigs[title] = gig

        for username, title, status in APPLICATIONS:
            Application.objects.get_or_create(
                gig=gigs[title],
                applicant=users[username],
                defaults={
                    "status": status,
                    "cover_letter": (
                        "Hi! I've done several projects like this and can start this week. "
                        "Happy to share examples and talk through how I'd approach it."
                    ),
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data ready: {len(users)} users, {len(gigs)} gigs. "
                f"Log in as demo_employer or demo_freelancer "
                f"(password for new users: {password})."
            )
        )

    def _user(self, data: dict, role: str, password: str):
        user, created = User.objects.get_or_create(
            username=data["username"],
            defaults={
                "first_name": data["first_name"],
                "last_name": data["last_name"],
                "email": f"{data['username']}@example.com",
            },
        )
        if created:
            user.set_password(password)
            user.save(update_fields=["password"])
            profile = user.userprofile
            profile.user_type = role
            for field in ("company_name", "skills", "hourly_rate", "bio"):
                if field in data:
                    setattr(profile, field, data[field])
            profile.save()
        return user
