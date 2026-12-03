package com.generated.app.service;

import com.generated.app.dto.MacroDirective;
import com.generated.app.dto.MacroResult;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.NoSuchElementException;

/**
 * Executes converted Access macros. Each method returns the directives the
 * browser must apply; conditions are evaluated here with Access null rules.
 * Generated from the Access macro definitions; do not edit by hand.
 */
@Service
public class MacroService {

    public static final List<String> MACRO_NAMES = List.of("mcrOpenTasks", "mcrExitApplication", "mcrOpenAppointments", "mcrPreviewPeopleDirectory", "mcrCloseActiveWindow", "mcrOpenDashboard", "mcrOpenMainMenu", "mcrWelcome", "mcrOpenPeopleDirectory", "mcrAutoExec", "mcrPreviewBirthdays");
    /** Name of the macro Access would run on startup, or null. */
    public static final String AUTOEXEC = null;

    public List<String> names() {
        return MACRO_NAMES;
    }

    public MacroResult run(String name, Map<String, Object> ctx) {
        Map<String, Object> context = ctx == null ? Map.of() : ctx;
        return dispatch(name, context);
    }

    private MacroResult dispatch(String name, Map<String, Object> ctx) {
        return switch (name) {
            case "mcrOpenTasks" -> runMcropentasks(ctx);
            case "mcrExitApplication" -> runMcrexitapplication(ctx);
            case "mcrOpenAppointments" -> runMcropenappointments(ctx);
            case "mcrPreviewPeopleDirectory" -> runMcrpreviewpeopledirectory(ctx);
            case "mcrCloseActiveWindow" -> runMcrcloseactivewindow(ctx);
            case "mcrOpenDashboard" -> runMcropendashboard(ctx);
            case "mcrOpenMainMenu" -> runMcropenmainmenu(ctx);
            case "mcrWelcome" -> runMcrwelcome(ctx);
            case "mcrOpenPeopleDirectory" -> runMcropenpeopledirectory(ctx);
            case "mcrAutoExec" -> runMcrautoexec(ctx);
            case "mcrPreviewBirthdays" -> runMcrpreviewbirthdays(ctx);
            default -> throw new NoSuchElementException("Unknown macro: " + name);
        };
    }

    /** Access macro 'mcrOpenTasks'. */
    public MacroResult runMcropentasks(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrOpenTasks#0 OpenForm
        out.add(directive("manual_review", "reason", "OpenForm has no static form name"));
        return new MacroResult("mcrOpenTasks", out);
    }

    /** Access macro 'mcrExitApplication'. */
    public MacroResult runMcrexitapplication(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrExitApplication#0 MsgBox
        out.add(directive("manual_review", "reason", "MsgBox has no message"));
        // MACRO-ACTION mcrExitApplication#1 Quit
        out.add(directive("manual_review", "reason", "action 'Quit' has no safe web equivalent"));
        return new MacroResult("mcrExitApplication", out);
    }

    /** Access macro 'mcrOpenAppointments'. */
    public MacroResult runMcropenappointments(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrOpenAppointments#0 OpenForm
        out.add(directive("manual_review", "reason", "OpenForm has no static form name"));
        return new MacroResult("mcrOpenAppointments", out);
    }

    /** Access macro 'mcrPreviewPeopleDirectory'. */
    public MacroResult runMcrpreviewpeopledirectory(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrPreviewPeopleDirectory#0 OpenReport
        out.add(directive("manual_review", "reason", "action 'OpenReport' has no safe web equivalent"));
        return new MacroResult("mcrPreviewPeopleDirectory", out);
    }

    /** Access macro 'mcrCloseActiveWindow'. */
    public MacroResult runMcrcloseactivewindow(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrCloseActiveWindow#0 Close
        out.add(directive("close", "target", ""));
        return new MacroResult("mcrCloseActiveWindow", out);
    }

    /** Access macro 'mcrOpenDashboard'. */
    public MacroResult runMcropendashboard(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrOpenDashboard#0 OpenForm
        out.add(directive("manual_review", "reason", "OpenForm has no static form name"));
        return new MacroResult("mcrOpenDashboard", out);
    }

    /** Access macro 'mcrOpenMainMenu'. */
    public MacroResult runMcropenmainmenu(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrOpenMainMenu#0 OpenForm
        out.add(directive("manual_review", "reason", "OpenForm has no static form name"));
        return new MacroResult("mcrOpenMainMenu", out);
    }

    /** Access macro 'mcrWelcome'. */
    public MacroResult runMcrwelcome(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrWelcome#0 MsgBox
        out.add(directive("manual_review", "reason", "MsgBox has no message"));
        // MACRO-ACTION mcrWelcome#1 OpenForm
        out.add(directive("manual_review", "reason", "OpenForm has no static form name"));
        return new MacroResult("mcrWelcome", out);
    }

    /** Access macro 'mcrOpenPeopleDirectory'. */
    public MacroResult runMcropenpeopledirectory(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrOpenPeopleDirectory#0 OpenForm
        out.add(directive("manual_review", "reason", "OpenForm has no static form name"));
        return new MacroResult("mcrOpenPeopleDirectory", out);
    }

    /** Access macro 'mcrAutoExec'. */
    public MacroResult runMcrautoexec(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrAutoExec#0 Maximize
        out.add(directive("manual_review", "reason", "action 'Maximize' has no safe web equivalent"));
        return new MacroResult("mcrAutoExec", out);
    }

    /** Access macro 'mcrPreviewBirthdays'. */
    public MacroResult runMcrpreviewbirthdays(Map<String, Object> ctx) {
        List<MacroDirective> out = new ArrayList<>();
        // MACRO-ACTION mcrPreviewBirthdays#0 OpenReport
        out.add(directive("manual_review", "reason", "action 'OpenReport' has no safe web equivalent"));
        return new MacroResult("mcrPreviewBirthdays", out);
    }

    // ------------------------------------------------ Access semantics helpers
    private static MacroDirective directive(String type, Object... kv) {
        Map<String, Object> args = new LinkedHashMap<>();
        for (int i = 0; i + 1 < kv.length; i += 2) {
            args.put(String.valueOf(kv[i]), kv[i + 1]);
        }
        return new MacroDirective(type, args);
    }

    private static boolean isNull(Object v) {
        return v == null || (v instanceof CharSequence cs && cs.toString().isEmpty());
    }

    private static Object nz(Object v) { return isNull(v) ? "" : v; }

    private static Object nz(Object v, Object d) { return isNull(v) ? d : v; }

    private static boolean truthy(Object v) {
        if (v == null) return false;
        if (v instanceof Boolean b) return b;
        if (v instanceof Number n) return n.doubleValue() != 0d;
        String s = v.toString().trim();
        return !(s.isEmpty() || s.equalsIgnoreCase("false") || s.equals("0"));
    }

    private static Double asNumber(Object v) {
        if (v instanceof Number n) return n.doubleValue();
        if (v == null) return null;
        try { return Double.valueOf(v.toString().trim()); } catch (NumberFormatException e) { return null; }
    }

    private static double num(Object v) {
        Double d = asNumber(v);
        return d == null ? 0d : d;
    }

    private static String str(Object v) { return v == null ? "" : v.toString(); }

    private static double div(Object a, Object b) {
        double d = num(b);
        if (d == 0d) throw new ArithmeticException("Division by zero in Access macro expression");
        return num(a) / d;
    }

    private static double len(Object v) { return str(v).length(); }
    private static String trim(Object v) { return str(v).trim(); }
    private static String ucase(Object v) { return str(v).toUpperCase(); }
    private static String lcase(Object v) { return str(v).toLowerCase(); }
    private static double abs(Object v) { return Math.abs(num(v)); }

    /** Null-safe comparison (Access: any comparison with Null is not true). */
    private static Integer cmp(Object a, Object b) {
        if (isNull(a) || isNull(b)) return null;
        Double x = asNumber(a), y = asNumber(b);
        if (x != null && y != null) return Double.compare(x, y);
        return str(a).compareToIgnoreCase(str(b));
    }

    private static boolean eq(Object a, Object b) { Integer c = cmp(a, b); return c != null && c == 0; }
    private static boolean ne(Object a, Object b) { Integer c = cmp(a, b); return c != null && c != 0; }
    private static boolean lt(Object a, Object b) { Integer c = cmp(a, b); return c != null && c < 0; }
    private static boolean le(Object a, Object b) { Integer c = cmp(a, b); return c != null && c <= 0; }
    private static boolean gt(Object a, Object b) { Integer c = cmp(a, b); return c != null && c > 0; }
    private static boolean ge(Object a, Object b) { Integer c = cmp(a, b); return c != null && c >= 0; }
}
