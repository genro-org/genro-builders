# Copyright 2025 Softwell S.r.l. - SPDX-License-Identifier: Apache-2.0
"""SvgRenderer — renderer for the SVG dialect.

Walks a source bag and produces SVG markup. SVG is XML by definition,
so void tags are always self-closing; the legacy style ``<rect />``
(space before the slash, per W3C XHTML convention followed by SVG
tools) is preserved.

Attribute names use kebab-case in SVG (``stroke-width``) but Python
identifiers can't contain hyphens. The renderer rewrites underscore
attributes listed in ``_KEBAB_ATTRS`` to their hyphenated form
(``stroke_width`` → ``stroke-width``). ``_class`` / ``_for`` map to
``class`` / ``for`` like in HTML.

``pretty=True`` produces multi-line indented output, two spaces per
level of depth — same contract as the HTML and XML renderers.
"""

from __future__ import annotations

from typing import Any

from ...renderer import RendererBase

_KEBAB_ATTRS = frozenset({
    "alignment_baseline", "baseline_shift", "clip_path", "clip_rule",
    "color_interpolation", "color_interpolation_filters", "dominant_baseline",
    "fill_opacity", "fill_rule", "flood_color", "flood_opacity",
    "font_family", "font_size", "font_size_adjust", "font_stretch",
    "font_style", "font_variant", "font_weight", "glyph_orientation_horizontal",
    "glyph_orientation_vertical", "image_rendering", "letter_spacing",
    "lighting_color", "marker_end", "marker_mid", "marker_start",
    "overline_position", "overline_thickness", "paint_order",
    "pointer_events", "shape_rendering", "stop_color", "stop_opacity",
    "strikethrough_position", "strikethrough_thickness", "stroke_dasharray",
    "stroke_dashoffset", "stroke_linecap", "stroke_linejoin",
    "stroke_miterlimit", "stroke_opacity", "stroke_width",
    "text_anchor", "text_decoration", "text_rendering",
    "underline_position", "underline_thickness", "unicode_bidi",
    "word_spacing", "writing_mode",
})

#: Elements rendered in the self-closing form ``<tag ... />``. The
#: renderer writes no content for them, so the list has only elements
#: with no children (``sub_tags=""`` in the grammar) and no text
#: content. ``metadata``, ``title`` and ``desc`` hold text;
#: ``feDiffuseLighting`` and ``feSpecularLighting`` hold a light source.
_VOID_TAGS = frozenset({
    "animate", "animateMotion", "animateTransform", "circle",
    "ellipse", "feBlend", "feColorMatrix", "feComposite",
    "feConvolveMatrix", "feDisplacementMap",
    "feDistantLight", "feDropShadow", "feFlood", "feGaussianBlur",
    "feImage", "feMergeNode", "feMorphology", "feOffset",
    "fePointLight", "feSpotLight", "feTile",
    "feTurbulence", "image", "line", "path", "polygon",
    "polyline", "rect", "set", "stop", "use",
})


class SvgRenderer(RendererBase):
    """Renderer for the SVG dialect.

    ``rendered_item`` emits the markup for one node. The walk is
    driven by the universal ``RendererBase.render`` on the base
    class: children fragments arrive already-rendered via ``item``.
    """

    mode = "svg"

    def rendered_item(
        self,
        node: Any,
        item: Any,
        runtime_attrs: dict[str, Any],
        *,
        tag: str,
        pretty: bool = False,
        depth_offset: int = 0,
        **_opts: Any,
    ) -> str:
        """Emit the SVG fragment for ``node``.

        - ``tag``/``runtime_attrs`` are already resolved by the base
          ``_handle_meta`` (render_tag and render_attributes applied).
        - ``item`` is a list of already-rendered child fragments when
          the node's value is a Bag; a leaf value otherwise (``None``
          for empty leaves).
        - Void tags use the XHTML-style self-closing form preferred
          by SVG tooling (``<rect ... />``).
        - ``pretty`` indents by wrapper-rooted depth, one node per line;
          ``depth_offset`` shifts it for the nodes of a component
          expansion, whose own root sits at 0.
        """
        attrs = self._format_attrs(runtime_attrs)
        indent = "  " * self._node_depth(node, depth_offset) if pretty else ""
        newline = "\n" if pretty else ""
        if tag in _VOID_TAGS:
            return f"{indent}<{tag}{attrs} />{newline}"
        if isinstance(item, list):
            body = "".join(item)
            return f"{indent}<{tag}{attrs}>{newline}{body}{indent}</{tag}>{newline}"
        if item is None:
            return f"{indent}<{tag}{attrs}></{tag}>{newline}"
        return (
            f"{indent}<{tag}{attrs}>{self._escape_text(item)}"
            f"</{tag}>{newline}"
        )

    def _format_attrs(self, attrs: dict[str, Any]) -> str:
        parts: list[str] = []
        for raw_name, value in attrs.items():
            name = raw_name
            if name in _KEBAB_ATTRS:
                name = name.replace("_", "-")
            elif name.startswith("xmlns_"):
                # ``xmlns_<prefix>`` is the author form of a namespace
                # declaration, as in ``XmlRenderer``: it surfaces as
                # ``xmlns:<prefix>``.
                name = "xmlns:" + name[len("xmlns_"):]
            if value is True:
                rendered = "true"
            elif value is False:
                rendered = "false"
            else:
                rendered = self._escape_attr(value)
            parts.append(f' {name}="{rendered}"')
        return "".join(parts)
