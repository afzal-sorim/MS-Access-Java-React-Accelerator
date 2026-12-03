package com.generated.app.service;

import com.generated.app.entity.TblLanguages;
import com.generated.app.repository.TblLanguagesRepository;
import com.generated.app.dto.TblLanguagesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblLanguages operations.
 */
@Service
@Transactional
public class TblLanguagesService {

    @Autowired
    private TblLanguagesRepository tblLanguagesRepository;

    @Transactional(readOnly = true)
    public List<TblLanguages> findAll() {
        return tblLanguagesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblLanguages> findById(Long id) {
        return tblLanguagesRepository.findById(id);
    }

    public TblLanguages create(TblLanguagesDTO dto) {
        TblLanguages entity = new TblLanguages();
        entity.setLanguageName(dto.getLanguageName());
        entity.setNativeName(dto.getNativeName());
        return tblLanguagesRepository.save(entity);
    }

    public TblLanguages update(Long id, TblLanguagesDTO dto) {
        TblLanguages entity = tblLanguagesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblLanguages not found: " + id));
        entity.setLanguageName(dto.getLanguageName());
        entity.setNativeName(dto.getNativeName());
        return tblLanguagesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblLanguagesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblLanguages not found: " + id);
        }
        tblLanguagesRepository.deleteById(id);
    }
}
