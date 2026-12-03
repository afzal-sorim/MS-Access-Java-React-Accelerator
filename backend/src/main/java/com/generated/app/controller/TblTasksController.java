package com.generated.app.controller;

import com.generated.app.entity.TblTasks;
import com.generated.app.service.TblTasksService;
import com.generated.app.dto.TblTasksDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblTasks operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-tasks")
public class TblTasksController {

    @Autowired
    private TblTasksService tblTasksService;

    @GetMapping
    public List<TblTasks> getAll() {
        return tblTasksService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblTasks> getById(@PathVariable Long id) {
        return tblTasksService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblTasks create(@Valid @RequestBody TblTasksDTO dto) {
        return tblTasksService.create(dto);
    }

    @PutMapping("/{id}")
    public TblTasks update(@PathVariable Long id, @Valid @RequestBody TblTasksDTO dto) {
        return tblTasksService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblTasksService.delete(id);
        return ResponseEntity.ok().build();
    }
}
