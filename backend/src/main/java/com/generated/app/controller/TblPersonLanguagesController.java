package com.generated.app.controller;

import com.generated.app.entity.TblPersonLanguages;
import com.generated.app.service.TblPersonLanguagesService;
import com.generated.app.dto.TblPersonLanguagesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblPersonLanguages operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-person-languages")
public class TblPersonLanguagesController {

    @Autowired
    private TblPersonLanguagesService tblPersonLanguagesService;

    @GetMapping
    public List<TblPersonLanguages> getAll() {
        return tblPersonLanguagesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblPersonLanguages> getById(@PathVariable Long id) {
        return tblPersonLanguagesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblPersonLanguages create(@Valid @RequestBody TblPersonLanguagesDTO dto) {
        return tblPersonLanguagesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblPersonLanguages update(@PathVariable Long id, @Valid @RequestBody TblPersonLanguagesDTO dto) {
        return tblPersonLanguagesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblPersonLanguagesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
