package com.generated.app.controller;

import com.generated.app.entity.TblPhoneNumbers;
import com.generated.app.service.TblPhoneNumbersService;
import com.generated.app.dto.TblPhoneNumbersDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblPhoneNumbers operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-phone-numbers")
public class TblPhoneNumbersController {

    @Autowired
    private TblPhoneNumbersService tblPhoneNumbersService;

    @GetMapping
    public List<TblPhoneNumbers> getAll() {
        return tblPhoneNumbersService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblPhoneNumbers> getById(@PathVariable Long id) {
        return tblPhoneNumbersService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblPhoneNumbers create(@Valid @RequestBody TblPhoneNumbersDTO dto) {
        return tblPhoneNumbersService.create(dto);
    }

    @PutMapping("/{id}")
    public TblPhoneNumbers update(@PathVariable Long id, @Valid @RequestBody TblPhoneNumbersDTO dto) {
        return tblPhoneNumbersService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblPhoneNumbersService.delete(id);
        return ResponseEntity.ok().build();
    }
}
