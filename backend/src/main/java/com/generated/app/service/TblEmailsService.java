package com.generated.app.service;

import com.generated.app.entity.TblEmails;
import com.generated.app.repository.TblEmailsRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.repository.TblEmailTypesRepository;
import com.generated.app.dto.TblEmailsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblEmails operations.
 */
@Service
@Transactional
public class TblEmailsService {

    @Autowired
    private TblEmailsRepository tblEmailsRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Autowired
    private TblEmailTypesRepository tblEmailTypesRepository;

    @Transactional(readOnly = true)
    public List<TblEmails> findAll() {
        return tblEmailsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblEmails> findById(Long id) {
        return tblEmailsRepository.findById(id);
    }

    public TblEmails create(TblEmailsDTO dto) {
        TblEmails entity = new TblEmails();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getEmailTypeID() != null) {
            entity.setTblEmailTypes(tblEmailTypesRepository.findById(dto.getEmailTypeID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblEmailTypes not found: " + dto.getEmailTypeID())));
        } else {
            entity.setTblEmailTypes(null);
        }
        entity.setEmailAddress(dto.getEmailAddress());
        entity.setIsPrimary(dto.getIsPrimary());
        return tblEmailsRepository.save(entity);
    }

    public TblEmails update(Long id, TblEmailsDTO dto) {
        TblEmails entity = tblEmailsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblEmails not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getEmailTypeID() != null) {
            entity.setTblEmailTypes(tblEmailTypesRepository.findById(dto.getEmailTypeID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblEmailTypes not found: " + dto.getEmailTypeID())));
        } else {
            entity.setTblEmailTypes(null);
        }
        entity.setEmailAddress(dto.getEmailAddress());
        entity.setIsPrimary(dto.getIsPrimary());
        return tblEmailsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblEmailsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblEmails not found: " + id);
        }
        tblEmailsRepository.deleteById(id);
    }
}
