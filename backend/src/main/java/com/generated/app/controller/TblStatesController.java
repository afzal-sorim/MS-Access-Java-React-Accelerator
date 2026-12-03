package com.generated.app.controller;

import com.generated.app.entity.TblStates;
import com.generated.app.service.TblStatesService;
import com.generated.app.dto.TblStatesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblStates operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-states")
public class TblStatesController {

    @Autowired
    private TblStatesService tblStatesService;

    @GetMapping
    public List<TblStates> getAll() {
        return tblStatesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblStates> getById(@PathVariable Long id) {
        return tblStatesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblStates create(@Valid @RequestBody TblStatesDTO dto) {
        return tblStatesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblStates update(@PathVariable Long id, @Valid @RequestBody TblStatesDTO dto) {
        return tblStatesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblStatesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
