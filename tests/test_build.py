"""Tests for tools/build.py and tests/verify.py: inline fixtures plus the real game."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import build
import pytest
import verify

GAME_DIR = Path("D:/Steam Library/steamapps/common/Barotrauma")

VANILLA = """<contentpackage name="Vanilla" gameversion="9.9.9.9">
  <Item file="Content/Items/a.xml" />
  <Item file="Content/Items/b.xml" />
</contentpackage>"""
A_XML = """<Items>
  <!-- a comment -->
  <Item identifier="boxa" tags="foo,ammobox">
    <Price baseprice="100" />
    <Sprite texture="Content/a.png" />
    <ItemContainer><StatusEffect type="OnUse" condition="-1" /></ItemContainer>
  </Item>
  <Item identifier="boxa_blanks" variantof="boxa" tags="ammobox" />
  <Item identifier="notabox" tags="smallitem" />
</Items>"""
B_XML = """<Items><Override><Override>
  <Item identifier="BoxB" Tags="AmmoBox,Weapon" />
</Override></Override></Items>"""
DLC_LIST = """<ContentPackage name="Fake &amp; Co">
  <Item file="%ModDir%/Content/Items/d.xml" />
</ContentPackage>"""
D_XML = """<Items>
  <Item identifier="dlcbox" tags="thalescannonammo">
    <Sprite texture="%ModDir%/Content/d.png" />
  </Item>
</Items>"""


def write(path: Path, text: str) -> None:
    """Write `text` to `path`, creating folders."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def game(tmp_path: Path) -> Path:
    """Return a tiny fake game install with one DLC."""
    root = tmp_path / "game"
    write(root / "Content/ContentPackages/Vanilla.xml", VANILLA)
    write(root / "Content/Items/a.xml", A_XML)
    write(root / "Content/Items/b.xml", B_XML)
    write(root / "DLC/Fake DLC/filelist.xml", DLC_LIST)
    write(root / "DLC/Fake DLC/Content/Items/d.xml", D_XML)
    write(root / "DLC/Fake DLC/Content/d.png", "png")
    return root


def item(xml: str) -> ET.Element:
    """Parse one item element."""
    return ET.fromstring(xml)


def quality_values(el: ET.Element) -> list[str]:
    """Return the value of every QualityStat under the item."""
    return [s.attrib["value"] for s in el.iter("QualityStat")]


def test_weapon_tag_appended_when_absent() -> None:
    """Append weapon to tags that lack it."""
    el = item('<Item identifier="x" tags="a,ammobox" />')
    build.apply_changes(el, 0.1, True, None)
    assert el.attrib["tags"] == "a,ammobox,weapon"


def test_weapon_tag_not_duplicated_and_spelling_kept() -> None:
    """Keep tags with weapon in any case, and the attribute's spelling."""
    el = item('<Item identifier="x" Tags="ammobox,Weapon" />')
    build.apply_changes(el, 0.1, True, None)
    assert el.attrib == {"identifier": "x", "Tags": "ammobox,Weapon"}


def test_existing_quality_is_an_error() -> None:
    """Refuse an item that already has a Quality block."""
    el = item('<Item identifier="boxq" tags="ammobox"><Quality /></Item>')
    with pytest.raises(build.BuildError, match="boxq"):
        build.apply_changes(el, 0.1, True, None)


def test_no_weapon_tag_leaves_tags() -> None:
    """Leave tags alone with the weapon tag off."""
    el = item('<Item identifier="x" tags="ammobox" />')
    build.apply_changes(el, 0.1, False, None)
    assert el.attrib["tags"] == "ammobox"
    assert quality_values(el) == ["0.1"]


def test_quality_step_and_stat() -> None:
    """Append one Condition stat with the given step, last."""
    el = item('<Item identifier="x" tags="ammobox"><Body /></Item>')
    build.apply_changes(el, 0.25, True, None)
    last = el[-1]
    assert last.tag == "Quality"
    assert [(s.tag, s.attrib) for s in last] == [
        ("QualityStat", {"stattype": "Condition", "value": "0.25"})
    ]


def test_variant_and_untagged_not_selected() -> None:
    """Select by tag, case-insensitively, and skip variants."""
    assert build.is_selected(item('<Item identifier="a" TAGS="x, AmmoBox" />'))
    assert not build.is_selected(item('<Item variantof="a" tags="ammobox" />'))
    assert not build.is_selected(item('<Item identifier="b" tags="ammo" />'))


def test_override_recursion() -> None:
    """Find items inside nested Override wrappers."""
    found = [i for i, _ in build.top_level_items(ET.fromstring(B_XML))]
    assert found == ["boxb"]


def test_moddir_rewritten_only_on_dlc_items() -> None:
    """Rewrite %ModDir% on DLC items only, escaping & once."""
    vanilla = item('<Item identifier="v" tags="ammobox"><S t="%ModDir%/x" /></Item>')
    build.apply_changes(vanilla, 0.1, True, None)
    assert vanilla[0].attrib["t"] == "%ModDir%/x"
    dlc = item('<Item identifier="d" tags="ammobox"><S t="%moddir%/x" /></Item>')
    build.apply_changes(dlc, 0.1, True, "Fake & Co")
    assert dlc[0].attrib["t"] == "%ModDir:Fake & Co%/x"
    data = ET.tostring(dlc)
    assert b"%ModDir:Fake &amp; Co%/x" in data
    assert b"&amp;amp;" not in data


def test_selection_on_fixture(game: Path) -> None:
    """Select from package lists in order, with and without DLC."""
    picked = [i for i, _, _ in build.find_selected(game, True)]
    assert picked == ["boxa", "BoxB", "dlcbox"]
    assert [i for i, _, _ in build.find_selected(game, False)] == ["boxa", "BoxB"]


def test_fixture_build_passes_verify_and_is_deterministic(
    game: Path, tmp_path: Path
) -> None:
    """Pass verify, rebuild byte-identically, and write LF only."""
    out = tmp_path / "out"
    build.build(game, out)
    first = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    failures, idents = verify.check(game, out)
    assert failures == []
    assert idents == ["boxa", "boxb", "dlcbox"]
    build.build(game, out)
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == first
    assert all(b"\r" not in data for data in first.values())


def test_fixture_switches_pass_verify(game: Path, tmp_path: Path) -> None:
    """Pass verify with all switches; fail on the wrong step."""
    out = tmp_path / "out"
    build.build(game, out, 0.2, weapon_tag=False, include_dlc=False)
    failures, idents = verify.check(game, out, 0.2, False, False)
    assert failures == []
    assert idents == ["boxa", "boxb"]
    wrong, _ = verify.check(game, out, 0.1, False, False, staleness=False)
    assert any("quality value" in f for f in wrong)


def test_verify_catches_edited_item(game: Path, tmp_path: Path) -> None:
    """Fail verify when a generated item is hand-edited."""
    out = tmp_path / "out"
    build.build(game, out)
    path = out / "Items/Vanilla/Items/a.xml"
    path.write_bytes(path.read_bytes().replace(b'"100"', b'"101"'))
    failures, _ = verify.check(game, out)
    assert any(f.startswith("boxa: differs") for f in failures)
    assert any(f.startswith("stale:") for f in failures)


@pytest.mark.parametrize(
    "new",
    [b'<Price baseprice="100">x</Price>', b'<Price baseprice="100" />x'],
    ids=["text", "tail"],
)
def test_verify_catches_text_in_item(game: Path, tmp_path: Path, new: bytes) -> None:
    """Fail verify when text is added inside a generated item."""
    out = tmp_path / "out"
    build.build(game, out)
    path = out / "Items/Vanilla/Items/a.xml"
    path.write_bytes(path.read_bytes().replace(b'<Price baseprice="100" />', new))
    failures, _ = verify.check(game, out, staleness=False)
    assert any(f.startswith("boxa: differs") for f in failures)


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        (b"</Override>", b'<Junk a="1" /></Override>', "<Junk> without an identifier"),
        (b"</Items>", b"<Override /></Items>", "not one <Override>"),
        (b"</Override>", b"<Override /></Override>", "<Override> without an"),
        (b"</Override>", b"junk</Override>", "text after <Item>"),
        (b"<Items>", b"<Items>junk", "not bare <Items>"),
        (
            b"</Override>",
            b'<Item identifier="notabox" tags="smallitem" /></Override>',
            "extra ['notabox']",
        ),
    ],
    ids=[
        "no-identifier",
        "second-override",
        "nested-override",
        "text",
        "root",
        "extra",
    ],
)
def test_verify_catches_stray_structure(
    game: Path, tmp_path: Path, old: bytes, new: bytes, expected: str
) -> None:
    """Fail verify on anything but selected items inside one <Override>."""
    out = tmp_path / "out"
    build.build(game, out)
    path = out / "Items/Vanilla/Items/a.xml"
    data = path.read_bytes()
    assert data.count(old) == 1
    path.write_bytes(data.replace(old, new))
    failures, _ = verify.check(game, out, staleness=False)
    assert any(expected in f for f in failures), failures


def test_verify_reports_failed_rebuild(
    game: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Report a failed staleness rebuild as a FAIL line and exit non-zero."""
    out = tmp_path / "out"
    build.build(game, out)
    a_xml = game / "Content/Items/a.xml"
    a_xml.write_text(A_XML.replace("<Price ", "<Quality /><Price "), encoding="utf-8")
    assert verify.main([str(game), "--out", str(out)]) == 1
    printed = capsys.readouterr().out
    assert "FAIL staleness rebuild failed: error: boxa already has a <Quality>" in (
        printed
    )


def test_verify_catches_unlisted_ammo_container(game: Path, tmp_path: Path) -> None:
    """Fail verify on a new condition-spending container."""
    out = tmp_path / "out"
    build.build(game, out)
    write(
        game / "Content/Items/b.xml",
        B_XML.replace(
            "</Override></Override>",
            '<Item identifier="newcell" tags="smallitem"><ItemContainer>'
            '<StatusEffect type="OnUse" condition="-0.5" /></ItemContainer></Item>'
            "</Override></Override>",
        ),
    )
    failures, _ = verify.check(game, out, staleness=False)
    assert any(f.startswith("newcell: spends condition") for f in failures)


@pytest.mark.skipif(not GAME_DIR.is_dir(), reason="Barotrauma is not installed")
def test_committed_output_matches_installed_game() -> None:
    """Check the committed package against the installed game."""
    failures, idents = verify.check(GAME_DIR, verify.DEFAULT_OUT)
    assert failures == []
    for wanted in (
        "coilgunharpoonbox",
        "flakcannonammoboxgravity",
        "pulselaserammobox_emp",
        "pulselaserammobox_overcharge",
        "cuttinglaserammo_basic",
        "swarmtorpedoammobox_advanced",
        "thalescannonammoboxchaining",
        "defensebotammobox",
    ):
        assert wanted in idents
    assert "coilgunammobox_blanks" not in idents
    assert not [i for i in idents if i.endswith("_blueprint")]
    assert len(idents) == 30
