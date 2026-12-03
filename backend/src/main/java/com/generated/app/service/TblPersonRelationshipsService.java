package com.generated.app.service;

import com.generated.app.entity.TblPersonRelationships;
import com.generated.app.repository.TblPersonRelationshipsRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.dto.TblPersonRelationshipsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblPersonRelationships operations.
 */
@Service
@Transactional
public class TblPersonRelationshipsService {

    @Autowired
    private TblPersonRelationshipsRepository tblPersonRelationshipsRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Transactional(readOnly = true)
    public List<TblPersonRelationships> findAll() {
        return tblPersonRelationshipsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblPersonRelationships> findById(Long id) {
        return tblPersonRelationshipsRepository.findById(id);
    }

    public TblPersonRelationships create(TblPersonRelationshipsDTO dto) {
        TblPersonRelationships entity = new TblPersonRelationships();
        if (dto.getPersonID() != null) {
            entity.setPerson(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setPerson(null);
        }
        if (dto.getRelatedPersonID() != null) {
            entity.setRelatedPerson(tblPeopleRepository.findById(dto.getRelatedPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getRelatedPersonID())));
        } else {
            entity.setRelatedPerson(null);
        }
        entity.setRelationshipType(dto.getRelationshipType());
        entity.setNotes(dto.getNotes());
        return tblPersonRelationshipsRepository.save(entity);
    }

    public TblPersonRelationships update(Long id, TblPersonRelationshipsDTO dto) {
        TblPersonRelationships entity = tblPersonRelationshipsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPersonRelationships not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setPerson(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setPerson(null);
        }
        if (dto.getRelatedPersonID() != null) {
            entity.setRelatedPerson(tblPeopleRepository.findById(dto.getRelatedPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getRelatedPersonID())));
        } else {
            entity.setRelatedPerson(null);
        }
        entity.setRelationshipType(dto.getRelationshipType());
        entity.setNotes(dto.getNotes());
        return tblPersonRelationshipsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblPersonRelationshipsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPersonRelationships not found: " + id);
        }
        tblPersonRelationshipsRepository.deleteById(id);
    }
}
