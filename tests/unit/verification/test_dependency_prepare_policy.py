import pytest
from codereview_mas_verification import DependencyPolicyDenied, DependencyPreparePolicy


def test_dependency_prepare_allows_only_exact_https_hosts() -> None:
    policy = DependencyPreparePolicy(
        allowlist_hosts=frozenset({"pypi.org", "files.pythonhosted.org"})
    )

    policy.authorize("https://pypi.org/simple/demo/")
    policy.authorize("https://files.pythonhosted.org/packages/demo.whl")

    for url in (
        "http://pypi.org/simple/demo/",
        "https://pypi.org.attacker.invalid/demo",
        "https://attacker.invalid/demo",
        "https://user:password@pypi.org/simple/demo/",
    ):
        with pytest.raises(DependencyPolicyDenied):
            policy.authorize(url)
