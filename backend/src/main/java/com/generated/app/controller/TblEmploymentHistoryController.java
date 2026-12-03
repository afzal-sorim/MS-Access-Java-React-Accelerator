package com.generated.app.controller;

import com.generated.app.entity.TblEmploymentHistory;
import com.generated.app.service.TblEmploymentHistoryService;
import com.generated.app.dto.TblEmploymentHistoryDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblEmploymentHistory operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-employment-history")
public class TblEmploymentHistoryController {

    @Autowired
    private TblEmploymentHistoryService tblEmploymentHistoryService;

    @GetMapping
    public List<TblEmploymentHistory> getAll() {
        return tblEmploymentHistoryService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblEmploymentHistory> getById(@PathVariable Long id) {
        return tblEmploymentHistoryService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblEmploymentHistory create(@Valid @RequestBody TblEmploymentHistoryDTO dto) {
        return tblEmploymentHistoryService.create(dto);
    }

    @PutMapping("/{id}")
    public TblEmploymentHistory update(@PathVariable Long id, @Valid @RequestBody TblEmploymentHistoryDTO dto) {
        return tblEmploymentHistoryService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblEmploymentHistoryService.delete(id);
        return ResponseEntity.ok().build();
    }
}
