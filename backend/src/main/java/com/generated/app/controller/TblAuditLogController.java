package com.generated.app.controller;

import com.generated.app.entity.TblAuditLog;
import com.generated.app.service.TblAuditLogService;
import com.generated.app.dto.TblAuditLogDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblAuditLog operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-audit-log")
public class TblAuditLogController {

    @Autowired
    private TblAuditLogService tblAuditLogService;

    @GetMapping
    public List<TblAuditLog> getAll() {
        return tblAuditLogService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblAuditLog> getById(@PathVariable Long id) {
        return tblAuditLogService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblAuditLog create(@Valid @RequestBody TblAuditLogDTO dto) {
        return tblAuditLogService.create(dto);
    }

    @PutMapping("/{id}")
    public TblAuditLog update(@PathVariable Long id, @Valid @RequestBody TblAuditLogDTO dto) {
        return tblAuditLogService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblAuditLogService.delete(id);
        return ResponseEntity.ok().build();
    }
}
