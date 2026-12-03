package com.generated.app.service;

import com.generated.app.entity.TblPhoneNumbers;
import com.generated.app.repository.TblPhoneNumbersRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.repository.TblPhoneTypesRepository;
import com.generated.app.dto.TblPhoneNumbersDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblPhoneNumbers operations.
 */
@Service
@Transactional
public class TblPhoneNumbersService {

    @Autowired
    private TblPhoneNumbersRepository tblPhoneNumbersRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Autowired
    private TblPhoneTypesRepository tblPhoneTypesRepository;

    @Transactional(readOnly = true)
    public List<TblPhoneNumbers> findAll() {
        return tblPhoneNumbersRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblPhoneNumbers> findById(Long id) {
        return tblPhoneNumbersRepository.findById(id);
    }

    public TblPhoneNumbers create(TblPhoneNumbersDTO dto) {
        TblPhoneNumbers entity = new TblPhoneNumbers();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getPhoneTypeID() != null) {
            entity.setTblPhoneTypes(tblPhoneTypesRepository.findById(dto.getPhoneTypeID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPhoneTypes not found: " + dto.getPhoneTypeID())));
        } else {
            entity.setTblPhoneTypes(null);
        }
        entity.setPhoneNumber(dto.getPhoneNumber());
        entity.setExtension(dto.getExtension());
        entity.setIsPrimary(dto.getIsPrimary());
        return tblPhoneNumbersRepository.save(entity);
    }

    public TblPhoneNumbers update(Long id, TblPhoneNumbersDTO dto) {
        TblPhoneNumbers entity = tblPhoneNumbersRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPhoneNumbers not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getPhoneTypeID() != null) {
            entity.setTblPhoneTypes(tblPhoneTypesRepository.findById(dto.getPhoneTypeID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPhoneTypes not found: " + dto.getPhoneTypeID())));
        } else {
            entity.setTblPhoneTypes(null);
        }
        entity.setPhoneNumber(dto.getPhoneNumber());
        entity.setExtension(dto.getExtension());
        entity.setIsPrimary(dto.getIsPrimary());
        return tblPhoneNumbersRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblPhoneNumbersRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPhoneNumbers not found: " + id);
        }
        tblPhoneNumbersRepository.deleteById(id);
    }
}
