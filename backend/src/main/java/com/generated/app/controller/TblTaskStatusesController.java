package com.generated.app.controller;

import com.generated.app.entity.TblTaskStatuses;
import com.generated.app.service.TblTaskStatusesService;
import com.generated.app.dto.TblTaskStatusesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblTaskStatuses operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-task-statuses")
public class TblTaskStatusesController {

    @Autowired
    private TblTaskStatusesService tblTaskStatusesService;

    @GetMapping
    public List<TblTaskStatuses> getAll() {
        return tblTaskStatusesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblTaskStatuses> getById(@PathVariable Long id) {
        return tblTaskStatusesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblTaskStatuses create(@Valid @RequestBody TblTaskStatusesDTO dto) {
        return tblTaskStatusesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblTaskStatuses update(@PathVariable Long id, @Valid @RequestBody TblTaskStatusesDTO dto) {
        return tblTaskStatusesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblTaskStatusesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
