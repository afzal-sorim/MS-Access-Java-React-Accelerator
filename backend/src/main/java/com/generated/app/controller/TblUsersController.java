package com.generated.app.controller;

import com.generated.app.entity.TblUsers;
import com.generated.app.service.TblUsersService;
import com.generated.app.dto.TblUsersDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblUsers operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-users")
public class TblUsersController {

    @Autowired
    private TblUsersService tblUsersService;

    @GetMapping
    public List<TblUsers> getAll() {
        return tblUsersService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblUsers> getById(@PathVariable Long id) {
        return tblUsersService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblUsers create(@Valid @RequestBody TblUsersDTO dto) {
        return tblUsersService.create(dto);
    }

    @PutMapping("/{id}")
    public TblUsers update(@PathVariable Long id, @Valid @RequestBody TblUsersDTO dto) {
        return tblUsersService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblUsersService.delete(id);
        return ResponseEntity.ok().build();
    }
}
