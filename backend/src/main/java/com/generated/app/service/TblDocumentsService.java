package com.generated.app.service;

import com.generated.app.entity.TblDocuments;
import com.generated.app.repository.TblDocumentsRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.dto.TblDocumentsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblDocuments operations.
 */
@Service
@Transactional
public class TblDocumentsService {

    @Autowired
    private TblDocumentsRepository tblDocumentsRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Transactional(readOnly = true)
    public List<TblDocuments> findAll() {
        return tblDocumentsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblDocuments> findById(Long id) {
        return tblDocumentsRepository.findById(id);
    }

    public TblDocuments create(TblDocumentsDTO dto) {
        TblDocuments entity = new TblDocuments();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setDocumentName(dto.getDocumentName());
        entity.setCategory(dto.getCategory());
        entity.setFilePath(dto.getFilePath());
        entity.setUploadDate(dto.getUploadDate());
        entity.setExpiryDate(dto.getExpiryDate());
        return tblDocumentsRepository.save(entity);
    }

    public TblDocuments update(Long id, TblDocumentsDTO dto) {
        TblDocuments entity = tblDocumentsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblDocuments not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setDocumentName(dto.getDocumentName());
        entity.setCategory(dto.getCategory());
        entity.setFilePath(dto.getFilePath());
        entity.setUploadDate(dto.getUploadDate());
        entity.setExpiryDate(dto.getExpiryDate());
        return tblDocumentsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblDocumentsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblDocuments not found: " + id);
        }
        tblDocumentsRepository.deleteById(id);
    }
}
