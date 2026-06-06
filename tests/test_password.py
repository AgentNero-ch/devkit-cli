"""Tests for password generator."""

import pytest
from devkit.password import calculate_entropy, get_strength_label, generate_password


def test_calculate_entropy():
    """Test entropy calculation."""
    # Empty password
    assert calculate_entropy("") == 0

    # Only lowercase
    entropy = calculate_entropy("abcdefgh")
    assert entropy > 0

    # Mixed case + digits + symbols should have higher entropy
    weak_entropy = calculate_entropy("abcdefgh")
    strong_entropy = calculate_entropy("Ab1!cd2@")
    assert strong_entropy > weak_entropy


def test_get_strength_label():
    """Test strength labels."""
    label, color = get_strength_label(10)
    assert label == "Very Weak"

    label, color = get_strength_label(30)
    assert label == "Weak"

    label, color = get_strength_label(50)
    assert label == "Fair"

    label, color = get_strength_label(70)
    assert label == "Strong"

    label, color = get_strength_label(100)
    assert label == "Very Strong"


def test_generate_password_length():
    """Test password generation with specific length."""
    pwd = generate_password(16, True, True, True, False, "")
    assert len(pwd) == 16

    pwd = generate_password(32, True, True, True, False, "")
    assert len(pwd) == 32


def test_generate_password_character_types():
    """Test that generated password contains required character types."""
    import string

    # With uppercase
    pwd = generate_password(100, True, False, False, False, "")
    assert any(c in string.ascii_uppercase for c in pwd)

    # With digits
    pwd = generate_password(100, False, True, False, False, "")
    assert any(c in string.digits for c in pwd)

    # With symbols
    pwd = generate_password(100, False, False, True, False, "")
    assert any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in pwd)


def test_generate_password_exclude_ambiguous():
    """Test excluding ambiguous characters."""
    ambiguous = set("Il1O0")

    for _ in range(10):  # Test multiple times due to randomness
        pwd = generate_password(100, True, True, True, True, "")
        assert not any(c in ambiguous for c in pwd)
