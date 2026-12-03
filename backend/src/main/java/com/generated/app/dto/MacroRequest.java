package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;

import java.util.Map;

/** Values of the current screen's controls, keyed by control name. */
public record MacroRequest(@NotNull(message = "context is required") Map<String, Object> context) {
}
