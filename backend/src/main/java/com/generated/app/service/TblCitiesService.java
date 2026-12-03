package com.generated.app.service;

import com.generated.app.entity.TblCities;
import com.generated.app.repository.TblCitiesRepository;
import com.generated.app.repository.TblStatesRepository;
import com.generated.app.dto.TblCitiesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblCities operations.
 */
@Service
@Transactional
public class TblCitiesService {

    @Autowired
    private TblCitiesRepository tblCitiesRepository;

    @Autowired
    private TblStatesRepository tblStatesRepository;

    @Transactional(readOnly = true)
    public List<TblCities> findAll() {
        return tblCitiesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblCities> findById(Long id) {
        return tblCitiesRepository.findById(id);
    }

    public TblCities create(TblCitiesDTO dto) {
        TblCities entity = new TblCities();
        if (dto.getStateID() != null) {
            entity.setTblStates(tblStatesRepository.findById(dto.getStateID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblStates not found: " + dto.getStateID())));
        } else {
            entity.setTblStates(null);
        }
        entity.setCityName(dto.getCityName());
        return tblCitiesRepository.save(entity);
    }

    public TblCities update(Long id, TblCitiesDTO dto) {
        TblCities entity = tblCitiesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblCities not found: " + id));
        if (dto.getStateID() != null) {
            entity.setTblStates(tblStatesRepository.findById(dto.getStateID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblStates not found: " + dto.getStateID())));
        } else {
            entity.setTblStates(null);
        }
        entity.setCityName(dto.getCityName());
        return tblCitiesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblCitiesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblCities not found: " + id);
        }
        tblCitiesRepository.deleteById(id);
    }
}
