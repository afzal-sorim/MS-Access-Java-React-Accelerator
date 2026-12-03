package com.generated.app.service;

import com.generated.app.entity.TblPersonLanguages;
import com.generated.app.repository.TblPersonLanguagesRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.repository.TblLanguagesRepository;
import com.generated.app.dto.TblPersonLanguagesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblPersonLanguages operations.
 */
@Service
@Transactional
public class TblPersonLanguagesService {

    @Autowired
    private TblPersonLanguagesRepository tblPersonLanguagesRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Autowired
    private TblLanguagesRepository tblLanguagesRepository;

    @Transactional(readOnly = true)
    public List<TblPersonLanguages> findAll() {
        return tblPersonLanguagesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblPersonLanguages> findById(Long id) {
        return tblPersonLanguagesRepository.findById(id);
    }

    public TblPersonLanguages create(TblPersonLanguagesDTO dto) {
        TblPersonLanguages entity = new TblPersonLanguages();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getLanguageID() != null) {
            entity.setTblLanguages(tblLanguagesRepository.findById(dto.getLanguageID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblLanguages not found: " + dto.getLanguageID())));
        } else {
            entity.setTblLanguages(null);
        }
        entity.setFluency(dto.getFluency());
        return tblPersonLanguagesRepository.save(entity);
    }

    public TblPersonLanguages update(Long id, TblPersonLanguagesDTO dto) {
        TblPersonLanguages entity = tblPersonLanguagesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPersonLanguages not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getLanguageID() != null) {
            entity.setTblLanguages(tblLanguagesRepository.findById(dto.getLanguageID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblLanguages not found: " + dto.getLanguageID())));
        } else {
            entity.setTblLanguages(null);
        }
        entity.setFluency(dto.getFluency());
        return tblPersonLanguagesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblPersonLanguagesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPersonLanguages not found: " + id);
        }
        tblPersonLanguagesRepository.deleteById(id);
    }
}
