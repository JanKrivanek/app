"""
Unit tests for get_alias_recipient_name function.
Covers alias recipient display behavior for the From header and related UI.
"""
from app.alias_utils import get_alias_recipient_name, AliasRecipientName
from app.email_utils import sl_formataddr
from app.models import Alias, CustomDomain
from tests.utils import create_new_user, random_email, random_token


def _create_alias(user, email=None, name=None, custom_domain=None):
    alias = Alias.create(
        user_id=user.id,
        email=email or random_email(),
        mailbox_id=user.default_mailbox_id,
        name=name,
        custom_domain_id=custom_domain.id if custom_domain else None,
        commit=True,
    )
    return alias


def _create_custom_domain(user, domain_name=None):
    domain = CustomDomain.create(
        user_id=user.id,
        domain=random_token() + ".test",
        name=domain_name,
        verified=True,
        commit=True,
    )
    return domain


def test_alias_no_display_name_no_custom_domain():
    """
    Scenario 1: Alias has no display name and no custom domain (on a default domain).
    Expected: recipient name is just the alias email address.
    """
    user = create_new_user()
    alias = _create_alias(user)

    result = get_alias_recipient_name(alias)

    assert isinstance(result, AliasRecipientName)
    assert result.name == alias.email
    assert result.message is None


def test_alias_with_display_name():
    """
    Scenario 2: Alias has a display name set.
    Expected: recipient name uses the alias display name formatted with the alias email.
    """
    user = create_new_user()
    display_name = "My Alias Name"
    alias = _create_alias(user, name=display_name)

    result = get_alias_recipient_name(alias)

    assert isinstance(result, AliasRecipientName)
    assert result.name == sl_formataddr((display_name, alias.email))
    assert display_name in result.name
    assert result.message is not None
    assert display_name in result.message
    assert "from header" in result.message.lower()


def test_alias_with_display_name_on_custom_domain_with_default_name():
    """
    Scenario 3: Alias has a display name AND is on a custom domain that also has a default name.
    Expected: the alias's own display name takes precedence over the custom domain default name.
    """
    user = create_new_user()
    custom_domain = _create_custom_domain(user, domain_name="Domain Default Name")
    alias_name = "Alias Own Name"
    alias = _create_alias(user, name=alias_name, custom_domain=custom_domain)

    result = get_alias_recipient_name(alias)

    assert isinstance(result, AliasRecipientName)
    assert result.name == sl_formataddr((alias_name, alias.email))
    assert alias_name in result.name
    # The domain's default name should NOT be used
    assert "Domain Default Name" not in result.name
    assert result.message is not None
    assert alias_name in result.message


def test_alias_no_display_name_custom_domain_no_default_name():
    """
    Scenario 4: Alias has no display name and is on a custom domain that has no default name.
    Expected: recipient name is just the alias email address.
    """
    user = create_new_user()
    custom_domain = _create_custom_domain(user, domain_name=None)
    alias = _create_alias(user, custom_domain=custom_domain)

    result = get_alias_recipient_name(alias)

    assert isinstance(result, AliasRecipientName)
    assert result.name == alias.email
    assert result.message is None


def test_alias_no_display_name_custom_domain_with_default_name():
    """
    Scenario 5: Alias has no display name but is on a custom domain that has a default name.
    Expected: recipient name uses the custom domain's default name formatted with the alias email.
    """
    user = create_new_user()
    domain_default_name = "My Custom Domain Name"
    custom_domain = _create_custom_domain(user, domain_name=domain_default_name)
    alias = _create_alias(user, custom_domain=custom_domain)

    result = get_alias_recipient_name(alias)

    assert isinstance(result, AliasRecipientName)
    assert result.name == sl_formataddr((domain_default_name, alias.email))
    assert domain_default_name in result.name
    assert result.message is not None
    assert domain_default_name in result.message
    assert "from header" in result.message.lower()
