package com.generated.app.controller;

import com.generated.app.entity.TblNotes;
import com.generated.app.service.TblNotesService;
import com.generated.app.dto.TblNotesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblNotes operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-notes")
public class TblNotesController {

    @Autowired
    private TblNotesService tblNotesService;

    @GetMapping
    public List<TblNotes> getAll() {
        return tblNotesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblNotes> getById(@PathVariable Long id) {
        return tblNotesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblNotes create(@Valid @RequestBody TblNotesDTO dto) {
        return tblNotesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblNotes update(@PathVariable Long id, @Valid @RequestBody TblNotesDTO dto) {
        return tblNotesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblNotesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
