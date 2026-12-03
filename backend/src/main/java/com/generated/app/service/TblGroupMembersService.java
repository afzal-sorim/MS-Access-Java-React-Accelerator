package com.generated.app.service;

import com.generated.app.entity.TblGroupMembers;
import com.generated.app.repository.TblGroupMembersRepository;
import com.generated.app.repository.TblGroupsRepository;
import com.generated.app.repository.TblPeopleRepository;
import com.generated.app.dto.TblGroupMembersDTO;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

/**
 * Service layer for TblGroupMembers operations.
 */
@Service
@Transactional
public class TblGroupMembersService {

    @Autowired
    private TblGroupMembersRepository tblGroupMembersRepository;

    @Autowired
    private TblGroupsRepository tblGroupsRepository;

    @Autowired
    private TblPeopleRepository tblPeopleRepository;

    @Transactional(readOnly = true)
    public List<TblGroupMembers> findAll() {
        return tblGroupMembersRepository.findAll();
    }

    @Transactional(readOnly = true)
    public Optional<TblGroupMembers> findById(Long id) {
        return tblGroupMembersRepository.findById(id);
    }

    public TblGroupMembers create(TblGroupMembersDTO dto) {
        TblGroupMembers entity = new TblGroupMembers();
        if (dto.getGroupID() != null) {
            entity.setTblGroups(tblGroupsRepository.findById(dto.getGroupID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblGroups not found: " + dto.getGroupID())));
        } else {
            entity.setTblGroups(null);
        }
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setJoinedDate(dto.getJoinedDate());
        entity.setRole(dto.getRole());
        return tblGroupMembersRepository.save(entity);
    }

    public TblGroupMembers update(Long id, TblGroupMembersDTO dto) {
        TblGroupMembers entity = tblGroupMembersRepository.findById(id).orElseThrow(() ->
            new ResponseStatusException(HttpStatus.NOT_FOUND, "TblGroupMembers not found: " + id));
        if (dto.getGroupID() != null) {
            entity.setTblGroups(tblGroupsRepository.findById(dto.getGroupID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblGroups not found: " + dto.getGroupID())));
        } else {
            entity.setTblGroups(null);
        }
        if (dto.getPersonID() != null) {
            entity.setTblPeople(tblPeopleRepository.findById(dto.getPersonID()).orElseThrow(() ->
                new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "TblPeople not found: " + dto.getPersonID())));
        } else {
            entity.setTblPeople(null);
        }
        entity.setJoinedDate(dto.getJoinedDate());
        entity.setRole(dto.getRole());
        return tblGroupMembersRepository.save(entity);
    }

    public void delete(Long id) {
        if (!tblGroupMembersRepository.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "TblGroupMembers not found: " + id);
        }
        tblGroupMembersRepository.deleteById(id);
    }
}
