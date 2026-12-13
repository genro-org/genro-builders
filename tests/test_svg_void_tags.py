# Copyright 2025 Softwell S.r.l. - SPDX-License-Identifier: Apache-2.0
"""SVG self-closing elements: only elements with no content.

An element with children in the grammar, or with text content, never
renders in the self-closing form: its content must reach the output.
"""
from __future__ import annotations

import json

import pytest

from genro_builders.contrib.svg import SvgBuilder


def _render(main_fn) -> str:
    class Page(SvgBuilder):
        def main(self, root) -> None:
            main_fn(root.svg())

    page = Page()
    page.create()
    return page.render(target=False)


def _containers(tmp_path_factory) -> list[tuple[str, str]]:
    """Each grammar element that takes children, with one allowed child."""
    path = tmp_path_factory.mktemp("grammar") / "svg.json"
    SvgBuilder.to_grammar(path)
    grammar = json.loads(path.read_text())
    abstracts = grammar["abstracts"]

    def sub_tags(decl):
        if decl.get("sub_tags") is None and decl.get("inherits_from"):
            return abstracts[decl["inherits_from"].lstrip("@")].get("sub_tags")
        return decl.get("sub_tags")

    result = []
    for name, decl in sorted(grammar["elements"].items()):
        allowed = sub_tags(decl)
        if not allowed or (decl.get("_meta") or {}).get("subbuilder"):
            continue
        child = "title" if allowed == "*" else allowed.split(",")[0]
        result.append((name, child.split("[")[0].strip()))
    return result


def test_metadata_keeps_its_text():
    out = _render(lambda svg: svg.metadata("license"))
    assert "<metadata>license</metadata>" in out


@pytest.mark.parametrize("tag", ["feDiffuseLighting", "feSpecularLighting"])
def test_lighting_primitive_keeps_its_light_source(tag):
    def main(svg):
        flt = svg.defs().filter(id="f")
        getattr(flt, tag)().fePointLight(x=1, y=2, z=3)

    out = _render(main)
    assert f'<{tag}><fePointLight x="1" y="2" z="3" /></{tag}>' in out


def test_shape_stays_self_closing():
    out = _render(lambda svg: svg.rect(x=1, width=2))
    assert '<rect x="1" width="2" />' in out


def test_every_container_keeps_its_children(tmp_path_factory):
    for tag, child in _containers(tmp_path_factory):
        out = _render(
            lambda svg, tag=tag, child=child: getattr(getattr(svg, tag)(), child)(),
        )
        assert f"<{tag}><{child}" in out, tag
        assert f"</{tag}>" in out, tag
