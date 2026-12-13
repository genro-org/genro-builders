# Copyright 2025 Softwell S.r.l. - SPDX-License-Identifier: Apache-2.0
"""HTML attribute serialization: every value is escaped at the
embedding point (``_format_attrs``), the composed ``style`` included.

A double quote inside a CSS value (font names, ``content``) is valid
CSS; unescaped it would close the ``style`` attribute and spill the
rest as garbage attributes — markup breakage, and an injection point
when the value comes from data.
"""
from __future__ import annotations

import os
import subprocess
import sys

import pytest

from genro_builders.contrib.html import HtmlBuilder


def _render(main_fn):
    class Page(HtmlBuilder):
        def main(self, root) -> None:
            main_fn(root)

    page = Page()
    page.create()
    return page.render(target=False)


def test_style_value_is_escaped():
    out = _render(
        lambda root: root.div("x", font_family='"Helvetica Neue", sans-serif'),
    )
    assert (
        'style="font-family: &quot;Helvetica Neue&quot;, sans-serif"' in out
    )


def test_regular_attr_value_is_escaped():
    out = _render(lambda root: root.div("x", title='a "b" & c'))
    assert 'title="a &quot;b&quot; &amp; c"' in out


def test_boolean_attr_true_emits_bare_presence():
    out = _render(lambda root: root.input(disabled=True, html_type="text"))
    assert "<input disabled" in out
    assert 'disabled="' not in out


def test_boolean_attr_false_emits_nothing():
    out = _render(lambda root: root.input(disabled=False, html_type="text"))
    assert "disabled" not in out


def test_boolean_attr_reactive_pointer_decides_presence():

    class Page(HtmlBuilder):
        def main(self, root) -> None:
            body = root.body()
            body.dataSetter("locked", False)
            body.input(disabled="^locked", html_type="text")

    page = Page(name="main")
    page.create()
    assert "disabled" not in page.render(target=False)
    # Re-render is the update model: change the datum, render again.
    page.data.set_item("locked", True)
    assert "<input disabled" in page.render(target=False)


def test_non_native_flags_keep_js_literals():
    out = _render(lambda root: root.div("x", data_loaded=False))
    assert 'data_loaded="false"' in out


def test_css_kwarg_wins_over_style_string_wherever_style_is():
    out = _render(
        lambda root: root.div("x", width="10px", style="width: 5px; color: red"),
    )
    assert 'style="width: 10px; color: red"' in out


def test_style_string_declarations_come_first():
    out = _render(lambda root: root.div("x", color="blue", style="width: 5px"))
    assert 'style="width: 5px; color: blue"' in out


def test_style_string_keeps_a_semicolon_in_quotes():
    out = _render(
        lambda root: root.div("x", style="background: url('a;b'); color: red"),
    )
    assert "style=\"background: url('a;b'); color: red\"" in out


def test_style_string_keeps_a_semicolon_in_brackets_and_comments():
    out = _render(
        lambda root: root.div(
            "x", style="background: url(a;b); /* c; d */ color: red",
        ),
    )
    assert 'style="background: url(a;b); /* c; d */ color: red"' in out


def test_style_string_entry_without_colon_raises():
    with pytest.raises(ValueError, match="malformed style declaration"):
        _render(lambda root: root.div("x", style="color: red; bad"))


_MACRO_PAGE = """
from genro_builders.contrib.html import HtmlBuilder

class Page(HtmlBuilder):
    def main(self, root):
        root.div("x", zoom=2, filter="blur(1px)", transition="all 1s",
                 transform="rotate(5deg)", shadow="1px 1px 2px black",
                 gradient="red,blue", rounded=4)

page = Page()
page.create()
print(page.render(target=False))
"""


def test_macro_order_is_the_same_in_each_process():
    outputs = set()
    for seed in ("1", "2", "3"):
        env = {**os.environ, "PYTHONHASHSEED": seed}
        result = subprocess.run(
            [sys.executable, "-c", _MACRO_PAGE],
            capture_output=True, text=True, check=True, env=env,
        )
        outputs.add(result.stdout)
    assert len(outputs) == 1
    style = outputs.pop()
    # Order of _GENRO_MACRO_NAMES: rounded, gradient, shadow, ...
    assert style.index("radius") < style.index("box-shadow") < style.index("zoom")


def test_double_equal_value_gets_no_datapath_attr():
    class Page(HtmlBuilder):
        def main(self, root) -> None:
            root.div("x", title="==foo", alt="^v")

    page = Page()
    page.create()
    out = page.render(target=False, include_datapath=True)
    assert 'data-alt-pointer="v"' in out
    assert "data-title-pointer" not in out
