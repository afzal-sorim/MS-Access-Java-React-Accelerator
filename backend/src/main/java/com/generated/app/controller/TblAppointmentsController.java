package com.generated.app.controller;

import com.generated.app.entity.TblAppointments;
import com.generated.app.service.TblAppointmentsService;
import com.generated.app.dto.TblAppointmentsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblAppointments operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-appointments")
public class TblAppointmentsController {

    @Autowired
    private TblAppointmentsService tblAppointmentsService;

    @GetMapping
    public List<TblAppointments> getAll() {
        return tblAppointmentsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblAppointments> getById(@PathVariable Long id) {
        return tblAppointmentsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblAppointments create(@Valid @RequestBody TblAppointmentsDTO dto) {
        return tblAppointmentsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblAppointments update(@PathVariable Long id, @Valid @RequestBody TblAppointmentsDTO dto) {
        return tblAppointmentsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblAppointmentsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
