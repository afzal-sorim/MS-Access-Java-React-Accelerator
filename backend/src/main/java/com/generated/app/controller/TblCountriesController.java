package com.generated.app.controller;

import com.generated.app.entity.TblCountries;
import com.generated.app.service.TblCountriesService;
import com.generated.app.dto.TblCountriesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblCountries operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-countries")
public class TblCountriesController {

    @Autowired
    private TblCountriesService tblCountriesService;

    @GetMapping
    public List<TblCountries> getAll() {
        return tblCountriesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblCountries> getById(@PathVariable Long id) {
        return tblCountriesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblCountries create(@Valid @RequestBody TblCountriesDTO dto) {
        return tblCountriesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblCountries update(@PathVariable Long id, @Valid @RequestBody TblCountriesDTO dto) {
        return tblCountriesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblCountriesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
