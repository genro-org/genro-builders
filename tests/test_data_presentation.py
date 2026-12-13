# Copyright 2025 Softwell S.r.l. - SPDX-License-Identifier: Apache-2.0
"""Data-side presentation: ``_wdg`` travels with the datum; values are
never formatted.

The builders do not format values. A ``mask`` or ``format`` attribute on
a data node has no effect on the render. On a Source node, ``format``,
``mask``, ``locale``, ``places`` and ``dtype`` are plain attributes: the
consumer (an application) reads them and formats the value.
"""
from __future__ import annotations

from genro_builders.contrib.html import HtmlBuilder


def _mounted(page_cls):
    page = page_cls(name="main")
    page.create()
    return page


def test_data_mask_does_not_format_the_value():
    class Page(HtmlBuilder):
        def main(self, root) -> None:
            body = root.body()
            body.dataSetter("price", 1234.5, mask="€ %s", format="#,##0.00")
            body.div("^price")
            body.div("x", title="^price")

    out = _mounted(Page).render(target=False)
    assert "<div>1234.5</div>" in out
    assert 'title="1234.5"' in out


def test_node_format_options_are_plain_attributes():
    class Page(HtmlBuilder):
        def main(self, root) -> None:
            body = root.body()
            body.dataSetter("price", 1234.5)
            body.div("^price", format="#,##0.00", mask="€ %s", locale="it-IT")

    out = _mounted(Page).render(target=False)
    assert (
        '<div format="#,##0.00" mask="€ %s" locale="it-IT">1234.5</div>'
        in out
    )


def test_wdg_attributes_travel_with_the_datum_and_win():
    class Page(HtmlBuilder):
        def main(self, root) -> None:
            body = root.body()
            body.dataSetter(
                "temperatura", 39.2,
                _wdg={"color": "red", "font_weight": "bold"},
            )
            # the recipe says blue; the datum carries the exception: red wins
            body.div("^temperatura", color="blue")

    out = _mounted(Page).render(target=False)
    assert '<div style="color: red; font-weight: bold">39.2</div>' in out


def test_wdg_does_not_travel_on_attribute_pointers():
    class Page(HtmlBuilder):
        def main(self, root) -> None:
            body = root.body()
            body.dataSetter("temp", 10, _wdg={"color": "red"})
            body.div("x", title="^temp")

    out = _mounted(Page).render(target=False)
    assert 'title="10"' in out
    assert "color" not in out
