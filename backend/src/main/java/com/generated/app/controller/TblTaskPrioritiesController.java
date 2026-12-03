package com.generated.app.controller;

import com.generated.app.entity.TblTaskPriorities;
import com.generated.app.service.TblTaskPrioritiesService;
import com.generated.app.dto.TblTaskPrioritiesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblTaskPriorities operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-task-priorities")
public class TblTaskPrioritiesController {

    @Autowired
    private TblTaskPrioritiesService tblTaskPrioritiesService;

    @GetMapping
    public List<TblTaskPriorities> getAll() {
        return tblTaskPrioritiesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblTaskPriorities> getById(@PathVariable Long id) {
        return tblTaskPrioritiesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblTaskPriorities create(@Valid @RequestBody TblTaskPrioritiesDTO dto) {
        return tblTaskPrioritiesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblTaskPriorities update(@PathVariable Long id, @Valid @RequestBody TblTaskPrioritiesDTO dto) {
        return tblTaskPrioritiesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblTaskPrioritiesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
