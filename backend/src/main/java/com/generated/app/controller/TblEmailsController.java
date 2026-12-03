package com.generated.app.controller;

import com.generated.app.entity.TblEmails;
import com.generated.app.service.TblEmailsService;
import com.generated.app.dto.TblEmailsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblEmails operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-emails")
public class TblEmailsController {

    @Autowired
    private TblEmailsService tblEmailsService;

    @GetMapping
    public List<TblEmails> getAll() {
        return tblEmailsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblEmails> getById(@PathVariable Long id) {
        return tblEmailsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblEmails create(@Valid @RequestBody TblEmailsDTO dto) {
        return tblEmailsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblEmails update(@PathVariable Long id, @Valid @RequestBody TblEmailsDTO dto) {
        return tblEmailsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblEmailsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
