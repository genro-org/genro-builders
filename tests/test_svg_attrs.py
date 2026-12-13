# Copyright 2025 Softwell S.r.l. - SPDX-License-Identifier: Apache-2.0
"""SVG attribute names: kebab-case rewrite and namespace declarations."""
from __future__ import annotations

from genro_builders.contrib.svg import SvgBuilder


def test_svg_xmlns_prefix_becomes_a_namespace_declaration():
    class Page(SvgBuilder):
        def main(self, root) -> None:
            root.svg(xmlns_xlink="http://www.w3.org/1999/xlink", stroke_width=1)

    page = Page()
    page.create()
    out = page.render(target=False)
    assert (
        '<svg xmlns:xlink="http://www.w3.org/1999/xlink" stroke-width="1">'
        in out
    )
