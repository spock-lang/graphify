from __future__ import annotations

from pathlib import Path

from graphify.extractors.markdown import extract_markdown


def test_ref_defs_prescan_respects_tilde_and_nested_backtick_fences(tmp_path: Path) -> None:
    """CommonMark fences (~~~, 4-backtick with nested ```, inline ```code```) must not
    desync the reference-link pre-scanner or leak fake definitions."""
    (tmp_path / "real.md").write_text("# Real\n")
    (tmp_path / "fake_tilde.md").write_text("# Fake Tilde\n")
    (tmp_path / "fake_nested.md").write_text("# Fake Nested\n")

    doc = tmp_path / "doc.md"
    doc.write_text(
        "# Doc\n\n"
        "See [real ref][real] and [tilde ref][ft] and [nested ref][fn].\n\n"
        "~~~markdown\n"
        "[ft]: ./fake_tilde.md\n"
        "~~~\n\n"
        "````markdown\n"
        "```python\n"
        "[fn]: ./fake_nested.md\n"
        "```\n"
        "````\n\n"
        "```inline_code``` mentions code.\n\n"
        "[real]: ./real.md\n"
    )
    res = extract_markdown(doc)
    ref_targets = [e["target"] for e in res["edges"] if e["relation"] == "references"]
    assert any("real_md" in t for t in ref_targets), f"Real ref lost! edges={ref_targets}"
    assert not any("fake_tilde" in t for t in ref_targets), f"Leaked tilde fence def! {ref_targets}"
    assert not any("fake_nested" in t for t in ref_targets), f"Leaked nested fence def! {ref_targets}"


def test_inline_code_spans_do_not_emit_phantom_links(tmp_path: Path) -> None:
    """Links and wikilinks inside backtick inline code spans must not create reference edges."""
    (tmp_path / "real.md").write_text("# Real\n")
    doc = tmp_path / "guide.md"
    doc.write_text(
        "# Guide\n\n"
        "Write `[[NotALink]]` or `[not a link](./phantom.md)` or `![img](./phantom.png)`.\n"
        "See also [[real]].\n"
    )
    res = extract_markdown(doc)
    ref_targets = [e["target"] for e in res["edges"] if e["relation"] == "references"]
    assert any("real_md" in t for t in ref_targets)
    assert not any("notalink" in t for t in ref_targets), f"Phantom wikilink from code span! {ref_targets}"
    assert not any("phantom" in t for t in ref_targets), f"Phantom inline link from code span! {ref_targets}"
    img_cites = [c["path"] for c in res["raw_calls"] if c.get("file_link")]
    assert not any("phantom" in p for p in img_cites), f"Phantom image from code span! {img_cites}"
