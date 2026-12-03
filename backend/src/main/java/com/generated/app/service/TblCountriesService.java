package com.generated.app.service;

import com.generated.app.entity.TblCountries;
import com.generated.app.repository.TblCountriesRepository;
import com.generated.app.dto.TblCountriesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblCountries operations.
 */
@Service
@Transactional
public class TblCountriesService {

    @Autowired
    private TblCountriesRepository tblCountriesRepository;

    @Transactional(readOnly = true)
    public List<TblCountries> findAll() {
        return tblCountriesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblCountries> findById(Long id) {
        return tblCountriesRepository.findById(id);
    }

    public TblCountries create(TblCountriesDTO dto) {
        TblCountries entity = new TblCountries();
        entity.setCountryName(dto.getCountryName());
        entity.setCountryCode(dto.getCountryCode());
        entity.setIsActive(dto.getIsActive());
        return tblCountriesRepository.save(entity);
    }

    public TblCountries update(Long id, TblCountriesDTO dto) {
        TblCountries entity = tblCountriesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblCountries not found: " + id));
        entity.setCountryName(dto.getCountryName());
        entity.setCountryCode(dto.getCountryCode());
        entity.setIsActive(dto.getIsActive());
        return tblCountriesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblCountriesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblCountries not found: " + id);
        }
        tblCountriesRepository.deleteById(id);
    }
}
