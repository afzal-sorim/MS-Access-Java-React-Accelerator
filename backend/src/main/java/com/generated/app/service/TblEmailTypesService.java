package com.generated.app.service;

import com.generated.app.entity.TblEmailTypes;
import com.generated.app.repository.TblEmailTypesRepository;
import com.generated.app.dto.TblEmailTypesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblEmailTypes operations.
 */
@Service
@Transactional
public class TblEmailTypesService {

    @Autowired
    private TblEmailTypesRepository tblEmailTypesRepository;

    @Transactional(readOnly = true)
    public List<TblEmailTypes> findAll() {
        return tblEmailTypesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblEmailTypes> findById(Long id) {
        return tblEmailTypesRepository.findById(id);
    }

    public TblEmailTypes create(TblEmailTypesDTO dto) {
        TblEmailTypes entity = new TblEmailTypes();
        entity.setTypeName(dto.getTypeName());
        return tblEmailTypesRepository.save(entity);
    }

    public TblEmailTypes update(Long id, TblEmailTypesDTO dto) {
        TblEmailTypes entity = tblEmailTypesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblEmailTypes not found: " + id));
        entity.setTypeName(dto.getTypeName());
        return tblEmailTypesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblEmailTypesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblEmailTypes not found: " + id);
        }
        tblEmailTypesRepository.deleteById(id);
    }
}
