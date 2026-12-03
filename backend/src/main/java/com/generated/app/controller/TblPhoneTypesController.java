package com.generated.app.controller;

import com.generated.app.entity.TblPhoneTypes;
import com.generated.app.service.TblPhoneTypesService;
import com.generated.app.dto.TblPhoneTypesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblPhoneTypes operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-phone-types")
public class TblPhoneTypesController {

    @Autowired
    private TblPhoneTypesService tblPhoneTypesService;

    @GetMapping
    public List<TblPhoneTypes> getAll() {
        return tblPhoneTypesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblPhoneTypes> getById(@PathVariable Long id) {
        return tblPhoneTypesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblPhoneTypes create(@Valid @RequestBody TblPhoneTypesDTO dto) {
        return tblPhoneTypesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblPhoneTypes update(@PathVariable Long id, @Valid @RequestBody TblPhoneTypesDTO dto) {
        return tblPhoneTypesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblPhoneTypesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
