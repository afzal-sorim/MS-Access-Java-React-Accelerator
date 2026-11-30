"""Exact Layout theme — faithful replica of Access forms.

Every control is placed with absolute coordinates (Access twips -> px at
96 DPI, 15 twips per px) inside its real section (Form Header / Detail /
Form Footer, using the section heights read from Access). Besides inputs and
buttons the replica draws what Access draws: free labels, rectangles, lines,
images, tab controls (working tab strip) and subform frames, using the fonts,
colours, borders, alignment and effects captured from the form design.

Behaviour is shared with the other themes: converted events, validation,
dropdown options (RowSource) and button actions come from the same resolvers.
"""
from __future__ import annotations

import json
from typing import Optional

from .classic import ClassicTheme
from ..ui.models import UIPresentation, UIField, UIShape

TWIPS_PER_PX = 15
DEFAULT_FONT = "Calibri, 'Segoe UI', Arial, sans-serif"
DEFAULT_PT = 11
BORDER_GREY = "#a6a6a6"
TAB_STRIP_PX = 24

_ALIGN = {1: "left", 2: "center", 3: "right", 4: "justify"}


# ─────────────────────────────────────────────── small pure helpers

def _px(twips) -> Optional[int]:
    return None if twips is None else int(round(float(twips) / TWIPS_PER_PX))


def _hex(value) -> Optional[str]:
    """OLE colour int (BGR) or '#rrggbb' -> '#rrggbb'; None for system/unknown colours."""
    if value is None or value == "":
        return None
    if isinstance(value, str):
        if value.startswith("#"):
            return value
        try:
            value = int(value)
        except ValueError:
            return None
    try:
        n = int(value)
    except (TypeError, ValueError):
        return None
    if n < 0:
        return None
    return f"#{n & 0xFF:02x}{(n >> 8) & 0xFF:02x}{(n >> 16) & 0xFF:02x}"


def _int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _caption(text) -> str:
    """Access caption -> display text (drop accelerator '&', keep '&&')."""
    return (text or "").replace("&&", "\x00").replace("&", "").replace("\x00", "&")


def _font_css(style: dict) -> dict:
    css = {"fontFamily": DEFAULT_FONT}
    name = style.get("font_name")
    if name:
        css["fontFamily"] = f"'{name}', {DEFAULT_FONT}"
    try:
        size = float(style.get("font_size") or DEFAULT_PT)
    except (TypeError, ValueError):
        size = DEFAULT_PT
    css["fontSize"] = f"{size:g}pt"
    weight = _int(style.get("font_weight"))
    if weight is not None and weight >= 600:
        css["fontWeight"] = "bold"
    if style.get("font_italic") in (True, 1, "True", "-1", -1):
        css["fontStyle"] = "italic"
    if style.get("font_underline") in (True, 1, "True", "-1", -1):
        css["textDecoration"] = "underline"
    align = _ALIGN.get(_int(style.get("text_align"), 0))
    if align:
        css["textAlign"] = align
    return css


def _border_css(style: dict, default_color: str, default_on: bool) -> dict:
    bs = _int(style.get("border_style"))
    on = default_on if bs is None else bs != 0
    if not on:
        return {"border": "none"}
    color = _hex(style.get("border_color")) or default_color
    bw = _int(style.get("border_width"), 0) or 0
    width = max(1, round(bw * 4 / 3)) if bw else 1
    line = {2: "dashed", 3: "dashed", 4: "dotted", 5: "dotted", 6: "dashed", 7: "dashed",
            8: "dashed"}.get(bs, "solid")
    css = {"border": f"{width}px {line} {color}"}
    effect = _int(style.get("special_effect"))
    if effect == 2:      # sunken
        css["boxShadow"] = "inset 1px 1px 2px rgba(0,0,0,0.35)"
    elif effect == 1:    # raised
        css["boxShadow"] = "inset -1px -1px 0 #808080, inset 1px 1px 0 #ffffff"
    elif effect == 4:    # shadow
        css["boxShadow"] = "2px 2px 0 rgba(0,0,0,0.5)"
    return css


def _transparent(style: dict) -> bool:
    return _int(style.get("back_style")) == 0


def _style_attr(base: dict, extras=()) -> str:
    clean = {k: v for k, v in base.items() if v is not None}
    literal = json.dumps(clean)
    if not extras:
        return "{" + literal + "}"
    return "{Object.assign({}, " + literal + ", " + ", ".join(extras) + ")}"


def _js_str(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


class ExactLayoutTheme(ClassicTheme):
    """Theme that generates exact MS Access 1:1 layouts using absolute positioning."""

    @property
    def name(self) -> str:
        return "Exact Layout (Access replica)"

    @property
    def key(self) -> str:
        return "exact"

    # ──────────────────────────────────── CSS

    def get_css(self, app_name: str, presentations: list[UIPresentation]) -> dict[str, str]:
        css_files = super().get_css(app_name, presentations)
        if "index.css" in css_files:
            css_files["index.css"] += """
/* Exact Layout Overrides */
.content { max-width: 100% !important; margin: 0 !important; }
:root {
  --color-primary: #3b82f6;
  --color-primary-dark: #2563eb;
  --color-primary-light: #60a5fa;
  --color-secondary: #10b981;
  --color-secondary-dark: #059669;
  --color-text: #1f2937;
  --color-text-muted: #6b7280;
  --color-border: #e5e7eb;
  --color-bg: #f3f4f6;
  --color-white: #ffffff;
}
body, .app { background: var(--color-bg) !important; color: var(--color-text) !important; }
.navbar { background: var(--color-white) !important; border-bottom: 1px solid var(--color-border) !important; box-shadow: 0 1px 2px 0 rgba(0,0,0,0.05) !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }
.navbar a { color: var(--color-text-muted) !important; }
.navbar a:hover { color: var(--color-primary) !important; }

/* Access replica canvas */
.access-form-canvas input, .access-form-canvas select, .access-form-canvas textarea, .access-form-canvas button { margin: 0; }
.access-form-canvas input:focus, .access-form-canvas select:focus, .access-form-canvas textarea:focus { outline: 2px solid #3b82f6; outline-offset: -1px; }
.access-form-canvas textarea { resize: none; }
.access-form-canvas button:disabled { cursor: not-allowed; opacity: 0.6; }
"""
        return css_files

    # ──────────────────────────────────── geometry

    @staticmethod
    def _has_geometry(p: UIPresentation) -> bool:
        return any(f.left is not None and f.top is not None for f in p.fields) or \
            any(a.left is not None and a.top is not None for a in p.actions) or \
            any(s.left is not None and s.top is not None for s in (p.shapes or []))

    def _layout(self, p: UIPresentation) -> dict:
        """Section offsets/heights (twips) and overall canvas size (px)."""
        bottoms: dict[int, int] = {}
        right = 0

        def note(sec, left, top, width, height):
            nonlocal right
            if top is None:
                return
            s = sec if sec is not None else 0
            bottoms[s] = max(bottoms.get(s, 0), top + (height or 0))
            if left is not None:
                right = max(right, left + (width or 0))

        for f in p.fields:
            note(f.section, f.left, f.top, f.width, f.height)
            if f.label_top is not None:
                note(f.label_section if f.label_section is not None else f.section,
                     f.label_left, f.label_top, f.label_width, f.label_height)
        for a in p.actions:
            note(a.section, a.left, a.top, a.width, a.height)
        for s in (p.shapes or []):
            note(s.section, s.left, s.top, s.width, s.height)

        declared = p.section_heights or {}
        offsets: dict = {}
        heights: dict[int, int] = {}
        y = 0
        for sec in (3, 1, 0, 2, 4):              # page header, form header, detail, form footer, page footer
            content = bottoms.get(sec, 0)
            if sec in (3, 4):
                h = content + 60 if content else 0
            else:
                d = _int(declared.get(sec) or declared.get(str(sec)), 0) or 0
                h = max(d, content) if (d or content) else 0
                if h and not d:
                    h += 120
            offsets[sec] = y
            heights[sec] = h
            y += h
        offsets[None] = offsets[0]
        width_px = max(_px(p.form_width) or 0, _px(right + 120) or 0, 320)
        return {"offsets": offsets, "heights": heights,
                "width": width_px, "height": max(_px(y) or 0, 120)}

    @staticmethod
    def _pos(layout: dict, left, top, width, height, section) -> Optional[dict]:
        if left is None or top is None:
            return None
        off = layout["offsets"].get(section if section is not None else 0, layout["offsets"][0])
        css = {"position": "absolute", "left": _px(left), "top": _px(top + off), "boxSizing": "border-box"}
        if width is not None:
            css["width"] = _px(width)
        if height is not None:
            css["height"] = _px(height)
        return css

    # ──────────────────────────────────── context

    def _context(self, p: UIPresentation, endpoint: str, ev: dict, vp, opt: dict) -> dict:
        shapes = list(p.shapes or [])
        pages_by_tab: dict[str, list[UIShape]] = {}
        for s in shapes:
            if s.kind == "tab_page":
                pages_by_tab.setdefault(s.style.get("tab_control") or "", []).append(s)
        for pages in pages_by_tab.values():
            pages.sort(key=lambda s: _int(s.style.get("page_index"), 0) or 0)
        tab_of_page = {s.id: (s.style.get("tab_control") or "") for s in shapes if s.kind == "tab_page"}
        return {
            "layout": self._layout(p),
            "ev": ev, "vp": vp, "opt": opt,
            "ui_controlled": ev["uses_ui"],
            "pages_by_tab": pages_by_tab,
            "tab_of_page": tab_of_page,
            "groups": {f.id: f for f in p.fields},
            "plans": self._plans_for(p, endpoint),
        }

    @staticmethod
    def _tab_extra(ctx: dict, style: dict) -> list[str]:
        page = (style or {}).get("tab_page")
        if not page:
            return []
        tab = ctx["tab_of_page"].get(page, "")
        return [f"(activeTabs[{_js_str(tab)}] === {_js_str(page)} ? null : {{ display: 'none' }})"]

    # ──────────────────────────────────── element renderers

    def _text_node(self, text: str, geo: dict, style: dict, fore, back, ctx: dict,
                   tag: str = "div", html_for: str = "", z: int = 2, extras=(),
                   js_expr: str = "") -> str:
        css = dict(geo)
        css.update(_font_css(style))
        css["color"] = fore or "#000000"
        css["zIndex"] = z
        css["padding"] = "0 2px"
        css["margin"] = 0
        css["lineHeight"] = "1.2"
        css["overflow"] = "hidden"
        css["whiteSpace"] = "pre-wrap"
        if back and not _transparent(style):
            css["backgroundColor"] = back
        css.update(_border_css(style, "#000000", default_on=False))
        attr = f' htmlFor="{html_for}"' if html_for else ""
        content = js_expr or _js_str(text)
        return (f"\n                <{tag}{attr} style={_style_attr(css, list(extras))}>"
                f"{{{content}}}</{tag}>")

    def _shape_jsx(self, s: UIShape, ctx: dict) -> str:
        if not s.visible or s.kind == "tab_page":
            return ""
        geo = self._pos(ctx["layout"], s.left, s.top, s.width, s.height, s.section)
        if geo is None:
            return ""
        extras = self._tab_extra(ctx, {"tab_page": s.parent} if s.parent else {})
        st = s.style or {}
        back = _hex(s.back_color)
        fore = _hex(s.fore_color)
        if s.kind == "label":
            return self._text_node(_caption(s.caption), geo, st, fore, back, ctx, extras=extras)
        if s.kind == "rectangle":
            css = dict(geo)
            css.update(_border_css(st, "#000000", default_on=True))
            css["backgroundColor"] = back if (back and _int(st.get("back_style"), 0) != 0) else "transparent"
            css["zIndex"] = 1
            css["pointerEvents"] = "none"
            return f"\n                <div style={_style_attr(css, extras)}></div>"
        if s.kind == "line":
            css = dict(geo)
            color = _hex(st.get("border_color")) or fore or "#000000"
            bw = _int(st.get("border_width"), 0) or 0
            thick = max(1, round(bw * 4 / 3)) if bw else 1
            horizontal = (s.height or 0) <= (s.width or 0)
            css["height"] = 0 if horizontal else css.get("height")
            css["width"] = css.get("width") if horizontal else 0
            css["borderTop" if horizontal else "borderLeft"] = f"{thick}px solid {color}"
            css["zIndex"] = 1
            return f"\n                <div style={_style_attr(css, extras)}></div>"
        if s.kind == "image":
            css = dict(geo)
            css.update(_border_css(st, "#a6a6a6", default_on=False))
            css["backgroundColor"] = back if (back and _int(st.get("back_style"), 0) != 0) else "transparent"
            css["zIndex"] = 1
            title = _js_str(f"Image '{s.id}' (picture not embedded in the migrated app)")
            return (f"\n                <div role=\"img\" aria-label={{{_js_str(s.id)}}} "
                    f"title={{{title}}} style={_style_attr(css, extras)}></div>")
        if s.kind == "subform":
            css = dict(geo)
            css.update({"border": f"1px solid {BORDER_GREY}", "backgroundColor": back or "#ffffff",
                        "zIndex": 1, "display": "flex", "alignItems": "center",
                        "justifyContent": "center", "color": "#6b7280",
                        "fontFamily": DEFAULT_FONT, "fontSize": "10pt"})
            label = f"Subform: {st.get('source_object') or s.caption or s.id}"
            return f"\n                <div style={_style_attr(css, extras)}>{{{_js_str(label)}}}</div>"
        if s.kind == "tab_control":
            return self._tab_control_jsx(s, geo, ctx, extras)
        return ""

    def _tab_control_jsx(self, s: UIShape, geo: dict, ctx: dict, extras) -> str:
        pages = ctx["pages_by_tab"].get(s.id, [])
        st = s.style or {}
        outer = dict(geo)
        outer.update({"border": f"1px solid {BORDER_GREY}", "zIndex": 1,
                      "backgroundColor": _hex(s.back_color) if (s.back_color and _int(st.get("back_style"), 1) != 0)
                      else "#ffffff"})
        font = _font_css(st)
        buttons = []
        for pg in pages:
            btn = {"padding": "0 14px", "height": TAB_STRIP_PX, "border": f"1px solid {BORDER_GREY}",
                   "borderBottom": "none", "marginRight": 2, "cursor": "pointer"}
            btn.update(font)
            btn["color"] = _hex(pg.fore_color) or _hex(s.fore_color) or "#000000"
            active_css = _style_attr({**btn, "backgroundColor": "#ffffff", "fontWeight": "bold"})
            idle_css = _style_attr({**btn, "backgroundColor": "#e6e6e6"})
            buttons.append(
                f"\n                    <button type=\"button\" "
                f"onClick={{() => setActiveTabs((prev) => ({{ ...prev, [{_js_str(s.id)}]: {_js_str(pg.id)} }}))}} "
                f"style={{activeTabs[{_js_str(s.id)}] === {_js_str(pg.id)} ? {active_css[1:-1]} : {idle_css[1:-1]}}}>"
                f"{{{_js_str(_caption(pg.caption) or pg.id)}}}</button>")
        strip = {"display": "flex", "alignItems": "flex-end", "height": TAB_STRIP_PX,
                 "borderBottom": f"1px solid {BORDER_GREY}", "backgroundColor": "#f3f3f3"}
        return (f"\n                <div style={_style_attr(outer, extras)}>"
                f"\n                  <div style={_style_attr(strip)}>{''.join(buttons)}\n                  </div>"
                f"\n                </div>")

    def _action_jsx(self, a, plan, ctx: dict) -> str:
        geo = self._pos(ctx["layout"], a.left, a.top, a.width, a.height, a.section)
        if geo is None:
            return ""
        st = a.style or {}
        css = dict(geo)
        css.update(_font_css(st))
        css.update({
            "color": _hex(a.fore_color) or "#000000",
            "backgroundColor": _hex(a.back_color) or "#e1e1e1",
            "display": "flex", "alignItems": "center", "justifyContent": "center",
            "textAlign": "center", "padding": "0 4px", "overflow": "hidden",
            "whiteSpace": "normal", "lineHeight": "1.1", "cursor": "pointer", "zIndex": 3,
        })
        css.update(_border_css(st, "#adadad", default_on=True))
        css.setdefault("border", "1px solid #adadad")
        if _transparent(st):
            css["backgroundColor"] = "transparent"
        label = _caption(plan.label or a.label)
        extras = self._tab_extra(ctx, st)
        if plan.js:
            title = f" title={{{_js_str(plan.reason)}}}" if plan.reason else ""
            handler = f" onClick={{() => {plan.js}}}"
            disabled = "" if a.enabled else " disabled"
        else:
            title = f" title={{{_js_str('Not migrated: ' + (plan.reason or 'no web equivalent'))}}}"
            handler, disabled = "", " disabled"
        return (f"\n                <button type=\"button\"{handler}{disabled}{title} "
                f"style={_style_attr(css, extras)}>{{{_js_str(label)}}}</button>")

    # field value helpers

    def _expression_js(self, f: UIField) -> str:
        """JS expression for a calculated control, or '' when it cannot be translated."""
        from ....expressions import translate, ExprKind
        src = (f.data_source or f.default_value or "").strip()
        if not src:
            return "''"
        body = src[1:].strip() if src.startswith("=") else src
        low = body.replace(" ", "").lower()
        if low == "date()":
            return "new Date().toLocaleDateString()"
        if low == "now()":
            return "new Date().toLocaleString()"
        try:
            t = translate(src)
        except Exception:
            return "''"
        if t.js and not t.is_unsupported and t.kind in (
                ExprKind.STRING_LITERAL, ExprKind.NUMERIC_LITERAL, ExprKind.FIELD_REF):
            return f"String(({t.js}) ?? '')"
        return "''"

    def _field_nodes(self, f: UIField, ctx: dict) -> str:
        ftype = f.field_type.value
        if ftype == "hidden":
            return ""
        key = self._field_key(f)
        ui_controlled = ctx["ui_controlled"]
        if not f.visible and not ui_controlled:
            return ""
        st = f.style or {}
        ctype = st.get("control_type", "")
        extras = self._tab_extra(ctx, st)
        parts: list[str] = []

        # caption label (own position in the design)
        if f.label_left is not None and f.label_top is not None and f.label_text:
            lgeo = self._pos(ctx["layout"], f.label_left, f.label_top, f.label_width, f.label_height,
                             f.label_section if f.label_section is not None else f.section)
            if lgeo:
                ls = f.label_style or {}
                parts.append(self._text_node(_caption(f.label_text), lgeo, ls, _hex(ls.get("_fore")),
                                             _hex(ls.get("_back")), ctx, tag="label", html_for=key,
                                             extras=extras))

        geo = self._pos(ctx["layout"], f.left, f.top, f.width, f.height, f.section)
        if geo is None:
            return "".join(parts)

        fore, back = _hex(f.fore_color), _hex(f.back_color)
        base = dict(geo)
        base.update(_font_css(st))
        base["color"] = fore or "#000000"
        base["zIndex"] = 2
        base["margin"] = 0

        # state-driven attributes
        dis = []
        if f.readonly or f.is_expression or not f.enabled:
            dis.append(" disabled")
        elif ui_controlled:
            dis.append(f" disabled={{!isEnabled({_js_str(key)})}}")
        plan = ctx["opt"]["plans"].get(key) if ftype == "select" else None
        options_jsx = ""
        if plan is not None:
            if plan.status == "implemented":
                options_jsx = (f"\n                  {{optionsFor({_js_str(key)}, formData.{key}).map((o) => "
                               f"<option key={{String(o.value)}} value={{o.value}}>{{o.label}}</option>)}}")
                if plan.kind == "table" and not dis and not ui_controlled:
                    dis.append(" disabled={optionState.loading}")
            elif not dis and not ui_controlled:
                dis.append(" disabled")
        err_extra = []
        err_attr = ""
        if key in ctx["vp"].keys:
            err_extra.append(f"(errors[{_js_str(key)}] ? {{ borderColor: '#d32f2f', outline: '1px solid #d32f2f' }} : null)")
            err_attr = f" title={{errors[{_js_str(key)}] || undefined}}"
        wiring = " " + " ".join(ctx["ev"]["wiring"].get(key, [])) if ctx["ev"]["wiring"].get(key) else ""
        common = f' id="{key}" name="{key}"{err_attr}{wiring}{"".join(dis)}'
        all_extras = extras + err_extra

        def boxed(align_default=None, bg_default="#ffffff"):
            css = dict(base)
            css.update(_border_css(st, BORDER_GREY, default_on=True))
            css["padding"] = "0 3px"
            css["backgroundColor"] = ("transparent" if _transparent(st) else (back or bg_default))
            if align_default and "textAlign" not in css:
                css["textAlign"] = align_default
            return css

        if ctype == "OptionGroup":
            css = dict(base)
            css.update(_border_css(st, "#a6a6a6", default_on=True))
            css["backgroundColor"] = "transparent"
            css["zIndex"] = 1
            css["pointerEvents"] = "none"
            parts.append(f"\n                <div style={_style_attr(css, extras)}></div>")
        elif ftype == "checkbox":
            small = {k: v for k, v in base.items() if k in ("position", "left", "top", "zIndex", "margin")}
            small.update({"width": 14, "height": 14})
            parts.append(
                f"\n                <input type=\"checkbox\"{common} checked={{!!formData.{key}}} "
                f"onChange={{handleChange}} style={_style_attr(small, all_extras)} />")
        elif ctype == "OptionButton" or ftype == "radio":
            group = ctx["groups"].get(st.get("parent") or "")
            gkey = self._field_key(group) if group is not None else key
            value = st.get("option_value", 1)
            css = {k: v for k, v in base.items() if k in ("position", "left", "top", "zIndex", "margin")}
            css.update({"width": 14, "height": 14})
            parts.append(
                f"\n                <input type=\"radio\" id=\"{key}\" name=\"{gkey}\" value={{{_js_str(str(value))}}} "
                f"checked={{String(formData.{gkey} ?? '') === {_js_str(str(value))}}} "
                f"onChange={{handleChange}}{err_attr}{wiring}{''.join(dis)} style={_style_attr(css, all_extras)} />")
        elif ftype == "toggle":
            css = boxed()
            css.update({"backgroundColor": back or "#e1e1e1", "textAlign": "center", "cursor": "pointer"})
            caption = _caption(st.get("caption") or f.label or f.id)
            pressed = ("(formData.%s ? { boxShadow: 'inset 1px 1px 3px rgba(0,0,0,0.5)' } : null)" % key)
            toggle_js = ("handleChange({ target: { name: %s, type: 'checkbox', checked: !formData.%s } })"
                         % (_js_str(key), key))
            parts.append(
                f"\n                <button type=\"button\" id=\"{key}\" aria-pressed={{!!formData.{key}}}"
                f"{''.join(dis)} onClick={{() => {toggle_js}}} "
                f"style={_style_attr(css, all_extras + [pressed])}>"
                f"{{{_js_str(caption)}}}</button>")
        elif ftype == "select":
            css = boxed()
            if ctype == "ListBox":
                rows = max(2, int((f.height or 600) / 255))
                parts.append(
                    f"\n                <select{common} size={{{rows}}} value={{formData.{key} ?? ''}} "
                    f"onChange={{handleChange}} style={_style_attr(css, all_extras)}>{options_jsx}\n                </select>")
            else:
                parts.append(
                    f"\n                <select{common} value={{formData.{key} ?? ''}} onChange={{handleChange}} "
                    f"style={_style_attr(css, all_extras)}>\n                  <option value=\"\"></option>{options_jsx}\n                </select>")
        elif ftype == "label":
            parts.append(self._text_node("", geo, st, fore, back, ctx, extras=extras,
                                         js_expr=f"String(formData.{key} ?? '')"))
        elif f.is_expression or ftype == "computed":
            css = boxed(bg_default="#ffffff")
            parts.append(
                f"\n                <input type=\"text\"{common} readOnly value={{{self._expression_js(f)}}} "
                f"style={_style_attr(css, all_extras)} />")
        elif ftype == "textarea":
            css = boxed()
            css["padding"] = "2px 3px"
            parts.append(
                f"\n                <textarea{common} value={{formData.{key} ?? ''}} onChange={{handleChange}} "
                f"style={_style_attr(css, all_extras)} />")
        else:
            input_type = "file" if ftype == "file" else self._field_type_to_input(f)
            numeric = ftype in ("number", "currency")
            css = boxed("right" if numeric else None)
            step = ' step="any"' if numeric else ""
            parts.append(
                f"\n                <input type=\"{input_type}\"{step}{common} value={{formData.{key} ?? ''}} "
                f"onChange={{handleChange}} style={_style_attr(css, all_extras)} />")

        body = "".join(parts)
        if ui_controlled:
            return f"\n                {{isVisible({_js_str(key)}) && (<>{body}\n                </>)}}"
        return body

    # ──────────────────────────────────── canvas

    def _canvas_jsx(self, p: UIPresentation, ctx: dict) -> str:
        layout = ctx["layout"]
        parts: list[str] = []
        # section backgrounds
        for sec, h in layout["heights"].items():
            colour = (p.section_colors or {}).get(sec)
            if h > 0 and colour:
                css = {"position": "absolute", "left": 0, "top": _px(layout["offsets"][sec]),
                       "width": "100%", "height": _px(h), "backgroundColor": colour, "zIndex": 0}
                parts.append(f"\n                <div style={_style_attr(css)}></div>")
        # structural shapes first (they sit behind inputs)
        order = {"rectangle": 0, "image": 0, "line": 0, "subform": 0, "tab_control": 0, "label": 1}
        for s in sorted(p.shapes or [], key=lambda s: order.get(s.kind, 1)):
            parts.append(self._shape_jsx(s, ctx))
        for f in p.fields:
            parts.append(self._field_nodes(f, ctx))
        for a, plan in zip(p.actions, ctx["plans"]):
            parts.append(self._action_jsx(a, plan, ctx))
        bg = _hex(p.back_color) or (p.section_colors or {}).get(0) or "#ffffff"
        canvas = {"position": "relative", "width": layout["width"], "height": layout["height"],
                  "backgroundColor": bg, "border": f"1px solid {BORDER_GREY}", "boxSizing": "content-box",
                  "overflow": "hidden", "fontFamily": DEFAULT_FONT, "fontSize": f"{DEFAULT_PT}pt",
                  "color": "#000000"}
        return (f"<div className=\"access-form-canvas exact-layout-container\" style={_style_attr(canvas)}>"
                + "".join(parts) + "\n            </div>")

    def _tabs_state(self, ctx: dict) -> str:
        initial = {tab: pages[0].id for tab, pages in ctx["pages_by_tab"].items() if pages}
        if not initial:
            return "    const activeTabs = {};\n    const setActiveTabs = () => {};\n"
        return f"    const [activeTabs, setActiveTabs] = useState({json.dumps(initial)});\n"

    def _title_bar(self, p: UIPresentation, text_expr: str) -> str:
        css = {"margin": "0 0 6px", "fontFamily": DEFAULT_FONT, "fontSize": "14px", "fontWeight": 600,
               "color": "#1f2937"}
        return f"<h1 style={_style_attr(css)}>{text_expr}</h1>"

    # ──────────────────────────────────── pages

    def render_form_page(self, presentation, endpoint, api_name, helper_imports):
        if not presentation.record_source or not api_name:
            return self.render_dashboard_page(presentation, endpoint, api_name, helper_imports)
        if not self._has_geometry(presentation):
            return super().render_form_page(presentation, endpoint, api_name, helper_imports)

        page_name = self._to_pascal(presentation.screen_id.replace("frm", ""))
        ev = self._event_support(presentation)
        vp = self._validation_for(presentation)
        opt = self._options_support(presentation)
        ctx = self._context(presentation, endpoint, ev, vp, opt)
        canvas = self._canvas_jsx(presentation, ctx)

        opt_decls = (opt["decls"] + "\n") if opt["active"] else ""
        validate_decl = (vp.js + "\n") if vp.active else ""
        validate_gate = ("        const validationErrors = validate(formData);\n"
                         "        setErrors(validationErrors);\n"
                         "        if (Object.keys(validationErrors).length > 0) return;\n") if vp.active else ""
        fk_js = self._fk_flatten_js(presentation)
        load_expr = "flattenForeignKeys(data)" if fk_js else "data"
        if ev["load_js"]:
            load_expr = f"{ev['load_js']}({load_expr})"
        change_decl = (self.HANDLE_CHANGE_WITH_HOOKS if ev["hooks"] else
                       "    const handleChange = (e) => {\n"
                       "        const { name, value, type, checked } = e.target;\n"
                       "        setFormData(prev => ({\n"
                       "            ...prev,\n"
                       "            [name]: type === 'checkbox' ? checked : value\n"
                       "        }));\n"
                       "    };\n")
        new_record_load = (f"    useEffect(() => {{\n        if (!isEdit) setFormData({ev['load_js']}({{}}));\n    }}, [isEdit]);\n\n"
                           if ev["load_js"] else "")
        ev_decls = ev["decls"] + "\n" if ev["decls"] else ""
        title = self._title_bar(
            presentation, f"{{isEdit ? 'Edit' : 'New'}} {{{_js_str(presentation.screen_name)}}}")

        return f"""import React, {{ useState, useEffect }} from 'react';
import {{ useNavigate, useParams }} from 'react-router-dom';
import {{ getById, create, update }} from '../services/{api_name}Service';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
{opt["imports"]}
{fk_js}
export default function {page_name}FormPage() {{
    const {{ id }} = useParams();
    const navigate = useNavigate();
    const isEdit = Boolean(id) && id !== 'new';
    const [formData, setFormData] = useState({{}});
    const [loading, setLoading] = useState(isEdit);
    const [error, setError] = useState(null);
    const [errors, setErrors] = useState({{}});
    const [submitError, setSubmitError] = useState(null);
{self._tabs_state(ctx)}
    useEffect(() => {{
        if (isEdit) {{
            getById(id)
                .then(data => setFormData({load_expr}))
                .catch(err => setError(err.message))
                .finally(() => setLoading(false));
        }}
    }}, [id, isEdit]);

{opt_decls}{new_record_load}{ev_decls}{validate_decl}{change_decl}
    const handleSubmit = async (e) => {{
        e.preventDefault();
        setSubmitError(null);
{validate_gate}        try {{
            if (isEdit) await update(id, formData);
            else await create(formData);
            navigate('/{endpoint}');
{self.SUBMIT_ERROR_HANDLING}    }};

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={{error}} />;

    return (
        <div className="{page_name.lower()}-form" style={{{{ padding: 12, overflow: 'auto' }}}}>
            {title}
            {{submitError && <ErrorMessage message={{submitError}} />}}
{opt["error_jsx"]}            <form onSubmit={{handleSubmit}} noValidate>
            {canvas}
                <div style={{{{ display: 'flex', gap: 8, marginTop: 10 }}}}>
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={{() => navigate('/{endpoint}')}}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}}
"""

    def render_dashboard_page(self, presentation, endpoint="", api_name="", helper_imports=""):
        if not self._has_geometry(presentation):
            return super().render_dashboard_page(presentation, endpoint, api_name, helper_imports)

        page_name = self._to_pascal(presentation.screen_id.replace("frm", ""))
        ev = self._event_support(presentation)
        vp = self._validation_for(presentation)
        opt = self._options_support(presentation)
        ctx = self._context(presentation, endpoint, ev, vp, opt)
        canvas = self._canvas_jsx(presentation, ctx)
        needs_navigate = self._action_plans_need_navigate(presentation, endpoint) or ev["needs_navigate"]
        nav_import = "import { useNavigate } from 'react-router-dom';\n" if needs_navigate else ""
        nav_decl = "    const navigate = useNavigate();\n" if needs_navigate else ""
        change_decl = (self.HANDLE_CHANGE_WITH_HOOKS if ev["hooks"] else
                       "    const handleChange = (e) => {\n"
                       "        const { name, value, type, checked } = e.target;\n"
                       "        setFormData((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));\n"
                       "    };\n")
        load_effect = (f"    useEffect(() => {{ setFormData({ev['load_js']}(formData)); }}, []);\n"
                       if ev["load_js"] else "")
        title = self._title_bar(presentation, f"{{{_js_str(presentation.screen_name)}}}")

        return f"""import React, {{ useState, useEffect }} from 'react';
{nav_import}{opt["imports"]}
export default function {page_name}Page() {{
{nav_decl}    const [formData, setFormData] = useState({{}});
    const [errors] = useState({{}});
{self._tabs_state(ctx)}{opt["decls"]}{ev["decls"]}{change_decl}{load_effect}
    return (
        <div className="{page_name.lower()}-dashboard" style={{{{ padding: 12, overflow: 'auto' }}}}>
            {title}
{opt["error_jsx"]}            <form onSubmit={{(e) => e.preventDefault()}} noValidate>
            {canvas}
            </form>
        </div>
    );
}}
"""
