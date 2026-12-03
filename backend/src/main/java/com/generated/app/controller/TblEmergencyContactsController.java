package com.generated.app.controller;

import com.generated.app.entity.TblEmergencyContacts;
import com.generated.app.service.TblEmergencyContactsService;
import com.generated.app.dto.TblEmergencyContactsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblEmergencyContacts operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-emergency-contacts")
public class TblEmergencyContactsController {

    @Autowired
    private TblEmergencyContactsService tblEmergencyContactsService;

    @GetMapping
    public List<TblEmergencyContacts> getAll() {
        return tblEmergencyContactsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblEmergencyContacts> getById(@PathVariable Long id) {
        return tblEmergencyContactsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblEmergencyContacts create(@Valid @RequestBody TblEmergencyContactsDTO dto) {
        return tblEmergencyContactsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblEmergencyContacts update(@PathVariable Long id, @Valid @RequestBody TblEmergencyContactsDTO dto) {
        return tblEmergencyContactsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblEmergencyContactsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
