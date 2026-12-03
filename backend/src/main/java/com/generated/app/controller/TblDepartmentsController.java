package com.generated.app.controller;

import com.generated.app.entity.TblDepartments;
import com.generated.app.service.TblDepartmentsService;
import com.generated.app.dto.TblDepartmentsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblDepartments operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-departments")
public class TblDepartmentsController {

    @Autowired
    private TblDepartmentsService tblDepartmentsService;

    @GetMapping
    public List<TblDepartments> getAll() {
        return tblDepartmentsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblDepartments> getById(@PathVariable Long id) {
        return tblDepartmentsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblDepartments create(@Valid @RequestBody TblDepartmentsDTO dto) {
        return tblDepartmentsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblDepartments update(@PathVariable Long id, @Valid @RequestBody TblDepartmentsDTO dto) {
        return tblDepartmentsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblDepartmentsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
