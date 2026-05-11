"""
Tests for get_alias_recipient_name() in alias_utils.py

Covers:
1. Alias with no display name and no custom domain → uses alias email
2. Alias with a display name → uses alias name formatted in From header
3. Alias with display name on a custom domain that has a default name → alias name wins
4. Alias with no display name on a custom domain that has no default name → uses alias email
5. Alias with no display name on a custom domain that has a default name → uses domain name
"""

from app.alias_utils import get_alias_recipient_name
from app.db import Session
from app.email_utils import sl_formataddr
from app.models import Alias, CustomDomain
from tests.utils import create_new_user, random_domain


def test_recipient_name_no_display_name_no_custom_domain(flask_client):
    """Alias has no display name and is on a default (non-custom) domain."""
    user = create_new_user()
    alias = Alias.create_new_random(user)
    alias.name = None
    Session.flush()

    result = get_alias_recipient_name(alias)

    assert result.name == alias.email
    assert result.message is None


def test_recipient_name_with_display_name(flask_client):
    """Alias has a display name set — that name should be used in the From header."""
    user = create_new_user()
    alias = Alias.create_new_random(user)
    alias.name = "My Alias Name"
    Session.flush()

    result = get_alias_recipient_name(alias)

    assert result.name == sl_formataddr(("My Alias Name", alias.email))
    assert result.message is not None
    assert "My Alias Name" in result.message


def test_recipient_name_alias_name_takes_priority_over_custom_domain_name(flask_client):
    """Alias has both a display name and a custom domain with a default name.
    The alias display name should win."""
    user = create_new_user()
    custom_domain = CustomDomain.create(
        user_id=user.id,
        domain=random_domain(),
        verified=True,
        name="Domain Default Name",
        flush=True,
    )
    alias = Alias.create(
        user_id=user.id,
        email=f"test@{custom_domain.domain}",
        mailbox_id=user.default_mailbox_id,
        custom_domain_id=custom_domain.id,
        name="Alias Specific Name",
        flush=True,
    )

    result = get_alias_recipient_name(alias)

    assert result.name == sl_formataddr(("Alias Specific Name", alias.email))
    assert result.message is not None
    assert "Alias Specific Name" in result.message


def test_recipient_name_no_display_name_custom_domain_no_default_name(flask_client):
    """Alias has no display name and is on a custom domain that also has no default name.
    Should fall back to the alias email."""
    user = create_new_user()
    custom_domain = CustomDomain.create(
        user_id=user.id,
        domain=random_domain(),
        verified=True,
        name=None,
        flush=True,
    )
    alias = Alias.create(
        user_id=user.id,
        email=f"test@{custom_domain.domain}",
        mailbox_id=user.default_mailbox_id,
        custom_domain_id=custom_domain.id,
        name=None,
        flush=True,
    )

    result = get_alias_recipient_name(alias)

    assert result.name == alias.email
    assert result.message is None


def test_recipient_name_no_display_name_custom_domain_has_default_name(flask_client):
    """Alias has no display name but its custom domain has a default name.
    The custom domain's default name should be used."""
    user = create_new_user()
    custom_domain = CustomDomain.create(
        user_id=user.id,
        domain=random_domain(),
        verified=True,
        name="Company Domain",
        flush=True,
    )
    alias = Alias.create(
        user_id=user.id,
        email=f"test@{custom_domain.domain}",
        mailbox_id=user.default_mailbox_id,
        custom_domain_id=custom_domain.id,
        name=None,
        flush=True,
    )

    result = get_alias_recipient_name(alias)

    assert result.name == sl_formataddr(("Company Domain", alias.email))
    assert result.message is not None
    assert "Company Domain" in result.message
