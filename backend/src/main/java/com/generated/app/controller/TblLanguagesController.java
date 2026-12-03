package com.generated.app.controller;

import com.generated.app.entity.TblLanguages;
import com.generated.app.service.TblLanguagesService;
import com.generated.app.dto.TblLanguagesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblLanguages operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-languages")
public class TblLanguagesController {

    @Autowired
    private TblLanguagesService tblLanguagesService;

    @GetMapping
    public List<TblLanguages> getAll() {
        return tblLanguagesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblLanguages> getById(@PathVariable Long id) {
        return tblLanguagesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblLanguages create(@Valid @RequestBody TblLanguagesDTO dto) {
        return tblLanguagesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblLanguages update(@PathVariable Long id, @Valid @RequestBody TblLanguagesDTO dto) {
        return tblLanguagesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblLanguagesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
