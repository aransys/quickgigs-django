"""Tests for the seed_demo management command."""

from __future__ import annotations

from io import StringIO

import pytest
from django.core.management import call_command

from accounts.models import UserProfile
from gigs.models import Application, Gig


@pytest.mark.django_db
def test_seed_demo_creates_data_and_is_idempotent():
    call_command("seed_demo", stdout=StringIO())
    counts = (Gig.objects.count(), Application.objects.count(), UserProfile.objects.count())
    assert counts[0] > 0 and counts[1] > 0
    assert Gig.objects.filter(is_featured=True, featured_until__isnull=False).exists()
    assert UserProfile.objects.get(user__username="demo_employer").is_employer
    assert UserProfile.objects.get(user__username="demo_freelancer").is_freelancer

    call_command("seed_demo", stdout=StringIO())
    assert (
        Gig.objects.count(),
        Application.objects.count(),
        UserProfile.objects.count(),
    ) == counts
