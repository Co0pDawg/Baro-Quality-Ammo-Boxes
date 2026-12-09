"""Tests for tools/build.py and tests/verify.py: inline fixtures plus the real game."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import build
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


def read_ws(out: Path, folder: str, rel: str) -> bytes:
    """Return the bytes of one file in a built Workshop package."""
    return (out / folder / rel).read_bytes()


def edit_ws(out: Path, folder: str, rel: str, old: bytes, new: bytes) -> None:
    """Replace the single `old` in one Workshop package file with `new`."""
    path = out / folder / rel
    data = path.read_bytes()
    assert data.count(old) == 1, data
    path.write_bytes(data.replace(old, new))


def write_config(
    path: Path,
    base_id: str = "",
    addon_id: str = "",
    base_version: str | None = None,
    addon_version: str | None = None,
) -> Path:
    """Write a workshop.json like the committed one with the given overrides."""
    data = json.loads(build.WORKSHOP_CONFIG.read_text(encoding="utf-8"))
    data["base"]["steamworkshopid"] = base_id
    data["addon"]["steamworkshopid"] = addon_id
    if base_version is not None:
        data["base"]["modversion"] = base_version
    if addon_version is not None:
        data["addon"]["modversion"] = addon_version
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_committed_workshop_config() -> None:
    """Pin committed names and altnames; check id and modversion shapes."""
    config = build.load_workshop(build.WORKSHOP_CONFIG)
    assert {key: (c["name"], c["altnames"]) for key, c in config.items()} == {
        "base": ("Quality Ammo Boxes - H&H Updated", ["Quality Ammo Boxes (Updated)"]),
        "addon": ("Quality Ammo Boxes H&H - Home & Harbor Boxes", []),
    }
    for package in config.values():
        assert re.fullmatch(r"([1-9][0-9]*)?", package["steamworkshopid"])
        assert re.fullmatch(
            r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", package["modversion"]
        )


def test_default_build_uses_mod_version(game: Path, tmp_path: Path) -> None:
    """Keep MOD_VERSION on the default single-package build and verify it."""
    out = tmp_path / "out"
    build.build(game, out)
    filelist = out / "filelist.xml"
    root = ET.fromstring(filelist.read_bytes())
    assert root.attrib["modversion"] == build.MOD_VERSION
    assert list(root.attrib) == ["name", "modversion", "corepackage", "gameversion"]
    assert verify.check(game, out)[0] == []
    filelist.write_bytes(
        filelist.read_bytes().replace(
            f'modversion="{build.MOD_VERSION}"'.encode(), b'modversion="9.9.9"'
        )
    )
    failures, _ = verify.check(game, out, staleness=False)
    assert any(f.startswith("filelist root") for f in failures), failures


def test_workshop_split_on_fixture(game: Path, tmp_path: Path) -> None:
    """Split base-game and DLC boxes into two packages that pass verify."""
    out = tmp_path / "ws"
    config = write_config(tmp_path / "workshop.json")
    build.build_workshop(game, out, config_path=config)
    first = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    failures, idents = verify.check_workshop(
        game, out, staleness=False, config_path=config
    )
    assert failures == []
    assert idents == {"base": ["boxa", "boxb"], "addon": ["dlcbox"]}
    build.build_workshop(game, out, config_path=config)
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == first
    base = read_ws(out, "QualityAmmoBoxes", "filelist.xml")
    addon = read_ws(out, "QualityAmmoBoxesHH", "filelist.xml")
    assert b'name="Quality Ammo Boxes - H&amp;H Updated"' in base
    assert b'altnames="Quality Ammo Boxes (Updated)"' in base
    assert b'name="Quality Ammo Boxes H&amp;H - Home &amp; Harbor Boxes"' in addon
    assert b"altnames" not in addon
    assert b"&amp;amp;" not in base + addon
    assert b"steamworkshopid" not in base + addon
    assert b"Items/FakeDLC/" not in base
    assert b"Items/Vanilla/" not in addon
    d_xml = read_ws(out, "QualityAmmoBoxesHH", "Items/FakeDLC/Items/d.xml")
    assert b'texture="%ModDir:Fake &amp; Co%/Content/d.png"' in d_xml


def test_workshop_rejects_no_dlc(
    game: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit 1 with a clear error on --workshop --no-dlc, writing nothing."""
    out = tmp_path / "ws"
    args = [str(game), "--workshop", "--no-dlc", "--out", str(out)]
    assert build.main(args) == 1
    assert "error: --no-dlc cannot be used with --workshop" in capsys.readouterr().err
    assert not out.exists()
    assert verify.main(args) == 1


def test_steamworkshopid_written_only_when_set(game: Path, tmp_path: Path) -> None:
    """Write steamworkshopid for the package that has one, and verify it."""
    out = tmp_path / "ws"
    config = write_config(tmp_path / "workshop.json", base_id="123")
    build.build_workshop(game, out, config_path=config)
    assert b'steamworkshopid="123"' in read_ws(out, "QualityAmmoBoxes", "filelist.xml")
    addon = read_ws(out, "QualityAmmoBoxesHH", "filelist.xml")
    assert b"steamworkshopid" not in addon
    assert (
        verify.check_workshop(game, out, staleness=False, config_path=config)[0] == []
    )
    other = write_config(tmp_path / "other.json", base_id="124")
    failures, _ = verify.check_workshop(game, out, staleness=False, config_path=other)
    assert any(f.startswith("QualityAmmoBoxes: filelist root") for f in failures)


def test_workshop_modversion_per_package_and_verified(
    game: Path, tmp_path: Path
) -> None:
    """Write distinct modversions per Workshop package and fail verify on mismatch."""
    out = tmp_path / "ws"
    config = write_config(
        tmp_path / "workshop.json",
        base_id="123",
        base_version="3.0.0",
        addon_version="3.1.2",
    )
    build.build_workshop(game, out, config_path=config)
    base_root = ET.fromstring(read_ws(out, "QualityAmmoBoxes", "filelist.xml"))
    addon_root = ET.fromstring(read_ws(out, "QualityAmmoBoxesHH", "filelist.xml"))
    assert base_root.attrib["modversion"] == "3.0.0"
    assert addon_root.attrib["modversion"] == "3.1.2"
    assert list(base_root.attrib) == [
        "name",
        "modversion",
        "corepackage",
        "gameversion",
        "altnames",
        "steamworkshopid",
    ]
    assert list(addon_root.attrib) == [
        "name",
        "modversion",
        "corepackage",
        "gameversion",
    ]
    assert (
        verify.check_workshop(game, out, staleness=False, config_path=config)[0] == []
    )
    other = write_config(
        tmp_path / "other.json",
        base_id="123",
        base_version="3.0.0",
        addon_version="3.1.3",
    )
    mismatch_cfg, _ = verify.check_workshop(
        game, out, staleness=False, config_path=other
    )
    assert any(
        f.startswith("QualityAmmoBoxesHH: filelist root") for f in mismatch_cfg
    ), mismatch_cfg
    edit_ws(
        out,
        "QualityAmmoBoxesHH",
        "filelist.xml",
        b'modversion="3.1.2"',
        b'modversion="2.0.0"',
    )
    mismatch_fl, _ = verify.check_workshop(
        game, out, staleness=False, config_path=config
    )
    assert any(
        f.startswith("QualityAmmoBoxesHH: filelist root") for f in mismatch_fl
    ), mismatch_fl


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (None, "cannot read"),
        ("{not json", "not valid JSON"),
        ('{"base": {}}', "must be an object with keys"),
        ("[]", "must be an object with keys"),
        (
            '{"base": {"name": "a", "altnames": []}, "addon": {}}',
            "'base' must have keys",
        ),
        (
            '{"base": {"name": "a", "altnames": [], "steamworkshopid": ""},'
            ' "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "'base' must have keys",
        ),
        (
            '{"base": {"name": 1, "modversion": "2.0.0", "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "name must be",
        ),
        (
            '{"base": {"name": "a", "modversion": "2.0", "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "'base' modversion must be",
        ),
        (
            '{"base": {"name": "a", "modversion": "02.0.1", "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "'base' modversion must be",
        ),
        (
            '{"base": {"name": "a", "modversion": "2.00.1", "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "'base' modversion must be",
        ),
        (
            '{"base": {"name": "a", "modversion": "2.0.0", "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": "2.0.x",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "'addon' modversion must be",
        ),
        (
            '{"base": {"name": "a", "modversion": "", "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "'base' modversion must be",
        ),
        (
            '{"base": {"name": "a", "modversion": 200, "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "'base' modversion must be",
        ),
        (
            '{"base": {"name": "a", "modversion": "2.0.0", "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": null,'
            ' "altnames": [], "steamworkshopid": ""}}',
            "'addon' modversion must be",
        ),
        (
            '{"base": {"name": "a", "modversion": "2.0.0", "altnames": ["x,y"],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "altnames must be",
        ),
        (
            '{"base": {"name": "a", "modversion": "2.0.0", "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": "12a"}}',
            "'addon' steamworkshopid must be empty or a number",
        ),
        (
            '{"base": {"name": "a", "modversion": "2.0.0", "altnames": [],'
            ' "steamworkshopid": "0"}, "addon": {"name": "b", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "'base' steamworkshopid must be empty or a number not starting with 0",
        ),
        (
            '{"base": {"name": "a", "modversion": "2.0.0", "altnames": [],'
            ' "steamworkshopid": "0123"}, "addon": {"name": "b",'
            ' "modversion": "2.0.0", "altnames": [], "steamworkshopid": ""}}',
            "'base' steamworkshopid must be empty or a number not starting with 0",
        ),
        (
            '{"base": {"name": "a", "modversion": "2.0.0", "altnames": [],'
            ' "steamworkshopid": ""}, "addon": {"name": "a", "modversion": "2.0.0",'
            ' "altnames": [], "steamworkshopid": ""}}',
            "same name",
        ),
    ],
    ids=[
        "missing",
        "json",
        "keys",
        "array",
        "entry",
        "missing-modversion",
        "name",
        "modversion-two-parts",
        "modversion-leading-zero",
        "modversion-leading-zero-minor",
        "modversion-non-digit",
        "modversion-empty",
        "modversion-int",
        "modversion-null",
        "altnames",
        "id",
        "zero",
        "leading-zero",
        "same",
    ],
)
def test_bad_workshop_config_is_an_error(
    game: Path, tmp_path: Path, text: str | None, expected: str
) -> None:
    """Raise a clear BuildError for a missing or malformed workshop.json."""
    config = tmp_path / "workshop.json"
    if text is not None:
        config.write_text(text, encoding="utf-8")
    with pytest.raises(build.BuildError, match=re.escape(expected)):
        build.build_workshop(game, tmp_path / "ws", config_path=config)
    assert not (tmp_path / "ws").exists()


BOXA_FILE = "Items/Vanilla/Items/a.xml"
DLC_FILE = "Items/FakeDLC/Items/d.xml"


@pytest.mark.parametrize(
    ("folder", "rel", "edits", "expected"),
    [
        (
            "QualityAmmoBoxesHH",
            DLC_FILE,
            [
                (
                    b'<Item identifier="dlcbox"',
                    b'<Item identifier="boxa" tags="foo,ammobox,weapon" />'
                    b'<Item identifier="dlcbox"',
                )
            ],
            "in both packages: ['boxa']",
        ),
        (
            "QualityAmmoBoxesHH",
            DLC_FILE,
            [(b"<Item ", b"<!--Item "), (b"</Item>", b"</Item-->")],
            "QualityAmmoBoxesHH: item set differs: extra [], missing ['dlcbox']",
        ),
        (
            "QualityAmmoBoxes",
            BOXA_FILE,
            [(b'texture="Content/a.png"', b'texture="%ModDir:Fake &amp; Co%/a.png"')],
            "%ModDir: path in the base package",
        ),
        (
            "QualityAmmoBoxesHH",
            "filelist.xml",
            [(b"Home &amp; Harbor Boxes", b"Home and Harbor Boxes")],
            "QualityAmmoBoxesHH: filelist root",
        ),
    ],
    ids=["in-both", "addon-dropped", "base-moddir", "addon-name"],
)
def test_verify_workshop_catches_package_edits(
    game: Path,
    tmp_path: Path,
    folder: str,
    rel: str,
    edits: list[tuple[bytes, bytes]],
    expected: str,
) -> None:
    """Fail verify on a box in both, a missing box, a base %ModDir:, or a name."""
    out = tmp_path / "ws"
    build.build_workshop(game, out)
    for old, new in edits:
        edit_ws(out, folder, rel, old, new)
    failures, _ = verify.check_workshop(game, out, staleness=False)
    assert any(expected in f for f in failures), failures


def test_verify_workshop_catches_dlc_file_in_base(game: Path, tmp_path: Path) -> None:
    """Fail verify when a DLC item file and its entry move into the base package."""
    out = tmp_path / "ws"
    build.build_workshop(game, out)
    base, addon = out / "QualityAmmoBoxes", out / "QualityAmmoBoxesHH"
    (base / DLC_FILE).parent.mkdir(parents=True)
    (addon / DLC_FILE).rename(base / DLC_FILE)
    entry = f'  <Item file="%ModDir%/{DLC_FILE}" />\n'.encode()
    edit_ws(out, "QualityAmmoBoxesHH", "filelist.xml", entry, b"")
    edit_ws(
        out,
        "QualityAmmoBoxes",
        "filelist.xml",
        b"</contentpackage>",
        entry + b"</contentpackage>",
    )
    failures, _ = verify.check_workshop(game, out, staleness=False)
    assert (
        "QualityAmmoBoxes: item set differs: extra ['dlcbox'], missing []" in failures
    )
    assert f"QualityAmmoBoxes/{DLC_FILE}: %ModDir: path in the base package" in failures
    assert not [f for f in failures if "files on disk" in f]


@pytest.mark.skipif(not GAME_DIR.is_dir(), reason="Barotrauma is not installed")
def test_workshop_packages_match_installed_game(tmp_path: Path) -> None:
    """Build both Workshop packages from the installed game and verify them."""
    out = tmp_path / "ws"
    build.build_workshop(GAME_DIR, out)
    failures, idents = verify.check_workshop(GAME_DIR, out)
    assert failures == []
    assert (len(idents["base"]), len(idents["addon"])) == (19, 11)
    for wanted in ("defensebotammobox", "coilgunharpoonbox", "pulselaserammobox_emp"):
        assert wanted in idents["base"]
    for wanted in (
        "thalescannonammoboxchaining",
        "swarmtorpedoammobox_advanced",
        "cuttinglaserammo_basic",
    ):
        assert wanted in idents["addon"]
    assert "coilgunammobox_blanks" not in idents["base"] + idents["addon"]
