package com.generated.app.controller;

import com.generated.app.entity.TblCities;
import com.generated.app.service.TblCitiesService;
import com.generated.app.dto.TblCitiesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblCities operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-cities")
public class TblCitiesController {

    @Autowired
    private TblCitiesService tblCitiesService;

    @GetMapping
    public List<TblCities> getAll() {
        return tblCitiesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblCities> getById(@PathVariable Long id) {
        return tblCitiesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblCities create(@Valid @RequestBody TblCitiesDTO dto) {
        return tblCitiesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblCities update(@PathVariable Long id, @Valid @RequestBody TblCitiesDTO dto) {
        return tblCitiesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblCitiesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
