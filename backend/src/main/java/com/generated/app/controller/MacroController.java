package com.generated.app.controller;

import com.generated.app.dto.MacroRequest;
import com.generated.app.dto.MacroResult;
import com.generated.app.service.MacroService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.NoSuchElementException;

/** Runs converted Access macros. */
@RestController
@RequestMapping("/api/macros")
public class MacroController {

    private final MacroService macroService;

    public MacroController(MacroService macroService) {
        this.macroService = macroService;
    }

    @GetMapping
    public List<String> list() {
        return macroService.names();
    }

    @PostMapping("/{name}/run")
    public MacroResult run(@PathVariable String name, @Valid @RequestBody MacroRequest request) {
        return macroService.run(name, request.context());
    }

    /** Macro Access runs at startup (AutoExec); 404 when the source has none. */
    @GetMapping("/autoexec")
    public MacroResult autoexec() {
        if (MacroService.AUTOEXEC == null) {
            throw new NoSuchElementException("No AutoExec macro in the source application");
        }
        return macroService.run(MacroService.AUTOEXEC, Map.of());
    }

    @ExceptionHandler(NoSuchElementException.class)
    @ResponseStatus(HttpStatus.NOT_FOUND)
    public Map<String, String> notFound(NoSuchElementException ex) {
        return Map.of("message", ex.getMessage());
    }
}
