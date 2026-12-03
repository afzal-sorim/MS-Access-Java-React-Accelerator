package com.generated.app.service;

import com.generated.app.entity.TblEmergencyContacts;
import com.generated.app.repository.TblEmergencyContactsRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.dto.TblEmergencyContactsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblEmergencyContacts operations.
 */
@Service
@Transactional
public class TblEmergencyContactsService {

    @Autowired
    private TblEmergencyContactsRepository tblEmergencyContactsRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Transactional(readOnly = true)
    public List<TblEmergencyContacts> findAll() {
        return tblEmergencyContactsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblEmergencyContacts> findById(Long id) {
        return tblEmergencyContactsRepository.findById(id);
    }

    public TblEmergencyContacts create(TblEmergencyContactsDTO dto) {
        TblEmergencyContacts entity = new TblEmergencyContacts();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setContactName(dto.getContactName());
        entity.setRelationship(dto.getRelationship());
        entity.setPhoneNumber(dto.getPhoneNumber());
        entity.setEmailAddress(dto.getEmailAddress());
        return tblEmergencyContactsRepository.save(entity);
    }

    public TblEmergencyContacts update(Long id, TblEmergencyContactsDTO dto) {
        TblEmergencyContacts entity = tblEmergencyContactsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblEmergencyContacts not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setContactName(dto.getContactName());
        entity.setRelationship(dto.getRelationship());
        entity.setPhoneNumber(dto.getPhoneNumber());
        entity.setEmailAddress(dto.getEmailAddress());
        return tblEmergencyContactsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblEmergencyContactsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblEmergencyContacts not found: " + id);
        }
        tblEmergencyContactsRepository.deleteById(id);
    }
}
