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


# is_valid_increment

import pytest

from version_tag_check.version import Version
from version_tag_check.version_validator import NewVersionValidator


@pytest.mark.parametrize("invalid_tag", ["latest", "v1", "1.0.0", "v9.0.0-FOO", "v9.0.0-RC0"])
@pytest.mark.parametrize("new_tag, expected", [("v1.0.1", True), ("v1.1.0", True), ("v2.0.0", True), ("v3.0.0", False)])
@pytest.mark.parametrize("reverse", [False, True])
def test_invalid_existing_versions_are_ignored(invalid_tag, new_tag, expected, reverse):
    versions = [Version(invalid_tag), Version("v1.0.0")]
    if reverse:
        versions.reverse()
    assert NewVersionValidator(Version(new_tag), versions).is_valid_increment() == expected


def test_only_invalid_existing_versions_allow_first_release():
    assert NewVersionValidator(Version("v1.0.0"), [Version("latest"), Version("v9.0.0-FOO")]).is_valid_increment()

# Test cases in the format: (existing_versions, new_version, expected_result)
test_cases = [
    ([], "v1.0.0", True),  # No existing versions; any version is valid
    (["v1.0.0"], "v1.0.1", True),  # Patch increment
    (["v1.0.1"], "v1.1.0", True),  # Minor increment with zero patch
    (["v1.1.0"], "v1.2.0", True),  # Minor increment with zero patch
    (["v1.1.0"], "v2.0.0", True),  # Major increment with zero minor and patch
    (["v1.1.1"], "v1.2.0", True),  # Minor increment with zero patch
    (["v1.1.1"], "v2.0.0", True),  # Major increment with zero minor and patch
    (["v1.1.1"], "v1.1.3", False),  # Invalid patch increment (skipping patch version)
    (["v1.1.1"], "v1.2.1", False),  # Invalid minor increment with non-zero patch
    (["v1.1.1"], "v2.1.0", False),  # Invalid major increment with non-zero minor
    (["v1.1.1"], "v1.0.2", False),  # New version less than latest
    (["v1.1.1"], "v1.1.1", False),  # New version equal to latest
    (["v1.0.0", "v1.0.1", "v1.1.0", "v1.1.1"], "v1.1.2", True),  # Multiple existing versions
    (["v1.1.1"], "v3.0.0", False),  # Skipping major version
    (["v1.1.1"], "v1.3.0", False),  # Skipping minor version
    (["v1.1.1"], "v1.1.3", False),  # Skipping patch version
]


@pytest.mark.parametrize("existing_versions_str, new_version_str, expected", test_cases)
def test_is_valid_increment(existing_versions_str: list[str], new_version_str: str, expected: bool) -> None:
    existing_versions = [Version(v_str) for v_str in existing_versions_str]
    new_version = Version(new_version_str)
    validator = NewVersionValidator(new_version, existing_versions)

    assert validator.is_valid_increment() == expected


# Test cases for qualifier progression
qualifier_test_cases = [
    # Valid qualifier progressions within same numeric version
    (["v1.0.0-SNAPSHOT"], "v1.0.0-ALPHA", True),
    (["v1.0.0-ALPHA"], "v1.0.0-BETA", True),
    (["v1.0.0-BETA"], "v1.0.0-RC1", True),
    (["v1.0.0-RC1"], "v1.0.0-RC2", True),
    (["v1.0.0-RC2"], "v1.0.0-RELEASE", True),
    (["v1.0.0-RELEASE"], "v1.0.0", True),
    (["v1.0.0"], "v1.0.0-HF1", True),
    (["v1.0.0-HF1"], "v1.0.0-HF2", True),
    
    # Invalid backwards qualifier progressions
    (["v1.0.0-RC2"], "v1.0.0-RC1", False),
    (["v1.0.0-ALPHA"], "v1.0.0-SNAPSHOT", False),
    (["v1.0.0"], "v1.0.0-RELEASE", False),
    (["v1.0.0-HF2"], "v1.0.0-HF1", False),
    
    # Cross-version transitions with qualifiers
    (["v1.0.0"], "v1.0.1-SNAPSHOT", True),
    (["v1.0.0"], "v1.1.0-SNAPSHOT", True),
    (["v1.0.0"], "v2.0.0-SNAPSHOT", True),
    (["v1.0.0-RELEASE"], "v1.0.1-SNAPSHOT", True),
    
    # Valid patch increment with qualifier reset
    (["v1.0.0"], "v1.0.1-ALPHA", True),
    (["v1.0.0-RELEASE"], "v1.0.1-BETA", True),
    
    # Full progression from spec examples
    (["v1.0.0-SNAPSHOT"], "v1.0.0-ALPHA", True),
    (["v1.0.0-SNAPSHOT", "v1.0.0-ALPHA"], "v1.0.0-BETA", True),
    (["v1.0.0-SNAPSHOT", "v1.0.0-ALPHA", "v1.0.0-BETA"], "v1.0.0-RC1", True),
    (["v1.0.0-SNAPSHOT", "v1.0.0-ALPHA", "v1.0.0-BETA", "v1.0.0-RC1"], "v1.0.0-RC2", True),
    (["v1.0.0-RC2"], "v1.0.0-RELEASE", True),
    (["v1.0.0-RELEASE"], "v1.0.0", True),
    
    # Hotfix sequence
    (["v1.0.0-RELEASE", "v1.0.0"], "v1.0.1", True),
    (["v1.0.0", "v1.0.1"], "v1.0.1-HF1", True),
    (["v1.0.0", "v1.0.1", "v1.0.1-HF1"], "v1.0.1-HF2", True),
    
    # Invalid: skipping qualifiers is still allowed (as long as it increases)
    (["v1.0.0-SNAPSHOT"], "v1.0.0-RC1", True),  # Valid: RC1 > SNAPSHOT
    (["v1.0.0-ALPHA"], "v1.0.0", True),  # Valid: bare > ALPHA
    
    # Numeric precedence over qualifiers
    (["v1.0.0-ALPHA"], "v1.0.1-SNAPSHOT", True),  # v1.0.1 > v1.0.0 regardless of qualifiers
    
    # RC ordering
    (["v1.0.0-RC1"], "v1.0.0-RC10", True),  # RC10 > RC1 (numeric comparison)
    (["v1.0.0-RC10"], "v1.0.0-RC2", False),  # RC2 < RC10
    
    # HF ordering  
    (["v1.0.0-HF1"], "v1.0.0-HF10", True),  # HF10 > HF1 (numeric comparison)
    (["v1.0.0-HF10"], "v1.0.0-HF2", False),  # HF2 < HF10
]

@pytest.mark.parametrize("existing_versions_str, new_version_str, expected", qualifier_test_cases)
def test_is_valid_increment_with_qualifiers(
    existing_versions_str: list[str], new_version_str: str, expected: bool
) -> None:
    existing_versions = [Version(v_str) for v_str in existing_versions_str]
    new_version = Version(new_version_str)
    validator = NewVersionValidator(new_version, existing_versions)

    assert validator.is_valid_increment() == expected


# Test cases for the PEP 440 release candidate "vX.Y.ZrcN"
pep440_rc_test_cases = [
    # Increments into a release candidate
    (["v0.8.1"], "v0.9.0rc1", True),  # Minor increment
    (["v0.8.1"], "v0.8.2rc1", True),  # Patch increment
    (["v0.9.0"], "v1.0.0rc1", True),  # Major increment
    (["v0.8.1"], "v0.10.0rc1", False),  # Skipping minor version

    # Qualifier progressions
    (["v0.9.0rc1"], "v0.9.0rc2", True),
    (["v0.9.0rc2"], "v0.9.0", True),
    (["v0.9.0rc9"], "v0.9.0rc10", True),  # Numeric comparison
    (["v0.9.0-BETA"], "v0.9.0rc1", True),
    (["v0.9.0rc2"], "v0.9.0-RELEASE", True),

    # Backwards or equal
    (["v0.9.0"], "v0.9.0rc3", False),
    (["v0.9.0rc2"], "v0.9.0rc1", False),
    (["v0.9.0rc10"], "v0.9.0rc9", False),
    (["v0.9.0rc1"], "v0.9.0rc1", False),

    # Mixed spellings: one release, ordered together
    (["v0.9.0-RC1"], "v0.9.0rc1", False),  # Same release
    (["v0.9.0rc1"], "v0.9.0-RC1", False),  # Same release
    (["v0.9.0-RC1"], "v0.9.0rc2", True),
    (["v0.9.0rc2"], "v0.9.0-RC3", True),
    (["v0.9.0-RC3"], "v0.9.0rc2", False),
    (["v0.8.1", "v0.9.0rc1", "v0.9.0-RC2"], "v0.9.0rc3", True),
    (["v0.8.1", "v0.9.0rc1", "v0.9.0-RC2"], "v0.9.0", True),

    # Backport patch next to a release candidate of the next minor
    (["v0.8.1", "v0.9.0rc1"], "v0.8.2", True),
]


@pytest.mark.parametrize("existing_versions_str, new_version_str, expected", pep440_rc_test_cases)
def test_is_valid_increment_with_pep440_rc(
    existing_versions_str: list[str], new_version_str: str, expected: bool
) -> None:
    existing_versions = [Version(v_str) for v_str in existing_versions_str]
    new_version = Version(new_version_str)
    validator = NewVersionValidator(new_version, existing_versions)

    assert validator.is_valid_increment() == expected
