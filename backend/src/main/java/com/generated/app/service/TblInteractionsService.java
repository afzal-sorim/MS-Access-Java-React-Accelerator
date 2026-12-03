package com.generated.app.service;

import com.generated.app.entity.TblInteractions;
import com.generated.app.repository.TblInteractionsRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.dto.TblInteractionsDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblInteractions operations.
 */
@Service
@Transactional
public class TblInteractionsService {

    @Autowired
    private TblInteractionsRepository tblInteractionsRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Transactional(readOnly = true)
    public List<TblInteractions> findAll() {
        return tblInteractionsRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblInteractions> findById(Long id) {
        return tblInteractionsRepository.findById(id);
    }

    public TblInteractions create(TblInteractionsDTO dto) {
        TblInteractions entity = new TblInteractions();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setInteractionDate(dto.getInteractionDate());
        entity.setInteractionType(dto.getInteractionType());
        entity.setSummary(dto.getSummary());
        entity.setDetails(dto.getDetails());
        entity.setFollowUpRequired(dto.getFollowUpRequired());
        return tblInteractionsRepository.save(entity);
    }

    public TblInteractions update(Long id, TblInteractionsDTO dto) {
        TblInteractions entity = tblInteractionsRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblInteractions not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setInteractionDate(dto.getInteractionDate());
        entity.setInteractionType(dto.getInteractionType());
        entity.setSummary(dto.getSummary());
        entity.setDetails(dto.getDetails());
        entity.setFollowUpRequired(dto.getFollowUpRequired());
        return tblInteractionsRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblInteractionsRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblInteractions not found: " + id);
        }
        tblInteractionsRepository.deleteById(id);
    }
}
