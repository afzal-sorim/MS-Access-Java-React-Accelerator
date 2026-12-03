package com.generated.app.controller;

import com.generated.app.entity.TblDocuments;
import com.generated.app.service.TblDocumentsService;
import com.generated.app.dto.TblDocumentsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblDocuments operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-documents")
public class TblDocumentsController {

    @Autowired
    private TblDocumentsService tblDocumentsService;

    @GetMapping
    public List<TblDocuments> getAll() {
        return tblDocumentsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblDocuments> getById(@PathVariable Long id) {
        return tblDocumentsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblDocuments create(@Valid @RequestBody TblDocumentsDTO dto) {
        return tblDocumentsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblDocuments update(@PathVariable Long id, @Valid @RequestBody TblDocumentsDTO dto) {
        return tblDocumentsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblDocumentsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
