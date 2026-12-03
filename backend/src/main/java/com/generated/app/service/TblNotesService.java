package com.generated.app.service;

import com.generated.app.entity.TblNotes;
import com.generated.app.repository.TblNotesRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.repository.TblUsersRepository;
import com.generated.app.dto.TblNotesDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblNotes operations.
 */
@Service
@Transactional
public class TblNotesService {

    @Autowired
    private TblNotesRepository tblNotesRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Autowired
    private TblUsersRepository tblUsersRepository;

    @Transactional(readOnly = true)
    public List<TblNotes> findAll() {
        return tblNotesRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblNotes> findById(Long id) {
        return tblNotesRepository.findById(id);
    }

    public TblNotes create(TblNotesDTO dto) {
        TblNotes entity = new TblNotes();
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setSubject(dto.getSubject());
        entity.setNoteText(dto.getNoteText());
        if (dto.getAuthor() != null) {
            entity.setTblUsers(tblUsersRepository.findById(dto.getAuthor()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblUsers not found: " + dto.getAuthor())));
        } else {
            entity.setTblUsers(null);
        }
        entity.setCreatedDate(dto.getCreatedDate());
        return tblNotesRepository.save(entity);
    }

    public TblNotes update(Long id, TblNotesDTO dto) {
        TblNotes entity = tblNotesRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblNotes not found: " + id));
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setSubject(dto.getSubject());
        entity.setNoteText(dto.getNoteText());
        if (dto.getAuthor() != null) {
            entity.setTblUsers(tblUsersRepository.findById(dto.getAuthor()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblUsers not found: " + dto.getAuthor())));
        } else {
            entity.setTblUsers(null);
        }
        entity.setCreatedDate(dto.getCreatedDate());
        return tblNotesRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblNotesRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblNotes not found: " + id);
        }
        tblNotesRepository.deleteById(id);
    }
}
