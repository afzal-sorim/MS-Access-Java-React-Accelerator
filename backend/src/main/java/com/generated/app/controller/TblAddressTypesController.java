package com.generated.app.controller;

import com.generated.app.entity.TblAddressTypes;
import com.generated.app.service.TblAddressTypesService;
import com.generated.app.dto.TblAddressTypesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblAddressTypes operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-address-types")
public class TblAddressTypesController {

    @Autowired
    private TblAddressTypesService tblAddressTypesService;

    @GetMapping
    public List<TblAddressTypes> getAll() {
        return tblAddressTypesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblAddressTypes> getById(@PathVariable Long id) {
        return tblAddressTypesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblAddressTypes create(@Valid @RequestBody TblAddressTypesDTO dto) {
        return tblAddressTypesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblAddressTypes update(@PathVariable Long id, @Valid @RequestBody TblAddressTypesDTO dto) {
        return tblAddressTypesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblAddressTypesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
