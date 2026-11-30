"""Tests for the FL work: Access condition translator, macro Java generator,
macro button resolution, browser macro runner (executed with Node), and the
coverage-engine per-action macro scoring. Stdlib only; runnable with pytest or
``python converter/tests/test_macro_fl.py``.
"""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from converter.app.analyzers.access_condition import (  # noqa: E402
    ConditionError, reference_key, translate_condition, translate_expression,
    try_translate_condition,
)
from converter.app.generators.macro_service import (  # noqa: E402
    generate_macro_files, macro_index, map_action,
)
from converter.app.generators.react.ui.action_resolver import resolve_action  # noqa: E402
from converter.app.generators.react.macro_runner import generate_macro_runner_js  # noqa: E402


def _engine():
    p = ROOT / "converter" / "app" / "reporting" / "coverage_engine.py"
    spec = importlib.util.spec_from_file_location("coverage_engine_t", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules["coverage_engine_t"] = m
    spec.loader.exec_module(m)
    return m


def A(action, condition=None, **args):
    return NS(action=action, arguments=args, condition=condition)


# ------------------------------------------------------------ translator

def test_reference_keys():
    assert reference_key("[Forms]![Orders]![Qty]") == "Qty"
    assert reference_key("Forms!Orders!Qty.Value") == "Qty"
    assert reference_key("[TempVars]![User]") == "TempVars.User"
    assert reference_key("[Status]") == "Status"


def test_condition_translation_is_never_constant_true():
    js = translate_condition('[Forms]![F]![Qty] > 5 And [Status] = "Open"', "js")
    assert js == '(gt(ctx["Qty"], 5) && eq(ctx["Status"], "Open"))'
    java = translate_condition('[Forms]![F]![Qty] > 5 And [Status] = "Open"', "java")
    assert java == '(gt(ctx.get("Qty"), 5.0) && eq(ctx.get("Status"), "Open"))'
    assert "true" not in java


def test_is_null_not_nz_concat():
    assert translate_condition("[a] Is Null", "js") == 'isNull(ctx["a"])'
    assert translate_condition("[a] Is Not Null", "js") == '(!isNull(ctx["a"]))'
    assert translate_condition("Not IsNull([a])", "js") == '(!isNull(ctx["a"]))'
    assert translate_condition("Nz([a], 0) + 1 >= 3", "js") == 'ge((num(nz(ctx["a"], 0)) + num(1)), 3)'
    assert translate_expression('="Hi " & [Name]', "js") == 'str("Hi ") + str(ctx["Name"])'


def test_untranslatable_is_reported_not_guessed():
    for bad in ('[a] Like "x*"', 'DLookup("a","b")', "[a] Between 1 And 2", "MyVbaFn([a]) = 1",
                "Screen.ActiveForm = 1"):
        code, reason = try_translate_condition(bad, "java")
        assert code is None and reason, bad


# Precedence / null semantics proven by executing the translated JS in Node.
_JS_HELPERS = r"""
const isNull=(v)=>v==null||v==='';
const nz=(v,d='')=>isNull(v)?d:v;
const num=(v)=>{const n=Number(v);return v==null||v===''||Number.isNaN(n)?0:n;};
const str=(v)=>v==null?'':String(v);
const truthy=(v)=>v!=null&&v!==false&&v!==0&&v!==''&&v!=='0'&&String(v).toLowerCase()!=='false';
const cmp=(a,b)=>{if(isNull(a)||isNull(b))return null;const x=Number(a),y=Number(b);
 if(!Number.isNaN(x)&&!Number.isNaN(y))return x-y;return String(a).toLowerCase().localeCompare(String(b).toLowerCase());};
const eq=(a,b)=>{const c=cmp(a,b);return c!==null&&c===0};const ne=(a,b)=>{const c=cmp(a,b);return c!==null&&c!==0};
const lt=(a,b)=>{const c=cmp(a,b);return c!==null&&c<0};const le=(a,b)=>{const c=cmp(a,b);return c!==null&&c<=0};
const gt=(a,b)=>{const c=cmp(a,b);return c!==null&&c>0};const ge=(a,b)=>{const c=cmp(a,b);return c!==null&&c>=0};
const div=(a,b)=>{if(num(b)===0)throw new Error('div0');return num(a)/num(b)};
const len=(v)=>str(v).length,trim=(v)=>str(v).trim(),ucase=(v)=>str(v).toUpperCase(),lcase=(v)=>str(v).toLowerCase(),abs=(v)=>Math.abs(num(v));
"""


def _node():
    return shutil.which("node")


def test_translated_js_semantics_in_node():
    node = _node()
    if not node:
        print("SKIP node missing: UNVERIFIED")
        return
    cases = [
        ('[Qty] > 5 And [Status] = "Open"', {"Qty": 9, "Status": "open"}, True),
        ('[Qty] > 5 And [Status] = "Open"', {"Qty": 9, "Status": "closed"}, False),
        ('[Qty] > 5 Or [Status] = "Open"', {"Qty": 1, "Status": "Open"}, True),
        ("[a] Is Null", {}, True),
        ("[a] Is Null", {"a": "x"}, False),
        ("[a] Is Not Null", {"a": 3}, True),
        ("Not IsNull([a])", {"a": ""}, False),
        ("[a] = 1", {}, False),                     # Null = 1 is not true
        ("[a] <> 1", {}, False),                    # Null <> 1 is not true either
        ("Nz([a], 0) + 1 >= 3", {"a": 2}, True),
        ("Nz([a], 0) + 1 >= 3", {}, False),
        ("[a] + [b] * 2 = 7", {"a": 1, "b": 3}, True),   # precedence
        ("([a] + [b]) * 2 = 8", {"a": 1, "b": 3}, True),
        ('Len(Trim([n])) > 2', {"n": "  abc "}, True),
        ('[TempVars]![u] = "A" & "B"', {"TempVars.u": "ab"}, True),
        ("[a] Mod 3 = 1", {"a": 7}, True),
    ]
    for cond, ctx, want in cases:
        expr = translate_condition(cond, "js")
        out = subprocess.run(
            [node, "-e", f"{_JS_HELPERS}\nconst ctx={json.dumps(ctx)};console.log(JSON.stringify({expr}));"],
            capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, (cond, out.stderr)
        assert json.loads(out.stdout) is want, (cond, ctx, expr, out.stdout)


# ------------------------------------------------------- macro Java generator

def _macros():
    return [
        NS(name="Open Orders", is_autoexec=False, actions=[
            A("OpenForm", None, **{"Form Name": "frmOrders", "Window Mode": "0"}),
            A("MsgBox", "[Forms]![frmOrders]![Qty] > 5", Message="Big order", Title="Info"),
            A("SetValue", None, Item="[Forms]![frmOrders]![Total]", Expression="=[Qty] * 2"),
            A("RunCode", None, **{"Function Name": "ResetFilters()"}),
            A("OpenForm", None, **{"Form Name": "frmX", "Where Condition": "[ID]=1"}),
            A("Beep", '[a] Like "x*"'),
            A("Beep", "..."),
        ]),
        NS(name="AutoExec", is_autoexec=True, actions=[A("Beep")]),
    ]


def _gen():
    app = NS(macros=_macros())
    return generate_macro_files(app, "com.t")


def test_generated_java_has_real_logic_and_conditions():
    files, rows = _gen()
    svc = files["service/MacroService.java"]
    assert 'directive("openForm", "form", "frmOrders"' in svc
    assert 'if (gt(ctx.get("Qty"), 5.0)) {' in svc
    assert 'directive("msgBox", "message", "Big order"' in svc
    assert 'directive("setValue", "target", "Total", "value", (num(ctx.get("Qty")) * num(2.0)))' in svc
    assert "if (true)" not in svc and "/* " not in svc.split("class MacroService")[1].split("directive(")[0]
    assert svc.count("{") == svc.count("}")
    assert 'AUTOEXEC = "AutoExec"' in svc
    ctrl = files["controller/MacroController.java"]
    assert '@PostMapping("/{name}/run")' in ctrl and "@Valid @RequestBody MacroRequest" in ctrl
    assert "@NotNull" in files["dto/MacroRequest.java"]


def test_untranslatable_action_never_runs_unconditionally():
    files, rows = _gen()
    by = {(r["macro"], r["index"]): r for r in rows}
    assert by[("Open Orders", 0)]["status"] == "implemented"
    assert by[("Open Orders", 1)]["status"] == "implemented"
    assert by[("Open Orders", 3)]["status"] == "manual_review"      # RunCode
    assert "invokes VBA" in by[("Open Orders", 3)]["reason"]
    assert by[("Open Orders", 4)]["status"] == "manual_review"      # SQL where filter
    assert by[("Open Orders", 5)]["status"] == "manual_review"      # Like condition
    assert "Like" in by[("Open Orders", 5)]["reason"]
    # '...' continues the previous (untranslatable) condition -> also manual, not unconditional
    assert by[("Open Orders", 6)]["status"] == "manual_review"
    svc = files["service/MacroService.java"]
    seg = svc.split("MACRO-ACTION Open Orders#6")[1].split("return new MacroResult")[0]
    assert 'directive("beep")' not in seg


def test_map_action_unknown_is_manual():
    r = map_action(A("TransferSpreadsheet"))
    assert r.status == "manual_review" and "no safe web equivalent" in r.reason


# ---------------------------------------------------- coverage engine scoring

def test_engine_scores_each_macro_action_from_code():
    eng = _engine()
    files, rows = _gen()
    java = "\n".join(files.values())
    expect = {(r["macro"], r["index"]): r["status"] for r in rows}
    for (macro, i), want in expect.items():
        seg = eng._macro_action_segment(java, macro, i)
        assert seg is not None, (macro, i)
        assert eng._classify_macro_segment(seg) == want, (macro, i)
    # name mentioned but no marker -> no executable evidence
    assert eng._macro_action_segment("class X { // Open Orders }", "Open Orders", 0) is None


# ---------------------------------------------------- supportability can't drift

def test_action_statuses_match_generated_rows():
    from converter.app.generators.macro_service import action_statuses
    for m in _macros():
        rows = generate_macro_files(NS(macros=[m]), "com.t")[1]
        assert [r["status"] for r in rows] == [s["status"] for s in action_statuses(list(m.actions))]


def test_supportability_engine_no_longer_uses_handwritten_table():
    src = (ROOT / "converter" / "app" / "supportability" / "engine.py").read_text(encoding="utf-8")
    body = src.split("def _analyze_macro")[1].split("# ----------------------------------------------------------------")[0]
    code = "\n".join(l for l in body.splitlines() if not l.strip().startswith("#"))
    assert "SUPPORTED_MACRO_ACTIONS" not in code and "action_statuses" in code


# ------------------------------------------------------------ button resolver

def _btn(handler=None, code=None):
    return NS(id="cmdGo", label="Go", vba_handler=handler, vba_code=code)


def _resolve(action, macros):
    return resolve_action(action, is_bound=False, endpoint="", resolve_route=lambda t: "",
                          has_reports=False, macros=macros)


def test_macro_button_wiring():
    idx = macro_index(NS(macros=_macros()))
    assert idx["autoexec"] == {"needs_context": False, "unmapped": []}
    assert idx["open orders"]["needs_context"] is True
    p = _resolve(_btn("AutoExec"), idx)
    assert p.status == "implemented" and p.kind == "macro"
    assert p.js == 'window.accessMacros.run("AutoExec", {})'
    p = _resolve(_btn("Open Orders"), idx)
    assert p.status == "manual_review" and p.js is None and "conditions" in p.reason
    partial = macro_index(NS(macros=[NS(name="M", is_autoexec=False, actions=[
        A("Beep"), A("RunCode", None, **{"Function Name": "F()"})])]))
    p = _resolve(_btn("M"), partial)
    assert p.status == "partial" and p.js and "manual_review" in p.reason
    # backwards compatible: no macros passed -> old behaviour (disabled with reason)
    assert _resolve(_btn("AutoExec"), None).status == "manual_review"


def test_no_todo_console_warn_in_resolver_output():
    p = _resolve(_btn(None, None), {})
    assert p.js is None and "TODO" not in (p.reason or "")


# ------------------------------------------------------- browser runner (Node)

def test_macro_runner_executes_directives_in_node():
    node = _node()
    if not node:
        print("SKIP node missing: UNVERIFIED")
        return
    app = NS(forms=[NS(name="frmOrders"), NS(name="frmGhost")], macros=_macros())
    js = generate_macro_runner_js(app, lambda n: "/orders" if n == "frmOrders" else "", True)
    assert '"frmOrders": "/orders"' in js and "frmGhost" not in js
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "package.json").write_text('{"type":"module"}')
        (d / "apiClient.js").write_text(
            "export default { post: async (u, b) => ({ macro: 'M', directives: ["
            "{type:'openForm',args:{form:'frmOrders'}},{type:'openForm',args:{form:'frmGhost'}},"
            "{type:'msgBox',args:{message:'hi',title:'T'}},{type:'setValue',args:{target:'Total',value:10}},"
            "{type:'manual_review',args:{reason:'RunCode X'}},{type:'beep',args:{}}]}),"
            " get: async () => ({ macro: 'AutoExec', directives: [{type:'beep',args:{}}] }) };")
        # Vite resolves extensionless imports; bare Node ESM does not. Test copy only.
        (d / "macroRunner.js").write_text(js.replace("from './apiClient'", "from './apiClient.js'"))
        (d / "t.mjs").write_text("""
import { runMacro, runAutoExec } from './macroRunner.js';
const log = [];
const env = { navigate:(r)=>log.push(['nav',r]), back:()=>log.push(['back']),
  alert:(m,t)=>log.push(['alert',m,t]), beep:()=>log.push(['beep']),
  focus:()=>true, setValue:(t,v)=>{log.push(['set',t,v]);return true;},
  emit:(n,d)=>log.push(['emit',n]), warn:(...a)=>log.push(['warn',a.join(' ')]) };
const r = await runMacro('M', {}, env);
const a = await runAutoExec(env);
console.log(JSON.stringify({ log, applied: r.applied, auto: a.applied }));
""")
        out = subprocess.run([node, str(d / "t.mjs")], capture_output=True, text=True, timeout=60)
        assert out.returncode == 0, out.stderr
        got = json.loads(out.stdout)
        assert ["nav", "/orders"] in got["log"]
        assert ["alert", "hi", "T"] in got["log"]
        assert ["set", "Total", 10] in got["log"]
        assert ["beep"] in got["log"]
        ok = [x["ok"] for x in got["applied"]]
        assert ok == [True, False, True, True, False, True]          # ghost form + manual_review are NOT ok
        assert got["applied"][1]["reason"] == "form 'frmGhost' has no generated page"
        assert got["applied"][4]["reason"] == "RunCode X"
        assert got["auto"][0]["ok"] is True


def main():
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS", name)
            except Exception as exc:  # noqa: BLE001
                fails += 1
                print("FAIL", name, repr(exc)[:400])
    return fails


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
