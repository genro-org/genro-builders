# 06 — Data presentation

The data is only the value: it can come from a database read. The
builders never format a value. On the Source node, `format`, `mask`,
`locale`, `places` and `dtype` are plain attributes: the application
that consumes the output reads them and formats the value. A `mask` on
the data node has no effect on the render.

## `_wdg` — exception attributes that travel with the datum

```python
data.set_item("temperature", 39.2, _wdg={"color": "red"})
...
body.div("^temperature", color="gray")
```

`_wdg` is a dict of attributes the datum carries onto the element that
reads it as its value. On collision the datum **wins**: what travels
with the data is the exception (the alarm color), and the exception
beats the recipe's static default — the div is red, not gray.

## Template inputs — composed in the recipe, consumed, not emitted

```python
body.div("sized box", w="^box_width", width="${w}px", border="1px solid")
```

An attribute referenced by a `${...}` template of the same node is a
template input: the expansion consumes it and it is never emitted. The
name is free (`w`, `foo`); the usage, visible in the recipe, marks it.
This is the canonical idiom for "computed datum + authored unit" —
units are the author's responsibility, the framework never infers them.

## Output

See `output.html`.
