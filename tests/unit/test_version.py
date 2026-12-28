#
# Copyright 2024 ABSA Group Limited
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

import operator
from collections.abc import Callable
from typing import Optional

import pytest

from version_tag_check.version import Version


# is_valid_format

def test_is_valid_format_true() -> None:
    version = Version("v10.20.30")

    assert version.is_valid_format() is True


def test_is_valid_format_false() -> None:
    version = Version("v1.2")

    assert version.is_valid_format() is False


# __eq__

@pytest.mark.parametrize(
    "left, right, expected",
    [
        ("v1.2.3", "v1.2.3", True),
        ("v1.2.3", "v1.2.4", False),
        ("x1.2.3", "v1.2.4", False),  # left not valid
        ("v1.2.3", "x1.2.4", False),  # right not valid
    ],
)
def test_equality(left: str, right: str, expected: bool) -> None:
    assert (Version(left) == Version(right)) is expected


# __lt__

@pytest.mark.parametrize(
    "left, right, expected",
    [
        ("v1.2.3", "v1.2.4", True),
        ("v2.0.0", "v1.9.9", False),
        ("x1.9.9", "v2.0.0", False),  # left not valid
        ("v1.9.9", "x2.0.0", False),  # right not valid
    ],
)
def test_less_than(left: str, right: str, expected: bool) -> None:
    assert (Version(left) < Version(right)) is expected


# __gt__

@pytest.mark.parametrize(
    "left, right, expected",
    [
        ("v1.2.4", "v1.2.3", True),
        ("v1.9.9", "v2.0.0", False),
        ("x2.0.0", "v1.9.9", False),  # left not valid
        ("v2.0.0", "x1.9.9", False),  # right not valid
    ],
)
def test_greater_than(left: str, right: str, expected: bool) -> None:
    assert (Version(left) > Version(right)) is expected


# __eq__, __lt__, __gt__ with a value that is not a Version

@pytest.mark.parametrize(
    "compare, other",
    [
        (operator.eq, None),
        (operator.eq, "v1.2.3"),  # the same tag as a string is still not a Version
        (operator.lt, None),
        (operator.gt, None),
    ],
)
def test_compare_with_non_version(compare: Callable[[Version, object], bool], other: object) -> None:
    assert compare(Version("v1.2.3"), other) is False


# __str__

def test_str_representation_no_v_prefix() -> None:
    version_str = "1.2.3"
    version = Version(version_str)

    assert version.is_valid_format() == False
    assert str(version) == "vx.x.x"


def test_str_representation_v_prefix() -> None:
    version_str = "v1.2.3"
    version = Version(version_str)

    assert str(version) == version_str


# Qualifier parsing tests

@pytest.mark.parametrize(
    "version_str, qualifier",
    [
        ("v1.0.0", None),
        ("v1.0.0-SNAPSHOT", "SNAPSHOT"),
        ("v1.0.0-ALPHA", "ALPHA"),
        ("v1.0.0-BETA", "BETA"),
        ("v1.0.0-RC1", "RC1"),
        ("v1.0.0-RC10", "RC10"),
        ("v1.0.0-RELEASE", "RELEASE"),
        ("v1.0.0-HF1", "HF1"),
        ("v1.0.0-HF10", "HF10"),
    ],
)
def test_parse_version_qualifier(version_str: str, qualifier: Optional[str]) -> None:
    version = Version(version_str)

    assert version.is_valid_format() is True
    assert (version.major, version.minor, version.patch) == (1, 0, 0)
    assert version.qualifier == qualifier
    assert str(version) == version_str


@pytest.mark.parametrize(
    "version_str",
    [
        "v1.0.0-snapshot",      # lowercase qualifier
        "v1.0.0-alpha",         # lowercase qualifier
        "v1.0.0-rc1",           # lowercase qualifier
        "v1.0.0-hf1",           # lowercase qualifier
        "v1.0.0-",              # qualifier missing after the hyphen
        "v1.0.0-RC1-SNAPSHOT",  # two qualifiers
    ],
)
def test_parse_version_qualifier_invalid_format(version_str: str) -> None:
    assert Version(version_str).is_valid_format() is False


# Qualifier validation tests

@pytest.mark.parametrize(
    "version_str",
    [
        "v1.0.0",  # no qualifier
        "v1.0.0-SNAPSHOT",
        "v1.0.0-ALPHA",
        "v1.0.0-BETA",
        "v1.0.0-RELEASE",
        "v1.0.0-RC1",
        "v1.0.0-RC2",
        "v1.0.0-RC99",
        "v1.0.0-HF1",
        "v1.0.0-HF2",
        "v1.0.0-HF99",
    ],
)
def test_validate_qualifier_valid(version_str: str) -> None:
    is_valid, error = Version(version_str).is_valid_qualifier()

    assert is_valid is True
    assert error is None


@pytest.mark.parametrize(
    "qualifier",
    [
        "RC",         # number required
        "RC0",        # below RC1
        "RC001",      # leading zeros not allowed
        "RC100",      # above RC99
        "HF",         # number required
        "HF0",        # below HF1
        "HF001",      # leading zeros not allowed
        "HF100",      # above HF99
        "SNAPSHOT1",  # SNAPSHOT takes no number
        "BETA1",      # BETA takes no number
        "UNKNOWN",
    ],
)
def test_validate_qualifier_invalid(qualifier: str) -> None:
    is_valid, error = Version(f"v1.0.0-{qualifier}").is_valid_qualifier()

    assert is_valid is False
    assert error == (
        f"Invalid qualifier '{qualifier}'. "
        "Allowed qualifiers are: SNAPSHOT, ALPHA, BETA, RC1-RC99, RELEASE, HF1-HF99"
    )


# Qualifier comparison tests

def test_comparison_numeric_precedence_over_qualifier() -> None:
    """Test that numeric version takes precedence over qualifiers"""
    v1 = Version("v2.0.0-SNAPSHOT")
    v2 = Version("v1.9.9-RELEASE")
    
    assert v1 > v2
    assert v2 < v1
    assert not v1 == v2


def test_comparison_same_numeric_different_qualifiers() -> None:
    """Test qualifier precedence for same numeric version"""
    snapshot = Version("v1.0.0-SNAPSHOT")
    alpha = Version("v1.0.0-ALPHA")
    beta = Version("v1.0.0-BETA")
    rc1 = Version("v1.0.0-RC1")
    release = Version("v1.0.0-RELEASE")
    bare = Version("v1.0.0")
    hf1 = Version("v1.0.0-HF1")
    
    # Test SNAPSHOT < ALPHA < BETA
    assert snapshot < alpha < beta
    
    # Test BETA < RC1
    assert beta < rc1
    
    # Test RC1 < RELEASE
    assert rc1 < release
    
    # Test RELEASE < bare version
    assert release < bare
    
    # Test bare version < HF1
    assert bare < hf1


def test_comparison_rc_numeric_ordering() -> None:
    """Test that RC qualifiers are ordered numerically, not lexically"""
    rc1 = Version("v1.0.0-RC1")
    rc2 = Version("v1.0.0-RC2")
    rc10 = Version("v1.0.0-RC10")
    
    assert rc1 < rc2 < rc10
    assert rc10 > rc2 > rc1


def test_comparison_hf_numeric_ordering() -> None:
    """Test that HF qualifiers are ordered numerically, not lexically"""
    hf1 = Version("v1.0.0-HF1")
    hf2 = Version("v1.0.0-HF2")
    hf10 = Version("v1.0.0-HF10")
    
    assert hf1 < hf2 < hf10
    assert hf10 > hf2 > hf1


def test_comparison_hotfix_after_bare_version() -> None:
    """Test that hotfix versions come after the bare version"""
    bare = Version("v1.0.0")
    hf1 = Version("v1.0.0-HF1")
    hf2 = Version("v1.0.0-HF2")
    
    assert bare < hf1 < hf2


def test_comparison_full_progression() -> None:
    """Test the full qualifier progression from spec section 4.2"""
    versions = [
        Version("v1.0.0-SNAPSHOT"),
        Version("v1.0.0-ALPHA"),
        Version("v1.0.0-BETA"),
        Version("v1.0.0-RC1"),
        Version("v1.0.0-RC2"),
        Version("v1.0.0-RELEASE"),
        Version("v1.0.0"),
    ]
    
    # Verify each version is less than the next
    for i in range(len(versions) - 1):
        assert versions[i] < versions[i + 1], f"{versions[i]} should be < {versions[i + 1]}"


def test_comparison_with_hotfixes() -> None:
    """Test version progression including hotfixes"""
    versions = [
        Version("v1.0.0-RC1"),
        Version("v1.0.0-RELEASE"),
        Version("v1.0.0"),
        Version("v1.0.0-HF1"),
        Version("v1.0.0-HF2"),
    ]
    
    # Verify each version is less than the next
    for i in range(len(versions) - 1):
        assert versions[i] < versions[i + 1], f"{versions[i]} should be < {versions[i + 1]}"


def test_comparison_equality_with_qualifiers() -> None:
    """Test equality comparison with qualifiers"""
    v1 = Version("v1.0.0-SNAPSHOT")
    v2 = Version("v1.0.0-SNAPSHOT")
    v3 = Version("v1.0.0-ALPHA")
    
    assert v1 == v2
    assert not v1 == v3
    assert not v2 == v3


def test_comparison_equality_bare_versions() -> None:
    """Test that bare versions are still equal"""
    v1 = Version("v1.0.0")
    v2 = Version("v1.0.0")
    
    assert v1 == v2


def test_comparison_cross_version_with_qualifiers() -> None:
    """Test comparisons across different numeric versions with qualifiers"""
    v1 = Version("v1.0.0-ALPHA")
    v2 = Version("v1.0.0-BETA")
    v3 = Version("v1.0.0")
    v4 = Version("v1.1.0-SNAPSHOT")
    
    assert v1 < v2 < v3 < v4


def test_comparison_rc99_and_release() -> None:
    """Test boundary condition: RC99 < RELEASE"""
    rc99 = Version("v1.0.0-RC99")
    release = Version("v1.0.0-RELEASE")
    
    assert rc99 < release


def test_comparison_hf99_boundary() -> None:
    """Test boundary condition: HF99 is valid and compares correctly"""
    hf1 = Version("v1.0.0-HF1")
    hf99 = Version("v1.0.0-HF99")
    
    assert hf1 < hf99


# PEP 440 release candidate "vX.Y.ZrcN"

def test_parse_pep440_rc1() -> None:
    version = Version("v0.9.0rc1")

    assert version.is_valid_format() is True
    assert version.major == 0
    assert version.minor == 9
    assert version.patch == 0
    assert version.qualifier == "RC1"
    assert str(version) == "v0.9.0rc1"


def test_parse_pep440_rc99() -> None:
    version = Version("v0.9.0rc99")

    assert version.is_valid_format() is True
    assert version.qualifier == "RC99"
    assert str(version) == "v0.9.0rc99"


def test_validate_qualifier_pep440_rc() -> None:
    version = Version("v0.9.0rc1")
    is_valid, error = version.is_valid_qualifier()

    assert is_valid is True
    assert error is None


@pytest.mark.parametrize(
    "version_str",
    [
        "v0.9.0rc0",       # rc0 left out, as RC0
        "v0.9.0rc100",     # above rc99
        "v0.9.0rc01",      # PEP 440 normalises away the leading zero
        "v0.9.0rc",        # number required
        "v0.9.0-rc1",      # hyphen not in the normalised spelling
        "v0.9.0.rc1",      # dot not in the normalised spelling
        "v0.9.0_rc1",      # underscore not in the normalised spelling
        "v0.9.0RC1",       # uppercase not in the normalised spelling
        "v0.9.0Rc1",       # mixed case not in the normalised spelling
        "v0.9.0c1",        # PEP 440 alternative spelling of rc
        "v0.9.0pre1",      # PEP 440 alternative spelling of rc
        "v0.9.0a1",        # PEP 440 alpha not supported
        "v0.9.0b1",        # PEP 440 beta not supported
        "v0.9.0rc1.post1",  # PEP 440 post-release not supported
        "v0.9.0rc1.dev1",  # PEP 440 development release not supported
        "v0.9.0rc1+local",  # PEP 440 local version not supported
        "v0.9.0rc1-SNAPSHOT",  # combined qualifiers
        "v0.9.0-RC1rc1",   # combined spellings
        "0.9.0rc1",        # v prefix required
    ],
)
def test_parse_pep440_rc_invalid(version_str: str) -> None:
    version = Version(version_str)

    assert version.is_valid_format() is False


def test_pep440_rc_equals_hyphen_rc() -> None:
    assert Version("v0.9.0rc1") == Version("v0.9.0-RC1")
    assert Version("v0.9.0-RC1") == Version("v0.9.0rc1")
    assert not Version("v0.9.0rc1") == Version("v0.9.0-RC2")
    assert not Version("v0.9.0rc1") < Version("v0.9.0-RC1")
    assert not Version("v0.9.0rc1") > Version("v0.9.0-RC1")


def test_str_keeps_spelling_of_each_rc_form() -> None:
    assert str(Version("v0.9.0rc1")) == "v0.9.0rc1"
    assert str(Version("v0.9.0-RC1")) == "v0.9.0-RC1"


@pytest.mark.parametrize(
    "version_str",
    ["v0.9.0rc1", "v0.9.0-RC1", "v00.09.00rc1", "v00.09.00-RC1", "1.2.3"],
)
def test_tag_name_keeps_spelling(version_str: str) -> None:
    assert Version(version_str).tag_name == version_str


def test_str_drops_leading_zeros() -> None:
    assert str(Version("v00.09.00rc1")) == "v0.9.0rc1"


def test_comparison_pep440_rc_progression() -> None:
    versions = [
        Version("v0.8.1"),
        Version("v0.9.0-BETA"),
        Version("v0.9.0rc1"),
        Version("v0.9.0rc2"),
        Version("v0.9.0rc10"),
        Version("v0.9.0-RELEASE"),
        Version("v0.9.0"),
        Version("v0.9.0-HF1"),
    ]

    for i in range(len(versions) - 1):
        assert versions[i] < versions[i + 1], f"{versions[i]} should be < {versions[i + 1]}"
        assert versions[i + 1] > versions[i], f"{versions[i + 1]} should be > {versions[i]}"


def test_comparison_mixed_rc_history() -> None:
    history = [Version("v0.9.0rc3"), Version("v0.9.0-RC1"), Version("v0.9.0rc2"), Version("v0.8.1")]

    assert [str(v) for v in sorted(history)] == ["v0.8.1", "v0.9.0-RC1", "v0.9.0rc2", "v0.9.0rc3"]
    assert str(max(history)) == "v0.9.0rc3"


def test_custom_regex_without_pep440_group_keeps_its_qualifier() -> None:
    version = Version("v1.0.0-X+7", version_regex=r"^v(\d+)\.(\d+)\.(\d+)-([A-Z])\+(\d+)$")

    assert version.is_valid_format() is True
    assert version.qualifier == "X"
    assert str(version) == "v1.0.0-X"


def test_version_without_qualifier_group() -> None:
    version = Version("v1.0.0", version_regex=r"^v(\d+)\.(\d+)\.(\d+)$")
    assert version.is_valid_format() is True
    assert version.qualifier is None


THREE_GROUP_REGEX = r"^v(\d+)\.(\d+)\.(\d+)$"


def test_three_group_regex_parses_numbers_and_renders_without_qualifier() -> None:
    """
    Without a qualifier group the numbers are still parsed, and str() adds no qualifier.
    """
    version = Version("v1.2.3", version_regex=THREE_GROUP_REGEX)

    assert (version.major, version.minor, version.patch) == (1, 2, 3)
    assert str(version) == "v1.2.3"
    assert version.is_valid_qualifier() == (True, None)


@pytest.mark.parametrize("version_str", ["v1.0.0-RC1", "v1.0.0rc1", "v1.0", "1.0.0", ""])
def test_three_group_regex_reports_mismatch_as_invalid_format(version_str: str) -> None:
    """
    A tag the custom regex does not match is reported by is_valid_format(), not by an exception.
    """
    version = Version(version_str, version_regex=THREE_GROUP_REGEX)

    assert version.is_valid_format() is False
    assert version.qualifier is None


def test_three_group_regex_does_not_change_comparison() -> None:
    """
    The custom regex changes only the parsing: the version compares the same as "v1.0.0" parsed by the default
    regex.
    """
    version = Version("v1.0.0", version_regex=THREE_GROUP_REGEX)

    assert version == Version("v1.0.0")
    # a version without a qualifier is newer than its RELEASE and older than its first hotfix
    assert version > Version("v1.0.0-RELEASE")
    assert version < Version("v1.0.0-HF1")


@pytest.mark.parametrize(
    "version_str, expected_qualifier",
    [("v1.0.0", None), ("v1.0.0-RC1", "RC1")],
)
def test_custom_regex_with_optional_qualifier_group(version_str: str, expected_qualifier: str | None) -> None:
    """
    The fourth group is still read as the qualifier; it is None when the group exists but matches nothing.
    """
    version = Version(version_str, version_regex=r"^v(\d+)\.(\d+)\.(\d+)(?:-([A-Z0-9]+))?$")

    assert version.is_valid_format() is True
    assert version.qualifier == expected_qualifier


@pytest.mark.parametrize(
    "version_str, expected_qualifier",
    [("v1.0.0", None), ("v1.0.0rc2", "RC2")],
)
def test_custom_regex_with_only_pep440_group(version_str: str, expected_qualifier: str | None) -> None:
    """
    The pep440_rc group is the fourth one here, so its bare number must end up as "RC2", not as the qualifier "2".
    """
    version = Version(version_str, version_regex=r"^v(\d+)\.(\d+)\.(\d+)(?:rc(?P<pep440_rc>\d+))?$")

    assert version.is_valid_format() is True
    assert version.qualifier == expected_qualifier
    assert str(version) == version_str
