package com.generated.app.service;

import com.generated.app.entity.TblAddresses;
import com.generated.app.repository.TblAddressesRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.repository.TblAddressTypesRepository;
import com.generated.app.repository.TblCitiesRepository;
import com.generated.app.repository.TblStatesRepository;
import com.generated.app.repository.TblCountriesRepository;
import com.generated.app.dto.TblAddressesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblAddresses operations.
 */
@Service
@Transactional
public class TblAddressesService {

    @Autowired
    private TblAddressesRepository tblAddressesRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Autowired
    private TblAddressTypesRepository tblAddressTypesRepository;

    @Autowired
    private TblCitiesRepository tblCitiesRepository;

    @Autowired
    private TblStatesRepository tblStatesRepository;

    @Autowired
    private TblCountriesRepository tblCountriesRepository;

    @Transactional(readOnly = true)
    public List<TblAddresses> findAll() {
        return tblAddressesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblAddresses> findById(Long id) {
        return tblAddressesRepository.findById(id);
    }

    public TblAddresses create(TblAddressesDTO dto) {
        TblAddresses entity = new TblAddresses();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getAddressTypeID() != null) {
            entity.setTblAddressTypes(tblAddressTypesRepository.findById(dto.getAddressTypeID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblAddressTypes not found: " + dto.getAddressTypeID())));
        } else {
            entity.setTblAddressTypes(null);
        }
        entity.setAddressLine1(dto.getAddressLine1());
        entity.setAddressLine2(dto.getAddressLine2());
        if (dto.getCityID() != null) {
            entity.setTblCities(tblCitiesRepository.findById(dto.getCityID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblCities not found: " + dto.getCityID())));
        } else {
            entity.setTblCities(null);
        }
        if (dto.getStateID() != null) {
            entity.setTblStates(tblStatesRepository.findById(dto.getStateID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblStates not found: " + dto.getStateID())));
        } else {
            entity.setTblStates(null);
        }
        if (dto.getCountryID() != null) {
            entity.setTblCountries(tblCountriesRepository.findById(dto.getCountryID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblCountries not found: " + dto.getCountryID())));
        } else {
            entity.setTblCountries(null);
        }
        entity.setPostalCode(dto.getPostalCode());
        entity.setIsPrimary(dto.getIsPrimary());
        return tblAddressesRepository.save(entity);
    }

    public TblAddresses update(Long id, TblAddressesDTO dto) {
        TblAddresses entity = tblAddressesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblAddresses not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        if (dto.getAddressTypeID() != null) {
            entity.setTblAddressTypes(tblAddressTypesRepository.findById(dto.getAddressTypeID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblAddressTypes not found: " + dto.getAddressTypeID())));
        } else {
            entity.setTblAddressTypes(null);
        }
        entity.setAddressLine1(dto.getAddressLine1());
        entity.setAddressLine2(dto.getAddressLine2());
        if (dto.getCityID() != null) {
            entity.setTblCities(tblCitiesRepository.findById(dto.getCityID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblCities not found: " + dto.getCityID())));
        } else {
            entity.setTblCities(null);
        }
        if (dto.getStateID() != null) {
            entity.setTblStates(tblStatesRepository.findById(dto.getStateID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblStates not found: " + dto.getStateID())));
        } else {
            entity.setTblStates(null);
        }
        if (dto.getCountryID() != null) {
            entity.setTblCountries(tblCountriesRepository.findById(dto.getCountryID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblCountries not found: " + dto.getCountryID())));
        } else {
            entity.setTblCountries(null);
        }
        entity.setPostalCode(dto.getPostalCode());
        entity.setIsPrimary(dto.getIsPrimary());
        return tblAddressesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblAddressesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblAddresses not found: " + id);
        }
        tblAddressesRepository.deleteById(id);
    }
}
