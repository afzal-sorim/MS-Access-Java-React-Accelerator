package com.generated.app.service;

import com.generated.app.entity.TblStates;
import com.generated.app.repository.TblStatesRepository;
import com.generated.app.repository.TblCountriesRepository;
import com.generated.app.dto.TblStatesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblStates operations.
 */
@Service
@Transactional
public class TblStatesService {

    @Autowired
    private TblStatesRepository tblStatesRepository;

    @Autowired
    private TblCountriesRepository tblCountriesRepository;

    @Transactional(readOnly = true)
    public List<TblStates> findAll() {
        return tblStatesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblStates> findById(Long id) {
        return tblStatesRepository.findById(id);
    }

    public TblStates create(TblStatesDTO dto) {
        TblStates entity = new TblStates();
        if (dto.getCountryID() != null) {
            entity.setTblCountries(tblCountriesRepository.findById(dto.getCountryID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblCountries not found: " + dto.getCountryID())));
        } else {
            entity.setTblCountries(null);
        }
        entity.setStateName(dto.getStateName());
        entity.setStateCode(dto.getStateCode());
        return tblStatesRepository.save(entity);
    }

    public TblStates update(Long id, TblStatesDTO dto) {
        TblStates entity = tblStatesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblStates not found: " + id));
        if (dto.getCountryID() != null) {
            entity.setTblCountries(tblCountriesRepository.findById(dto.getCountryID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblCountries not found: " + dto.getCountryID())));
        } else {
            entity.setTblCountries(null);
        }
        entity.setStateName(dto.getStateName());
        entity.setStateCode(dto.getStateCode());
        return tblStatesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblStatesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblStates not found: " + id);
        }
        tblStatesRepository.deleteById(id);
    }
}
