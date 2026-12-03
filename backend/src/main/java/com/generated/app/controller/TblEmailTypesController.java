package com.generated.app.controller;

import com.generated.app.entity.TblEmailTypes;
import com.generated.app.service.TblEmailTypesService;
import com.generated.app.dto.TblEmailTypesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblEmailTypes operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-email-types")
public class TblEmailTypesController {

    @Autowired
    private TblEmailTypesService tblEmailTypesService;

    @GetMapping
    public List<TblEmailTypes> getAll() {
        return tblEmailTypesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblEmailTypes> getById(@PathVariable Long id) {
        return tblEmailTypesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblEmailTypes create(@Valid @RequestBody TblEmailTypesDTO dto) {
        return tblEmailTypesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblEmailTypes update(@PathVariable Long id, @Valid @RequestBody TblEmailTypesDTO dto) {
        return tblEmailTypesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblEmailTypesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
