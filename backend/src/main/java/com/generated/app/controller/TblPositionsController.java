package com.generated.app.controller;

import com.generated.app.entity.TblPositions;
import com.generated.app.service.TblPositionsService;
import com.generated.app.dto.TblPositionsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblPositions operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-positions")
public class TblPositionsController {

    @Autowired
    private TblPositionsService tblPositionsService;

    @GetMapping
    public List<TblPositions> getAll() {
        return tblPositionsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblPositions> getById(@PathVariable Long id) {
        return tblPositionsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblPositions create(@Valid @RequestBody TblPositionsDTO dto) {
        return tblPositionsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblPositions update(@PathVariable Long id, @Valid @RequestBody TblPositionsDTO dto) {
        return tblPositionsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblPositionsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
