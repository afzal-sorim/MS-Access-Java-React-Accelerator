package com.generated.app.service;

import com.generated.app.entity.TblPersonSkills;
import com.generated.app.repository.TblPersonSkillsRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.repository.TblSkillsRepository;
import com.generated.app.dto.TblPersonSkillsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblPersonSkills operations.
 */
@Service
@Transactional
public class TblPersonSkillsService {

    @Autowired
    private TblPersonSkillsRepository tblPersonSkillsRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Autowired
    private TblSkillsRepository tblSkillsRepository;

    @Transactional(readOnly = true)
    public List<TblPersonSkills> findAll() {
        return tblPersonSkillsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblPersonSkills> findById(Long id) {
        return tblPersonSkillsRepository.findById(id);
    }

    public TblPersonSkills create(TblPersonSkillsDTO dto) {
        TblPersonSkills entity = new TblPersonSkills();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getSkillID() != null) {
            entity.setTblSkills(tblSkillsRepository.findById(dto.getSkillID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblSkills not found: " + dto.getSkillID())));
        } else {
            entity.setTblSkills(null);
        }
        entity.setProficiencyLevel(dto.getProficiencyLevel());
        entity.setYearsExperience(dto.getYearsExperience());
        entity.setCertified(dto.getCertified());
        return tblPersonSkillsRepository.save(entity);
    }

    public TblPersonSkills update(Long id, TblPersonSkillsDTO dto) {
        TblPersonSkills entity = tblPersonSkillsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPersonSkills not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getSkillID() != null) {
            entity.setTblSkills(tblSkillsRepository.findById(dto.getSkillID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblSkills not found: " + dto.getSkillID())));
        } else {
            entity.setTblSkills(null);
        }
        entity.setProficiencyLevel(dto.getProficiencyLevel());
        entity.setYearsExperience(dto.getYearsExperience());
        entity.setCertified(dto.getCertified());
        return tblPersonSkillsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblPersonSkillsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPersonSkills not found: " + id);
        }
        tblPersonSkillsRepository.deleteById(id);
    }
}
