"""Real golden Web Factory workflow tests for PLATFORM.P17."""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from services.integrations import GovernedWebFactory
from services.runtime import BlastRadiusBudget, ExecutionGrant, GrantPolicy


def _grant(now: datetime) -> ExecutionGrant:
    return ExecutionGrant(
        "web-grant",
        "web-worker",
        frozenset({"web.build"}),
        frozenset({"ilaios-official"}),
        now + timedelta(minutes=5),
        BlastRadiusBudget(1, 1),
    )


def test_golden_official_site_writes_addressable_verified_bundle(
    tmp_path: Path,
) -> None:
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    pages = ("home", "product", "security", "contact")
    result = GovernedWebFactory(GrantPolicy(), tmp_path / "artifacts").build_official_site(
        "ilaios-official", pages, grant=_grant(now), now=now
    )
    bundle = Path(result.bundle_path)

    assert result.accepted is True
    assert result.official_brand == "ILAIOS"
    assert result.bundle_id.endswith(result.artifact_hash[:20])
    assert bundle.is_dir()
    actual_files = {
        path.relative_to(bundle).as_posix()
        for path in bundle.rglob("*")
        if path.is_file()
    }
    assert actual_files == {
        "acceptance.json",
        "assets/site.css",
        "contact.html",
        "home.html",
        "product.html",
        "security.html",
    }
    for item in result.files:
        content = (bundle / item.relative_path).read_bytes()
        assert len(content) == item.size
        assert hashlib.sha256(content).hexdigest() == item.sha256
    manifest = json.loads((bundle / "acceptance.json").read_text())
    assert manifest["accepted"] is True
    assert manifest["artifact_hash"] == result.artifact_hash
    assert manifest["bundle_id"] == result.bundle_id


def test_rebuild_is_stable_and_tampered_bundle_is_rejected(tmp_path: Path) -> None:
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    pages = ("home", "product", "security", "contact")
    root = tmp_path / "artifacts"
    first = GovernedWebFactory(GrantPolicy(), root).build_official_site(
        "ilaios-official", pages, grant=_grant(now), now=now
    )
    second = GovernedWebFactory(GrantPolicy(), root).build_official_site(
        "ilaios-official", pages, grant=_grant(now), now=now
    )
    assert second == first

    (Path(first.bundle_path) / "home.html").write_text("tampered", encoding="utf-8")
    with pytest.raises(ValueError, match="tampered"):
        GovernedWebFactory(GrantPolicy(), root).build_official_site(
            "ilaios-official", pages, grant=_grant(now), now=now
        )


def test_golden_workflow_rejects_incomplete_site(tmp_path: Path) -> None:
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="canonical page set"):
        GovernedWebFactory(GrantPolicy(), tmp_path).build_official_site(
            "ilaios-official", ("home",), grant=_grant(now), now=now
        )


@pytest.mark.parametrize("objective", [
    "OIL GOLD markas\u0131 i\u00e7in T\u00dcRK\u00c7E/\u0130NG\u0130L\u0130ZCE \u00fcr\u00fcn sayfas\u0131 olan web sitesi",
    "OIL GOLD markasi icin TR/EN urun sayfasi olan web sitesi",
    'Create a website for brand: OIL GOLD with English and Turkish product pages',
    '"OIL GOLD" marka icin EN/TR urunler sayfasi',
])
def test_explicit_brand_bilingual_product_page(objective: str) -> None:
    from services.integrations.web_factory import derive_website_spec

    spec = derive_website_spec("oil-gold-regression", objective)
    assert spec.business_name == "OIL GOLD"
    assert spec.locales == ("en", "tr")
    assert spec.pages.count("product") == 1
    assert spec.pages[-1] == "contact"


def test_product_detection_does_not_match_production() -> None:
    from services.integrations.web_factory import derive_website_spec

    spec = derive_website_spec("regression", "Website for Arc Studio with production services")
    assert spec.business_name == "Arc Studio"
    assert spec.locales == ("en",)
    assert "product" not in spec.pages


def test_oil_gold_real_factory_artifacts(tmp_path: Path) -> None:
    from services.integrations.web_factory import derive_website_spec
    from services.integrations.web_project import materialize_next_project

    spec = derive_website_spec(
        "oil-gold-artifact", "OIL GOLD markasi icin TR/EN urun sayfasi olan web sitesi"
    )
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    grant = ExecutionGrant(
        "oil-gold-test-grant", "web-worker", frozenset({"web.build"}),
        frozenset({spec.site_id}), now + timedelta(minutes=5),
        BlastRadiusBudget(1, 1),
    )
    result = GovernedWebFactory(GrantPolicy(), tmp_path / "preview").build_generated_site(
        spec, grant=grant, now=now
    )
    assert result.accepted is True
    assert result.official_brand == "OIL GOLD"
    root = Path(result.bundle_path)
    project = materialize_next_project(spec, result.design_strategy, tmp_path / "source")
    for locale, title in (("en", "Product"), ("tr", "\u00dcr\u00fcn")):
        html = (root / locale / "product.html").read_text(encoding="utf-8")
        assert f'<html lang="{locale}">' in html
        assert f"<title>OIL GOLD \u2014 {title}</title>" in html
        route = Path(project.root_path) / "app" / locale / "product" / "page.tsx"
        assert route.is_file()
        assert '"businessName": "OIL GOLD"' in route.read_text(encoding="utf-8")
    for item in result.files:
        assert hashlib.sha256((root / item.relative_path).read_bytes()).hexdigest() == item.sha256
    for item in project.files:
        assert hashlib.sha256((Path(project.root_path) / item.relative_path).read_bytes()).hexdigest() == item.sha256


def test_oil_gold_language_switch_and_localized_document_roots(tmp_path: Path) -> None:
    from services.integrations.web_factory import derive_website_spec
    from services.integrations.web_project import materialize_next_project
    from services.integrations.web_assurance import certify_with_bounded_repair

    spec = derive_website_spec(
        "oil-gold-locale", "OIL GOLD markasi icin TR/EN urun sayfasi olan web sitesi"
    )
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    grant = ExecutionGrant(
        "locale-test", "web-worker", frozenset({"web.build"}),
        frozenset({spec.site_id}), now + timedelta(minutes=5), BlastRadiusBudget(1, 1),
    )
    result = GovernedWebFactory(GrantPolicy(), tmp_path / "preview").build_generated_site(
        spec, grant=grant, now=now
    )
    preview = Path(result.bundle_path)
    tr = (preview / "tr/index.html").read_text(encoding="utf-8")
    assert "prospective customers" not in tr
    assert "professional services" not in tr
    product = (preview / "tr/product.html").read_text(encoding="utf-8")
    assert 'href="../en/product.html" hreflang="en"' in product
    source = materialize_next_project(spec, result.design_strategy, tmp_path / "source")
    certified = certify_with_bounded_repair(Path(source.root_path))
    assert certified["passed"] is True
    root = Path(certified["certified_project_path"])
    for locale in ("en", "tr"):
        layout = (root / "app" / locale / "layout.tsx").read_text(encoding="utf-8")
        assert f'<html lang="{locale}">' in layout
        assert "openGraph" in layout
    tr_page = (root / "app/tr/page.tsx").read_text(encoding="utf-8")
    assert '"categoryLabel": "profesyonel hizmetler"' in tr_page
    assert '"audience": "potansiyel m\u00fc\u015fteriler ve karar vericiler"' in tr_page
    assert 'href={href(locale, props.pageName)}' in (root / "components/PageShell.tsx").read_text(encoding="utf-8")
