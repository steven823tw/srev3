"""End-to-end tests for CredentialManager (app.core.credentials)."""
import pytest
from cryptography.fernet import InvalidToken

from app.core.credentials import CredentialManager, get_credential_manager


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def cm():
    """Default CredentialManager using a deterministic test key."""
    return CredentialManager("test-master-key-for-unit-tests")


@pytest.fixture
def cm_alt():
    """Second CredentialManager with a different key, for cross-key tests."""
    return CredentialManager("a-different-master-key-123")


# ---------------------------------------------------------------------------
# Basic encrypt / decrypt
# ---------------------------------------------------------------------------

def test_encrypt_password_returns_string(cm):
    """encrypt_password() must return a str (not bytes)."""
    result = cm.encrypt_password("hunter2")
    assert isinstance(result, str)


def test_decrypt_password_returns_original(cm):
    """decrypt_password() must return the exact original plaintext."""
    original = "hunter2"
    cipher = cm.encrypt_password(original)
    assert cm.decrypt_password(cipher) == original


# ---------------------------------------------------------------------------
# Roundtrip edge-cases
# ---------------------------------------------------------------------------

def test_roundtrip_empty_string(cm):
    """Empty plaintext must survive encrypt/decrypt roundtrip."""
    assert cm.decrypt_password(cm.encrypt_password("")) == ""


def test_roundtrip_special_characters(cm):
    """Passwords with special ASCII characters must roundtrip exactly."""
    pwd = "!@#$%^&*()_+-=[]{}|;':\",./<>?`~"
    assert cm.decrypt_password(cm.encrypt_password(pwd)) == pwd


def test_roundtrip_unicode(cm):
    """Unicode (CJK, emoji, accented) passwords must roundtrip exactly."""
    pwd = "密码测试-пароль-🔐-café"
    assert cm.decrypt_password(cm.encrypt_password(pwd)) == pwd


def test_roundtrip_long_password(cm):
    """Very long passwords (10k chars) must roundtrip exactly."""
    pwd = "A" * 10_000
    assert cm.decrypt_password(cm.encrypt_password(pwd)) == pwd


# ---------------------------------------------------------------------------
# Key separation
# ---------------------------------------------------------------------------

def test_different_keys_produce_different_ciphertexts(cm, cm_alt):
    """Two managers with different keys must not produce the same ciphertext."""
    plain = "same-plaintext"
    assert cm.encrypt_password(plain) != cm_alt.encrypt_password(plain)


def test_same_key_same_plaintext_different_ciphertext(cm):
    """Fernet uses a random IV; same key+plaintext must yield different ciphertexts."""
    plain = "identical"
    c1 = cm.encrypt_password(plain)
    c2 = cm.encrypt_password(plain)
    assert c1 != c2
    # Both must still decrypt to the original value
    assert cm.decrypt_password(c1) == cm.decrypt_password(c2) == plain


def test_decrypt_with_wrong_key_raises(cm, cm_alt):
    """Decrypting with a different key must raise an exception (InvalidToken)."""
    cipher = cm.encrypt_password("secret")
    with pytest.raises(InvalidToken):
        cm_alt.decrypt_password(cipher)


# ---------------------------------------------------------------------------
# Key rotation
# ---------------------------------------------------------------------------

def test_rotate_key_reencrypts_all_values(cm, cm_alt):
    """rotate_key() must produce values decryptable by the new key."""
    old_key = "old-master-key-xyz"
    new_key = "new-master-key-abc"
    cm_old = CredentialManager(old_key)
    cm_new = CredentialManager(new_key)

    plaintexts = ["pw-one", "pw-two", "", "🔑"]
    encrypted = [cm_old.encrypt_password(p) for p in plaintexts]

    rotated = cm.rotate_key(old_key, new_key, encrypted)

    # Every rotated value must decrypt with the new manager to the original
    for original, rotated_cipher in zip(plaintexts, rotated):
        assert cm_new.decrypt_password(rotated_cipher) == original


def test_rotate_key_empty_list(cm):
    """rotate_key() with an empty list must return an empty list."""
    assert cm.rotate_key("any-old", "any-new", []) == []


# ---------------------------------------------------------------------------
# Factory function
# ---------------------------------------------------------------------------

def test_get_credential_manager_returns_instance(monkeypatch):
    """get_credential_manager() must return a CredentialManager instance."""
    import sys
    from types import ModuleType

    class _FakeSettings:
        JWT_SECRET_KEY = "factory-test-key"

    # Build a fake app.config module to avoid importing the real one
    # (which pulls in structlog and other heavy dependencies).
    fake_config = ModuleType("app.config")
    fake_config.get_settings = lambda: _FakeSettings()

    # Inject into sys.modules BEFORE get_credential_manager triggers the import
    sys.modules["app.config"] = fake_config
    try:
        mgr = get_credential_manager()
        assert isinstance(mgr, CredentialManager)
    finally:
        del sys.modules["app.config"]


def test_get_credential_manager_uses_fallback_key(monkeypatch):
    """When JWT_SECRET_KEY is None/empty in dev mode, factory uses the dev fallback key."""
    import sys
    from types import ModuleType

    class _FakeSettings:
        JWT_SECRET_KEY = None
        is_production = False

    fake_config = ModuleType("app.config")
    fake_config.get_settings = lambda: _FakeSettings()

    sys.modules["app.config"] = fake_config
    try:
        mgr = get_credential_manager()
        # The manager should still be functional (encrypt/decrypt roundtrip)
        assert mgr.decrypt_password(mgr.encrypt_password("works")) == "works"
    finally:
        del sys.modules["app.config"]


def test_get_credential_manager_raises_in_production(monkeypatch):
    """When JWT_SECRET_KEY is empty in production, factory must raise RuntimeError."""
    import sys
    from types import ModuleType

    class _FakeSettings:
        JWT_SECRET_KEY = ""
        is_production = True

    fake_config = ModuleType("app.config")
    fake_config.get_settings = lambda: _FakeSettings()

    sys.modules["app.config"] = fake_config
    try:
        with pytest.raises(RuntimeError, match="JWT_SECRET_KEY must be set"):
            get_credential_manager()
    finally:
        del sys.modules["app.config"]


# ---------------------------------------------------------------------------
# Minimal / edge-case keys
# ---------------------------------------------------------------------------

def test_empty_master_key_still_works():
    """An empty-string master key must still produce a working manager."""
    cm = CredentialManager("")
    assert cm.decrypt_password(cm.encrypt_password("test")) == "test"


def test_single_char_master_key():
    """A single-character master key must still produce a working manager."""
    cm = CredentialManager("x")
    assert cm.decrypt_password(cm.encrypt_password("hello")) == "hello"
