package com.generated.app.controller;

import com.generated.app.entity.TblInteractions;
import com.generated.app.service.TblInteractionsService;
import com.generated.app.dto.TblInteractionsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblInteractions operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-interactions")
public class TblInteractionsController {

    @Autowired
    private TblInteractionsService tblInteractionsService;

    @GetMapping
    public List<TblInteractions> getAll() {
        return tblInteractionsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblInteractions> getById(@PathVariable Long id) {
        return tblInteractionsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblInteractions create(@Valid @RequestBody TblInteractionsDTO dto) {
        return tblInteractionsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblInteractions update(@PathVariable Long id, @Valid @RequestBody TblInteractionsDTO dto) {
        return tblInteractionsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblInteractionsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
