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

"""
This module contains the VersionTagCheckAction class which is the main entry point for the GitHub Action.
"""

import logging
import sys

from version_tag_check.github_repository import GitHubRepository
from version_tag_check.utils.constants import (
    ERROR_TAG_ALREADY_EXISTS,
    ERROR_TAG_DOES_NOT_EXIST,
    ERROR_TAG_INVALID_FORMAT,
)
from version_tag_check.utils.gh_action import get_action_input, set_action_failed
from version_tag_check.version import Version
from version_tag_check.version_validator import NewVersionValidator

logger = logging.getLogger(__name__)


class VersionTagCheckAction:
    """
    Class to handle the Version Tag Check GitHub Action
    """

    def __init__(self) -> None:
        """
        Initialize the action with the required inputs.

        @return: None
        """
        self.github_token: str = get_action_input("GITHUB_TOKEN", "")
        self.version_tag_str: str = get_action_input("VERSION_TAG", "")
        self.github_repository: str = get_action_input("GITHUB_REPOSITORY", "")
        self.should_exist: bool = get_action_input("SHOULD_EXIST", "false").lower() == "true"

        self.__validate_inputs()

        self.owner, self.repo = self.github_repository.split("/")

    def run(self) -> None:
        """
        Run the action.

        @return: None
        """
        new_version = Version(self.version_tag_str)
        if not new_version.is_valid_format():
            set_action_failed(ERROR_TAG_INVALID_FORMAT.format(tag=self.version_tag_str))

        # Validate the qualifier if present
        is_valid_qualifier, qualifier_error = new_version.is_valid_qualifier()
        if not is_valid_qualifier:
            error_msg = qualifier_error if qualifier_error else "Invalid qualifier"
            set_action_failed(error_msg)

        repository: GitHubRepository = GitHubRepository(self.owner, self.repo, self.github_token)
        existing_versions: list[Version] = repository.get_all_tags()

        # check if the tag exists in repository; versions compare normalised, so "vX.Y.ZrcN" finds "vX.Y.Z-RCn"
        same_release = [version for version in existing_versions if version == new_version]
        if same_release:
            # compare the tags as spelled, as str() drops leading zeros
            if all(version.tag_name != self.version_tag_str for version in same_release):
                logger.warning("Tag %s exists in the repository as %s.", self.version_tag_str, same_release[0].tag_name)
            # it exists, check if not expected
            if not self.should_exist:
                set_action_failed(ERROR_TAG_ALREADY_EXISTS)
        elif self.should_exist:
            # it does not exist, but it is expected
            set_action_failed(ERROR_TAG_DOES_NOT_EXIST)

        # if expected to exist, exit here, no more checks expected to be done
        if self.should_exist:
            sys.exit(0)

        validator = NewVersionValidator(new_version, existing_versions)
        if validator.is_valid_increment():
            logger.info("New tag is valid increment.")
            sys.exit(0)
        else:
            set_action_failed("New tag is not valid increment.")

    def __validate_inputs(self) -> None:
        """
        Validate the required inputs. When the inputs are not valid, the action will fail.

        @return: None
        """
        if len(self.github_token) == 0:
            set_action_failed("Failure: GITHUB_TOKEN is not set correctly.")

        if not self.github_repository:
            set_action_failed("Failure: GITHUB_REPOSITORY is not set correctly.")

        owner, _, repo = self.github_repository.partition("/")
        if not owner or not repo or "/" in repo:
            set_action_failed("Failure: GITHUB_REPOSITORY is not in the correct format.")

        if len(self.version_tag_str) == 0:
            set_action_failed("Failure: VERSION_TAG is not set correctly.")
