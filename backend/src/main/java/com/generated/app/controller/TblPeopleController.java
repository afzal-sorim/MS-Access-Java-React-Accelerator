package com.generated.app.controller;

import com.generated.app.entity.TblPeople;
import com.generated.app.service.TblPeopleService;
import com.generated.app.dto.TblPeopleDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblPeople operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-people")
public class TblPeopleController {

    @Autowired
    private TblPeopleService tblPeopleService;

    @GetMapping
    public List<TblPeople> getAll() {
        return tblPeopleService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblPeople> getById(@PathVariable Long id) {
        return tblPeopleService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblPeople create(@Valid @RequestBody TblPeopleDTO dto) {
        return tblPeopleService.create(dto);
    }

    @PutMapping("/{id}")
    public TblPeople update(@PathVariable Long id, @Valid @RequestBody TblPeopleDTO dto) {
        return tblPeopleService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblPeopleService.delete(id);
        return ResponseEntity.ok().build();
    }
}
