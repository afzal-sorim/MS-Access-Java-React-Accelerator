package com.generated.app.service;

import com.generated.app.entity.TblAppointments;
import com.generated.app.repository.TblAppointmentsRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.dto.TblAppointmentsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblAppointments operations.
 */
@Service
@Transactional
public class TblAppointmentsService {

    @Autowired
    private TblAppointmentsRepository tblAppointmentsRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Transactional(readOnly = true)
    public List<TblAppointments> findAll() {
        return tblAppointmentsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblAppointments> findById(Long id) {
        return tblAppointmentsRepository.findById(id);
    }

    public TblAppointments create(TblAppointmentsDTO dto) {
        TblAppointments entity = new TblAppointments();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setTitle(dto.getTitle());
        entity.setLocation(dto.getLocation());
        entity.setStartDateTime(dto.getStartDateTime());
        entity.setEndDateTime(dto.getEndDateTime());
        entity.setNotes(dto.getNotes());
        return tblAppointmentsRepository.save(entity);
    }

    public TblAppointments update(Long id, TblAppointmentsDTO dto) {
        TblAppointments entity = tblAppointmentsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblAppointments not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setTitle(dto.getTitle());
        entity.setLocation(dto.getLocation());
        entity.setStartDateTime(dto.getStartDateTime());
        entity.setEndDateTime(dto.getEndDateTime());
        entity.setNotes(dto.getNotes());
        return tblAppointmentsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblAppointmentsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblAppointments not found: " + id);
        }
        tblAppointmentsRepository.deleteById(id);
    }
}
