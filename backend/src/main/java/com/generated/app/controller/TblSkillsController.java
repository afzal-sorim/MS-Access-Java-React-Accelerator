package com.generated.app.controller;

import com.generated.app.entity.TblSkills;
import com.generated.app.service.TblSkillsService;
import com.generated.app.dto.TblSkillsDTO;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/**
 * REST controller for TblSkills operations.
 * CORS is configured centrally in WebConfig (app.cors.allowed-origins).
 */
@RestController
@RequestMapping("/api/tbl-skills")
public class TblSkillsController {

    @Autowired
    private TblSkillsService tblSkillsService;

    @GetMapping
    public List<TblSkills> getAll() {
        return tblSkillsService.findAll();
    }

    @GetMapping("/{id}")
    public ResponseEntity<TblSkills> getById(@PathVariable Long id) {
        return tblSkillsService.findById(id)
            .map(ResponseEntity::ok)
            .orElse(ResponseEntity.notFound().build());
    }

    @PostMapping
    public TblSkills create(@Valid @RequestBody TblSkillsDTO dto) {
        return tblSkillsService.create(dto);
    }

    @PutMapping("/{id}")
    public TblSkills update(@PathVariable Long id, @Valid @RequestBody TblSkillsDTO dto) {
        return tblSkillsService.update(id, dto);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        tblSkillsService.delete(id);
        return ResponseEntity.ok().build();
    }
}
