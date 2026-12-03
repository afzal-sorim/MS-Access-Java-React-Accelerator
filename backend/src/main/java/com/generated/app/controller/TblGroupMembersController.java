package com.generated.app.controller;

import com.generated.app.entity.TblGroupMembers;
import com.generated.app.service.TblGroupMembersService;
import com.generated.app.dto.TblGroupMembersDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblGroupMembers operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-group-members")
public class TblGroupMembersController {

    @Autowired
    private TblGroupMembersService tblGroupMembersService;

    @GetMapping
    public List<TblGroupMembers> getAll() {
        return tblGroupMembersService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblGroupMembers> getById(@PathVariable Long id) {
        return tblGroupMembersService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblGroupMembers create(@Valid @RequestBody TblGroupMembersDTO dto) {
        return tblGroupMembersService.create(dto);
    }

    @PutMapping("/{id}")
    public TblGroupMembers update(@PathVariable Long id, @Valid @RequestBody TblGroupMembersDTO dto) {
        return tblGroupMembersService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblGroupMembersService.delete(id);
        return ResponseEntity.ok().build();
    }
}
