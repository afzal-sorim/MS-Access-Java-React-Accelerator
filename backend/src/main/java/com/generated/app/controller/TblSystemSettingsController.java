package com.generated.app.controller;

import com.generated.app.entity.TblSystemSettings;
import com.generated.app.service.TblSystemSettingsService;
import com.generated.app.dto.TblSystemSettingsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblSystemSettings operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-system-settings")
public class TblSystemSettingsController {

    @Autowired
    private TblSystemSettingsService tblSystemSettingsService;

    @GetMapping
    public List<TblSystemSettings> getAll() {
        return tblSystemSettingsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblSystemSettings> getById(@PathVariable Long id) {
        return tblSystemSettingsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblSystemSettings create(@Valid @RequestBody TblSystemSettingsDTO dto) {
        return tblSystemSettingsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblSystemSettings update(@PathVariable Long id, @Valid @RequestBody TblSystemSettingsDTO dto) {
        return tblSystemSettingsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblSystemSettingsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
