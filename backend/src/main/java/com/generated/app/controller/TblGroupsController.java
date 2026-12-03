package com.generated.app.controller;

import com.generated.app.entity.TblGroups;
import com.generated.app.service.TblGroupsService;
import com.generated.app.dto.TblGroupsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblGroups operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-groups")
public class TblGroupsController {

    @Autowired
    private TblGroupsService tblGroupsService;

    @GetMapping
    public List<TblGroups> getAll() {
        return tblGroupsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblGroups> getById(@PathVariable Long id) {
        return tblGroupsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblGroups create(@Valid @RequestBody TblGroupsDTO dto) {
        return tblGroupsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblGroups update(@PathVariable Long id, @Valid @RequestBody TblGroupsDTO dto) {
        return tblGroupsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblGroupsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
