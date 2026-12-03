package com.generated.app.controller;

import com.generated.app.entity.TblPersonSkills;
import com.generated.app.service.TblPersonSkillsService;
import com.generated.app.dto.TblPersonSkillsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblPersonSkills operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-person-skills")
public class TblPersonSkillsController {

    @Autowired
    private TblPersonSkillsService tblPersonSkillsService;

    @GetMapping
    public List<TblPersonSkills> getAll() {
        return tblPersonSkillsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblPersonSkills> getById(@PathVariable Long id) {
        return tblPersonSkillsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblPersonSkills create(@Valid @RequestBody TblPersonSkillsDTO dto) {
        return tblPersonSkillsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblPersonSkills update(@PathVariable Long id, @Valid @RequestBody TblPersonSkillsDTO dto) {
        return tblPersonSkillsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblPersonSkillsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
