"""Which spaces a user may search.

ACCESS_POLICY_FILE (JSON), for example:
{
  "default": ["HR", "IT"],
  "users":  {"U024BE7LH": ["*"], "akash@company.com": ["ENG", "PRODUCT", "HR", "IT"]},
  "groups": {"engineering": ["ENG", "PRODUCT"]}
}
"*" means every configured space. A user gets default + their own entry + their groups'.
Without a policy file every caller can search every configured space, which is only
appropriate when all configured spaces are open to all employees.
Pages with Confluence read restrictions are never indexed (see INDEX_RESTRICTED_PAGES).
"""
from __future__ import annotations

import json
from pathlib import Path


class AccessPolicy:
    def __init__(self, configured_spaces: list[str], policy: dict | None = None):
        self.all = list(configured_spaces)
        self.policy = policy
        # Emails differ in case between systems (Slack vs the policy file): match users case-insensitively.
        self._users = {k.lower(): v for k, v in (policy or {}).get("users", {}).items()}

    @classmethod
    def load(cls, configured_spaces: list[str], path: str) -> "AccessPolicy":
        if not path:
            return cls(configured_spaces, None)
        return cls(configured_spaces, json.loads(Path(path).read_text()))

    def _expand(self, spaces: list[str]) -> set[str]:
        return set(self.all) if "*" in spaces else {s for s in spaces if s in self.all}

    def spaces_for(self, user_id: str | None, groups: list[str] | None = None) -> list[str]:
        if self.policy is None:
            return list(self.all)
        allowed = self._expand(self.policy.get("default", []))
        if user_id:
            allowed |= self._expand(self._users.get(user_id.lower(), []))
        for g in groups or []:
            allowed |= self._expand(self.policy.get("groups", {}).get(g, []))
        return sorted(allowed)
