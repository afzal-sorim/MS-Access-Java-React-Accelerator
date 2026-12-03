package com.generated.app.service;

import com.generated.app.entity.TblPhoneTypes;
import com.generated.app.repository.TblPhoneTypesRepository;
import com.generated.app.dto.TblPhoneTypesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblPhoneTypes operations.
 */
@Service
@Transactional
public class TblPhoneTypesService {

    @Autowired
    private TblPhoneTypesRepository tblPhoneTypesRepository;

    @Transactional(readOnly = true)
    public List<TblPhoneTypes> findAll() {
        return tblPhoneTypesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblPhoneTypes> findById(Long id) {
        return tblPhoneTypesRepository.findById(id);
    }

    public TblPhoneTypes create(TblPhoneTypesDTO dto) {
        TblPhoneTypes entity = new TblPhoneTypes();
        entity.setTypeName(dto.getTypeName());
        return tblPhoneTypesRepository.save(entity);
    }

    public TblPhoneTypes update(Long id, TblPhoneTypesDTO dto) {
        TblPhoneTypes entity = tblPhoneTypesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPhoneTypes not found: " + id));
        entity.setTypeName(dto.getTypeName());
        return tblPhoneTypesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblPhoneTypesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblPhoneTypes not found: " + id);
        }
        tblPhoneTypesRepository.deleteById(id);
    }
}
