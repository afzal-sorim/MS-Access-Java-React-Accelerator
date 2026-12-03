package com.generated.app.service;

import com.generated.app.entity.TblAddressTypes;
import com.generated.app.repository.TblAddressTypesRepository;
import com.generated.app.dto.TblAddressTypesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblAddressTypes operations.
 */
@Service
@Transactional
public class TblAddressTypesService {

    @Autowired
    private TblAddressTypesRepository tblAddressTypesRepository;

    @Transactional(readOnly = true)
    public List<TblAddressTypes> findAll() {
        return tblAddressTypesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblAddressTypes> findById(Long id) {
        return tblAddressTypesRepository.findById(id);
    }

    public TblAddressTypes create(TblAddressTypesDTO dto) {
        TblAddressTypes entity = new TblAddressTypes();
        entity.setTypeName(dto.getTypeName());
        return tblAddressTypesRepository.save(entity);
    }

    public TblAddressTypes update(Long id, TblAddressTypesDTO dto) {
        TblAddressTypes entity = tblAddressTypesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblAddressTypes not found: " + id));
        entity.setTypeName(dto.getTypeName());
        return tblAddressTypesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblAddressTypesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblAddressTypes not found: " + id);
        }
        tblAddressTypesRepository.deleteById(id);
    }
}
