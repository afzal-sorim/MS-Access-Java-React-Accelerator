package com.generated.app.controller;

import com.generated.app.entity.TblPersonRelationships;
import com.generated.app.service.TblPersonRelationshipsService;
import com.generated.app.dto.TblPersonRelationshipsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblPersonRelationships operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-person-relationships")
public class TblPersonRelationshipsController {

    @Autowired
    private TblPersonRelationshipsService tblPersonRelationshipsService;

    @GetMapping
    public List<TblPersonRelationships> getAll() {
        return tblPersonRelationshipsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblPersonRelationships> getById(@PathVariable Long id) {
        return tblPersonRelationshipsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblPersonRelationships create(@Valid @RequestBody TblPersonRelationshipsDTO dto) {
        return tblPersonRelationshipsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblPersonRelationships update(@PathVariable Long id, @Valid @RequestBody TblPersonRelationshipsDTO dto) {
        return tblPersonRelationshipsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblPersonRelationshipsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
