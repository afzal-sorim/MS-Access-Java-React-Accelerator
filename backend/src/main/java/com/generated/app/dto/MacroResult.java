package com.generated.app.dto;

import java.util.List;

/** Typed response of a macro run. */
public record MacroResult(String macro, List<MacroDirective> directives) {
}
