package com.generated.app.controller;

import com.generated.app.entity.TblOrganizations;
import com.generated.app.service.TblOrganizationsService;
import com.generated.app.dto.TblOrganizationsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblOrganizations operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-organizations")
public class TblOrganizationsController {

    @Autowired
    private TblOrganizationsService tblOrganizationsService;

    @GetMapping
    public List<TblOrganizations> getAll() {
        return tblOrganizationsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblOrganizations> getById(@PathVariable Long id) {
        return tblOrganizationsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblOrganizations create(@Valid @RequestBody TblOrganizationsDTO dto) {
        return tblOrganizationsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblOrganizations update(@PathVariable Long id, @Valid @RequestBody TblOrganizationsDTO dto) {
        return tblOrganizationsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblOrganizationsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
