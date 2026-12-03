package com.generated.app.service;

import com.generated.app.entity.TblSkills;
import com.generated.app.repository.TblSkillsRepository;
import com.generated.app.dto.TblSkillsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblSkills operations.
 */
@Service
@Transactional
public class TblSkillsService {

    @Autowired
    private TblSkillsRepository tblSkillsRepository;

    @Transactional(readOnly = true)
    public List<TblSkills> findAll() {
        return tblSkillsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblSkills> findById(Long id) {
        return tblSkillsRepository.findById(id);
    }

    public TblSkills create(TblSkillsDTO dto) {
        TblSkills entity = new TblSkills();
        entity.setSkillName(dto.getSkillName());
        entity.setSkillCategory(dto.getSkillCategory());
        entity.setDescription(dto.getDescription());
        return tblSkillsRepository.save(entity);
    }

    public TblSkills update(Long id, TblSkillsDTO dto) {
        TblSkills entity = tblSkillsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblSkills not found: " + id));
        entity.setSkillName(dto.getSkillName());
        entity.setSkillCategory(dto.getSkillCategory());
        entity.setDescription(dto.getDescription());
        return tblSkillsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblSkillsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblSkills not found: " + id);
        }
        tblSkillsRepository.deleteById(id);
    }
}
