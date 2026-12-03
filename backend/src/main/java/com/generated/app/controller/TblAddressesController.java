package com.generated.app.controller;

import com.generated.app.entity.TblAddresses;
import com.generated.app.service.TblAddressesService;
import com.generated.app.dto.TblAddressesDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblAddresses operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-addresses")
public class TblAddressesController {

    @Autowired
    private TblAddressesService tblAddressesService;

    @GetMapping
    public List<TblAddresses> getAll() {
        return tblAddressesService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblAddresses> getById(@PathVariable Long id) {
        return tblAddressesService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblAddresses create(@Valid @RequestBody TblAddressesDTO dto) {
        return tblAddressesService.create(dto);
    }

    @PutMapping("/{id}")
    public TblAddresses update(@PathVariable Long id, @Valid @RequestBody TblAddressesDTO dto) {
        return tblAddressesService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblAddressesService.delete(id);
        return ResponseEntity.ok().build();
    }
}
